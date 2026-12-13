"""Eşik ile Isolation Forest'ı karşılaştırır: python -m ml.evaluate --tune A.csv --test B.csv C.csv

Her deneyin ilk %20'si sağlıklı kabul edilip kalibrasyonda kullanılır. Alarm payı yalnızca --tune
deneyinde seçilir ve test deneylerinde değiştirilmez. Deneyin ilk yarısındaki alarm yanlış sayılır;
gerçek hasar başlangıcı bilinmediği için bu bir varsayımdır.
"""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest

FIELDS = ("rms", "kurtosis", "skewness", "peak", "crest_factor")
CALIBRATION, HEALTHY, CONSECUTIVE = 0.2, 0.5, 3
MARGINS = np.arange(1, 10.5, 0.5)


@dataclass
class Run:
    name: str
    times: list[datetime]
    values: np.ndarray

    @property
    def calibration(self) -> int:
        return max(int(len(self.values) * CALIBRATION), 10)


def load(path: Path) -> Run:
    with path.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    values = np.array([[float(row[field]) for field in FIELDS] for row in rows])
    return Run(path.stem, [datetime.fromisoformat(row["measured_at"]) for row in rows], values)


def deviation(raw: np.ndarray, calibration: int) -> np.ndarray:
    """Skoru, sağlıklı dönemden kaç standart sapma uzaklaştığına çevirir."""
    healthy = raw[:calibration]
    return (raw - healthy.mean()) / max(healthy.std(), 1e-9)


def threshold_score(run: Run) -> np.ndarray:
    return np.maximum(*(deviation(run.values[:, column], run.calibration) for column in (0, 1)))


def forest_score(run: Run) -> np.ndarray:
    healthy = run.values[:run.calibration]
    scaled = (run.values - healthy.mean(axis=0)) / np.maximum(healthy.std(axis=0), 1e-9)
    model = IsolationForest(n_estimators=200, random_state=7).fit(scaled[:run.calibration])
    return deviation(-model.score_samples(scaled), run.calibration)


METHODS = {"Eşik": threshold_score, "Isolation Forest": forest_score}


def measure(run: Run, score: np.ndarray, margin: float) -> dict:
    high = score > margin
    # Canlı sistemdeki gibi, alarm yalnızca art arda CONSECUTIVE yüksek ölçümde açılır.
    sustained = np.convolve(high, np.ones(CONSECUTIVE), "full")[:len(high)] == CONSECUTIVE
    starts = np.flatnonzero(sustained & ~np.r_[False, sustained[:-1]])
    middle = int(len(score) * HEALTHY)
    detected = starts[starts >= middle]
    lead = (run.times[-1] - run.times[detected[0]]).total_seconds() / 3600 if len(detected) else None
    return {"false_alarms": int((starts < middle).sum()), "lead_hours": lead}


def choose_margin(run: Run, score: np.ndarray) -> float:
    def cost(margin):
        result = measure(run, score, margin)
        return result["false_alarms"], -(result["lead_hours"] or 0), margin
    return float(min(MARGINS, key=cost))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tune", type=Path, required=True)
    parser.add_argument("--test", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    tune, tests = load(args.tune), [load(path) for path in args.test]
    print("| Deney | Yöntem | Alarm payı | Yanlış alarm | Deney sonuna kalan saat |\n|---|---|---|---|---|")
    for name, method in METHODS.items():
        margin = choose_margin(tune, method(tune))
        for run in tests:
            result = measure(run, method(run), margin)
            lead = "Yakalanmadı" if result["lead_hours"] is None else f"{result['lead_hours']:.1f}"
            print(f"| {run.name} | {name} | {margin:g} | {result['false_alarms']} | {lead} |")


if __name__ == "__main__":
    main()
