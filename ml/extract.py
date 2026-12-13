"""IMS klasöründen özellik tablosu çıkarır: python -m ml.extract KLASÖR --channel 1 --out data/test2.csv"""
import argparse
import csv
from pathlib import Path

from simulator.features import features
from simulator.sources import ims


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--channel", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = [{"measured_at": at.isoformat(), **features(signal)} for at, signal in ims(args.directory, args.channel)]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} ölçüm yazıldı: {args.out}")


if __name__ == "__main__":
    main()
