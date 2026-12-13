"""IMS klasöründeki her kanal için özellik tablosu çıkarır: python -m ml.extract KLASÖR --out data/test2

Çıktılar data/test2-kanal1.csv, data/test2-kanal2.csv ... adıyla yazılır.
"""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from simulator.features import features
from simulator.sources import ims_files


def channel_features(path: Path) -> list[dict]:
    return [features(signal) for signal in np.loadtxt(path, ndmin=2).T]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    files = ims_files(args.directory)
    with ProcessPoolExecutor(args.workers) as pool:
        snapshots = list(pool.map(channel_features, (path for _, path in files), chunksize=16))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for channel in range(len(snapshots[0])):
        out = args.out.with_name(f"{args.out.name}-kanal{channel + 1}.csv")
        with out.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=["measured_at", *snapshots[0][0]])
            writer.writeheader()
            for (measured_at, _), row in zip(files, snapshots, strict=True):
                writer.writerow({"measured_at": measured_at.isoformat(), **row[channel]})
        print(f"{len(files)} ölçüm yazıldı: {out}")


if __name__ == "__main__":
    main()
