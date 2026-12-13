"""Paneldeki erken uyarı kuralını, ayarlarını değiştirmeden kayıtlı deneylerde ölçer.

python -m ml.early_warning data/deney2-kanal1.csv
python -m ml.early_warning data/deney1-kanal5.csv --restart 156

--restart, yöneticinin "Yeni normali öğren" düğmesine bastığı ölçümü canlandırır.
"""
import argparse
from pathlib import Path

import numpy as np

from .evaluate import CONSECUTIVE, Run, load

# backend/app/drift.py ve web/lib/state.ts ile aynı değerler.
BASELINE, MIN_SPREAD, LIMIT = 20, 0.02, 5
# Arşivlerin sonundaki bu seviyenin altındaki ölçümlerde makine durmuştur.
STOPPED_RMS = 0.01


def warnings(values: np.ndarray, restarts: tuple[int, ...] = ()) -> np.ndarray:
    """Her ölçüm için panelin "Normalinden sapıyor" deyip demediğini verir."""
    result = np.zeros(len(values), dtype=bool)
    edges = [0, *restarts, len(values)]
    for start, end in zip(edges, edges[1:], strict=False):
        part = values[start:end, :2]
        baseline = part[:BASELINE]
        mean = baseline.mean(axis=0)
        spread = np.maximum(baseline.std(axis=0), np.maximum(np.abs(mean) * MIN_SPREAD, 1e-9))
        high = ((part - mean) / spread).max(axis=1) >= LIMIT
        high[:BASELINE] = False
        result[start:end] = np.convolve(high, np.ones(CONSECUTIVE), "full")[:len(high)] == CONSECUTIVE
    return result


def summary(run: Run, restarts: tuple[int, ...] = ()) -> dict:
    running = np.flatnonzero(run.values[:, 0] >= STOPPED_RMS)
    last = int(running[-1])
    active = warnings(run.values, restarts)[:last + 1]
    indexes = np.flatnonzero(active)
    if not len(indexes):
        return {"first": None, "lead_hours": None, "early_share": 0.0}
    first = int(indexes[0])
    return {
        "first": first / last,
        "lead_hours": (run.times[last] - run.times[first]).total_seconds() / 3600,
        "early_share": float(active[:len(active) // 2].mean()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--restart", type=int, nargs="*", default=[])
    args = parser.parse_args()
    print("| Kayıt | İlk uyarı (ömrün %'si) | Sona kalan süre | İlk yarıda uyarı süresi |\n|---|---|---|---|")
    for path in args.files:
        result = summary(load(path), tuple(args.restart))
        if result["first"] is None:
            print(f"| {path.stem} | Uyarı yok | - | %0 |")
        else:
            print(f"| {path.stem} | %{100 * result['first']:.0f} | {result['lead_hours']:.0f} saat "
                  f"| %{100 * result['early_share']:.0f} |")


if __name__ == "__main__":
    main()
