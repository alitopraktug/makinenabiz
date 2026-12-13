"""Erken uyarı kuralını MetroPT-3 kompresör kaydında ölçer. Kurallar: docs/KOMPRESOR-DENEYI.md

python -m ml.compressor hours "MetroPT3(AirCompressor).csv" --out data/kompresor-saatlik.csv
python -m ml.compressor february data/kompresor-saatlik.csv
python -m ml.compressor failures data/kompresor-saatlik.csv
"""
import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

# backend/app/drift.py ile aynı değerler.
BASELINE, MIN_SPREAD, LIMIT, CONSECUTIVE = 20, 0.02, 5, 3
# Sütun adı, sapma yönü: 1 artış, -1 düşüş, 0 iki yön.
SIGNALS = {"Motor_current": 0, "Oil_temperature": 1, "TP3": -1}
MIN_SAMPLES = 180
HOUR = timedelta(hours=1)
TEST_START = datetime(2020, 3, 1)
# Şirketin arıza raporu (UCI sayfası). Dördü de hava kaçağı.
FAILURES = [
    (datetime(2020, 4, 18, 0, 0), datetime(2020, 4, 18, 23, 59)),
    (datetime(2020, 5, 29, 23, 30), datetime(2020, 5, 30, 6, 0)),
    (datetime(2020, 6, 5, 10, 0), datetime(2020, 6, 7, 14, 30)),
    (datetime(2020, 7, 15, 14, 30), datetime(2020, 7, 15, 19, 0)),
]
BEFORE, AFTER = timedelta(hours=48), timedelta(hours=24)
JOIN, TOO_EARLY = timedelta(hours=24), timedelta(days=7)


@dataclass
class Episode:
    start: datetime
    end: datetime
    hours: int = 1


def hourly(path: Path) -> list[dict]:
    """Saatlik ortalamalar. Saatin yarısından azı ölçüldüyse o saat atlanır."""
    sums: dict[str, np.ndarray] = defaultdict(lambda: np.zeros(len(SIGNALS) + 2))
    with path.open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            sums[row["timestamp"][:13]] += [1, float(row["LPS"]), *(float(row[name]) for name in SIGNALS)]
    return [
        {"hour": f"{hour}:00:00", "low_pressure": total[1] / total[0],
         **dict(zip(SIGNALS, total[2:] / total[0], strict=True))}
        for hour, total in sorted(sums.items()) if total[0] >= MIN_SAMPLES
    ]


def load(path: Path) -> tuple[list[datetime], np.ndarray, np.ndarray]:
    with path.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    values = np.array([[float(row[name]) for name in SIGNALS] for row in rows])
    return [datetime.fromisoformat(row["hour"]) for row in rows], values, np.array(
        [float(row["low_pressure"]) for row in rows])


def warnings(values: np.ndarray, learn: int) -> tuple[np.ndarray, np.ndarray]:
    """Her saat için uyarı olup olmadığını ve en çok sapan sinyalin sırasını verir."""
    normal = values[:learn]
    mean = normal.mean(axis=0)
    spread = np.maximum(normal.std(axis=0), np.maximum(np.abs(mean) * MIN_SPREAD, 1e-9))
    scores = (values - mean) / spread
    for column, direction in enumerate(SIGNALS.values()):
        scores[:, column] = np.abs(scores[:, column]) if direction == 0 else scores[:, column] * direction
    high = scores.max(axis=1) >= LIMIT
    high[:learn] = False
    sustained = np.convolve(high, np.ones(CONSECUTIVE), "full")[:len(high)] == CONSECUTIVE
    return sustained, scores.argmax(axis=1)


def episodes(times: list[datetime], active: np.ndarray) -> list[Episode]:
    """Aralarında en çok 24 saat olan uyarıları tek olay sayar."""
    result: list[Episode] = []
    for index in np.flatnonzero(active):
        if result and times[index] - result[-1].end <= JOIN:
            result[-1].end = times[index]
            result[-1].hours += 1
        else:
            result.append(Episode(times[index], times[index]))
    return result


def judge(found: list[Episode], failures=FAILURES) -> tuple[list[Episode | None], list[Episode]]:
    """Her arızayı yakalayan olayı ve hiçbir arızaya bağlanamayan yanlış uyarıları verir."""
    caught, used = [], set()
    for start, end in failures:
        match = next((
            index for index, item in enumerate(found)
            # Haftalarca süren uyarı arızayı bilmiş sayılmaz.
            if item.start <= end and item.end >= start - BEFORE and start - item.start <= TOO_EARLY
        ), None)
        caught.append(None if match is None else found[match])
        used.update(index for index, item in enumerate(found)
                    if index == match or start - BEFORE <= item.start <= end + AFTER)
    return caught, [item for index, item in enumerate(found) if index not in used]


def report(times, values, low_pressure, learn: int, name: str):
    active, leading = warnings(values, learn)
    test = np.array([time >= TEST_START for time in times])
    caught, false = judge(episodes(times, active & test))
    names = list(SIGNALS)
    print(f"\n## {name}\n\n| Arıza | Uyarı | Başlangıca göre | Sapan ölçüm |\n|---|---|---|---|")
    for (start, _), item in zip(FAILURES, caught, strict=True):
        if item is None:
            print(f"| {start:%d.%m %H:%M} | Yakalanmadı | - | - |")
            continue
        lead = (start - item.start - HOUR).total_seconds() / 3600
        when = f"{lead:.1f} saat önce" if lead > 0 else f"{-lead:.1f} saat sonra"
        signal = names[leading[times.index(item.start)]]
        print(f"| {start:%d.%m %H:%M} | {item.start:%d.%m %H:%M} | {when} | {signal} |")
    days = test.sum() / 24
    print(f"\nYanlış uyarı: {len(false)} olay, {sum(item.hours for item in false)} saat "
          f"({days:.0f} günlük ölçümde, 30 günde {30 * len(false) / days:.1f} olay)")
    for item in false:
        print(f"- {item.start:%d.%m %H:%M} - {item.end:%d.%m %H:%M}, {item.hours} saat, "
              f"{names[leading[times.index(item.start)]]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("hours", "february", "failures"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.step == "hours":
        if not args.out:
            parser.error("--out gerekli")
        rows = hourly(args.file)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"{len(rows)} saat yazıldı: {args.out}")
        return
    times, values, low_pressure = load(args.file)
    february = sum(time < TEST_START for time in times)
    if args.step == "february":
        for learn in (BASELINE, february // 2):
            found = episodes(times[:february], warnings(values[:february], learn)[0])
            print(f"İlk {learn} saat normal: şubatın kalan {february - learn} saatinde "
                  f"{len(found)} yanlış uyarı olayı, {sum(item.hours for item in found)} saat")
        return
    report(times, values, low_pressure, BASELINE, "Canlı sistemdeki kural: ilk 20 saat normal")
    report(times, values, low_pressure, february, "Ana deney: bütün şubat normal")
    print("\n## Kompresörün kendi düşük basınç uyarısı (LPS)\n")
    for item in episodes(times, (low_pressure > 0) & np.array([time >= TEST_START for time in times])):
        print(f"- {item.start:%d.%m %H:%M} - {item.end:%d.%m %H:%M}, {item.hours} saat")


if __name__ == "__main__":
    main()
