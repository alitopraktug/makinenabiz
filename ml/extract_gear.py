"""UNSW dişli aşınma kayıtlarından özellik tablosu çıkarır.

python -m ml.extract_gear KLASÖR --list
python -m ml.extract_gear KLASÖR --variable DEĞİŞKEN --out data/disli-yagsiz.csv

Her .mat kaydı 1 saniyelik parçalara bölünür. Çalışma süresi dosya adından okunur (örnek: 01h03m);
tablodaki tarih gerçek takvim tarihi değil, bu sürenin sabit bir güne eklenmiş hâlidir.
"""
import argparse
import csv
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
from scipy.io import loadmat, whosmat
from simulator.features import features

SAMPLE_RATE = 100_000
START = datetime(2000, 1, 1, tzinfo=UTC)


def gear_files(directory: Path) -> list[tuple[timedelta, Path]]:
    """Kayıtları adlarındaki çalışma süresine göre sıralar."""
    files = []
    for path in directory.glob("*.mat"):
        match = re.search(r"(\d+)h(\d+)m$", path.stem)
        if match:
            files.append((timedelta(hours=int(match[1]), minutes=int(match[2])), path))
    if not files:
        raise FileNotFoundError(f"Dişli kaydı bulunamadı: {directory}")
    return sorted(files)


def windows(signal: np.ndarray, size: int = SAMPLE_RATE) -> np.ndarray:
    """Sinyali eşit parçalara böler; sonda kalan eksik parçayı atar."""
    signal = np.asarray(signal, dtype=float).ravel()
    count = len(signal) // size
    if not count:
        raise ValueError("Kayıt 1 saniyeden kısa.")
    return signal[:count * size].reshape(count, size)


def extract(directory: Path, variable: str) -> list[dict]:
    rows = []
    for elapsed, path in gear_files(directory):
        content = loadmat(path, variable_names=[variable])
        if variable not in content:
            raise KeyError(f"{path.name} içinde {variable} yok. Değişkenleri --list ile gör.")
        signal = content[variable]
        if signal.size != max(signal.shape):
            raise ValueError(f"{variable} tek kanallı değil: {signal.shape}")
        for second, window in enumerate(windows(signal)):
            measured_at = START + elapsed + timedelta(seconds=second)
            rows.append({"measured_at": measured_at.isoformat(), **features(window)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--list", action="store_true", help="yalnızca dosyalardaki değişkenleri göster")
    parser.add_argument("--variable")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.list:
        for elapsed, path in gear_files(args.directory):
            print(f"{elapsed} {path.name}: {whosmat(path)}")
        return
    if not args.variable or not args.out:
        parser.error("--variable ve --out gerekli (veya --list kullan)")
    rows = extract(args.directory, args.variable)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} ölçüm yazıldı: {args.out}")


if __name__ == "__main__":
    main()
