from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

SAMPLE_RATE = 20_000
WINDOW = 20_480
Snapshot = tuple[datetime, np.ndarray]


def synthetic(count: int, seed: int = 7, healthy: bool = False) -> Iterator[Snapshot]:
    """Sağlıklı başlayıp son %40'ta bozulan yapay rulman sinyali üretir."""
    rng = np.random.default_rng(seed)
    start = datetime.now(UTC) - timedelta(minutes=10 * (count - 1))
    time = np.arange(WINDOW) / SAMPLE_RATE
    for index in range(count):
        progress = index / max(count - 1, 1)
        damage = 0.0 if healthy else max(0.0, (progress - 0.6) / 0.4) ** 2
        signal = rng.normal(0, 0.08, WINDOW) + 0.04 * np.sin(2 * np.pi * 33.3 * time)
        # Arızalı yüzeye her temas, kısa sürede sönen bir darbe oluşturur.
        since_hit = time % (1 / 236)
        signal += 1.6 * damage * np.exp(-since_hit * 900) * np.sin(2 * np.pi * 3_000 * since_hit)
        yield start + timedelta(minutes=10 * index), signal


def ims_files(directory: Path) -> list[tuple[datetime, Path]]:
    """Ölçüm dosyalarını adlarındaki zamana göre sıralar; diğer dosyaları atlar."""
    files = []
    for path in directory.iterdir():
        try:
            measured_at = datetime.strptime(path.name, "%Y.%m.%d.%H.%M.%S").replace(tzinfo=UTC)
        except ValueError:
            continue
        files.append((measured_at, path))
    if not files:
        raise FileNotFoundError(f"IMS ölçüm dosyası bulunamadı: {directory}")
    return sorted(files)


def ims(directory: Path, channel: int) -> Iterator[Snapshot]:
    """IMS/NASA klasöründeki tek kanalı okur. Kanal numarası 1'den başlar."""
    for measured_at, path in ims_files(directory):
        yield measured_at, np.loadtxt(path, usecols=channel - 1)
