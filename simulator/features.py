import numpy as np


def features(signal: np.ndarray) -> dict[str, float]:
    """Bir titreşim penceresinin özeti. Kurtosis normal dağılımda 3 olacak şekilde hesaplanır."""
    signal = np.asarray(signal, dtype=float)
    if signal.size == 0 or not np.isfinite(signal).all():
        raise ValueError("Sinyal boş veya geçersiz değer içeriyor.")
    rms = float(np.sqrt(np.mean(signal**2)))
    peak = float(np.max(np.abs(signal)))
    centered = signal - signal.mean()
    std = float(centered.std())
    return {
        "rms": rms,
        "kurtosis": float(np.mean(centered**4) / std**4) if std else 0.0,
        "skewness": float(np.mean(centered**3) / std**3) if std else 0.0,
        "peak": peak,
        "crest_factor": peak / rms if rms else 0.0,
    }
