"""Makinenin kendi sağlıklı dönemine göre sapması. Alarm açmaz, erken uyarı verir."""
from statistics import fmean, pstdev

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Reading, Sensor
from .schemas import ReadingIn

# Çalıştırmanın veya "Yeni normali öğren" işleminin ardından gelen ilk ölçümler sağlıklı sayılır.
BASELINE = 20
# Çok durağan sinyalde önemsiz oynamalar büyük sapma gibi görünmesin.
MIN_SPREAD = 0.02


def deviation(value: float, baseline: list[float]) -> float:
    mean = fmean(baseline)
    spread = max(pstdev(baseline), abs(mean) * MIN_SPREAD, 1e-9)
    return (value - mean) / spread


def drift_score(db: Session, sensor: Sensor, reading: ReadingIn) -> float | None:
    """RMS ve kurtosis sapmasının büyüğü; birim, sağlıklı dönemin standart sapmasıdır."""
    query = select(Reading.rms, Reading.kurtosis).where(
        Reading.sensor_id == sensor.id, Reading.run_id == reading.run_id, Reading.seq < reading.seq
    )
    if sensor.baseline_since is not None:
        query = query.where(Reading.received_at > sensor.baseline_since)
    baseline = db.execute(query.order_by(Reading.seq).limit(BASELINE)).all()
    if len(baseline) < BASELINE:
        return None
    return max(
        deviation(reading.rms, [row.rms for row in baseline]),
        deviation(reading.kurtosis, [row.kurtosis for row in baseline]),
    )
