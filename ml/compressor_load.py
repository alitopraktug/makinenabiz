"""Yükü hesaba katan kural: kompresör çalışırken basınç beklendiği kadar artıyor mu?

Kurallar ve sonuçlar: docs/KOMPRESOR-YUK-DENEYI.md

python -m ml.compressor_load develop "MetroPT3(AirCompressor).csv"
python -m ml.compressor_load test "MetroPT3(AirCompressor).csv"
python -m ml.compressor_load table "MetroPT3(AirCompressor).csv" \\
    --hours data/kompresor-saatlik.csv --out data/kompresor-verim.csv
"""
import argparse
import csv
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from .compressor import CONSECUTIVE, FAILURES, TEST_START, episodes, judge

# Boşta yaklaşık 4 A, yük altında yaklaşık 6 A çekiyor (veri setinin açıklaması ve şubat).
LOADED_CURRENT = 4.7
# Pencerede en az bu kadar yük altında ardışık ölçüm çifti (yaklaşık 1 dakika) olmalı.
MIN_PAIRS = 6
# Mart-mayıs döneminde seçildi.
FRACTION = 0.25
SPLIT = datetime(2020, 6, 1)
PERIODS = {"develop": (TEST_START, SPLIT), "test": (SPLIT, datetime(2020, 9, 2))}


def fill_rates(path: Path, minutes: int, until: datetime) -> tuple[list[datetime], np.ndarray]:
    """Her pencerede, yük altındayken basınç artışının ortancası (bar/dakika). Yük yoksa pencere yoktur."""
    groups: dict[datetime, list[float]] = defaultdict(list)
    previous = None
    with path.open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            time = datetime.fromisoformat(row["timestamp"])
            if time >= until:
                break
            current = (time, float(row["TP3"]), float(row["Motor_current"]) > LOADED_CURRENT)
            if previous and previous[2] and current[2]:
                seconds = (time - previous[0]).total_seconds()
                if 5 < seconds < 20:
                    window = time.replace(minute=time.minute // minutes * minutes, second=0)
                    groups[window].append((current[1] - previous[1]) / seconds * 60)
            previous = current
    rows = [(time, float(np.median(rates))) for time, rates in sorted(groups.items()) if len(rates) >= MIN_PAIRS]
    return [time for time, _ in rows], np.array([rate for _, rate in rows])


def warnings(times: list[datetime], rates: np.ndarray, learn: int, minutes: int) -> np.ndarray:
    """Basınç artışı, art arda CONSECUTIVE pencerede normalin FRACTION katının altında kalırsa uyarır."""
    limit = rates[:learn].mean() * FRACTION
    active, run = np.zeros(len(rates), dtype=bool), 0
    for index in range(learn, len(rates)):
        follows = times[index] - times[index - 1] == timedelta(minutes=minutes)
        run = 0 if rates[index] >= limit else run + 1 if follows else 1
        active[index] = run >= CONSECUTIVE
    return active


def report(path: Path, period: str, minutes: int):
    start, end = PERIODS[period]
    times, rates = fill_rates(path, minutes, end)
    learn = sum(time < TEST_START for time in times)
    normal = rates[:learn]
    active = warnings(times, rates, learn, minutes) & np.array([time >= start for time in times])
    failures = [item for item in FAILURES if start <= item[0] < end]
    caught, false = judge(episodes(times, active), failures)
    print(f"\n## {minutes} dakikalık pencere (normal {normal.mean():.2f} ± {normal.std():.2f} bar/dk, "
          f"sınır {normal.mean() * FRACTION:.2f})\n")
    for (begin, _), item in zip(failures, caught, strict=True):
        if item is None:
            print(f"- {begin:%d.%m %H:%M} arızası yakalanmadı")
            continue
        lead = (begin - item.start - timedelta(minutes=minutes)).total_seconds() / 3600
        print(f"- {begin:%d.%m %H:%M} arızası: ilk uyarı {item.start:%d.%m %H:%M} penceresi, "
              f"{abs(lead):.1f} saat {'önce' if lead > 0 else 'sonra'}")
    print(f"- Yanlış uyarı: {len(false)} olay, {(end - start).days} takvim günü")
    for item in false:
        print(f"  - {item.start:%d.%m %H:%M} - {item.end:%d.%m %H:%M}, {item.hours} pencere")


def add_efficiency(path: Path, hours: Path, out: Path):
    """ml.compressor'ün saatlik tablosuna verim sütunu ekler; yük olmayan saat boş kalır."""
    rates = dict(zip(*fill_rates(path, 60, datetime.max), strict=True))
    with hours.open(encoding="utf-8") as file:
        rows = [
            row | {"efficiency": rates.get(datetime.fromisoformat(row["hour"]), "")} for row in csv.DictReader(file)
        ]
    with out.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} saat yazıldı: {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("period", choices=(*PERIODS, "table"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--minutes", type=int, nargs="+", default=[60])
    parser.add_argument("--hours", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.period == "table":
        if not args.hours or not args.out:
            parser.error("--hours ve --out gerekli")
        add_efficiency(args.file, args.hours, args.out)
        return
    for minutes in args.minutes:
        report(args.file, args.period, minutes)


if __name__ == "__main__":
    main()
