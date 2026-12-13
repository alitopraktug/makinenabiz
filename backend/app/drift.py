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
# web/lib/state.ts ile aynı: art arda CONSECUTIVE ölçüm bu değerin altına inmezse erken uyarı verilir.
LIMIT, CONSECUTIVE = 5, 3

SIGNALS = ("rms", "kurtosis", "temperature", "motor_current")
# Akımın düşmesi de arızadır: kayış kopması veya pompanın boşa dönmesi gibi.
BOTH_WAYS = {"motor_current"}


def deviation(value: float, baseline: list[float]) -> float:
    mean = fmean(baseline)
    spread = max(pstdev(baseline), abs(mean) * MIN_SPREAD, 1e-9)
    return (value - mean) / spread


def drift_score(db: Session, sensor: Sensor, reading: ReadingIn) -> tuple[float, str] | None:
    """En çok sapan sinyali ve sapmasını verir; birim, sağlıklı dönemin standart sapmasıdır."""
    query = select(*(getattr(Reading, name) for name in SIGNALS)).where(
        Reading.sensor_id == sensor.id, Reading.run_id == reading.run_id, Reading.seq < reading.seq
    )
    if sensor.baseline_since is not None:
        query = query.where(Reading.received_at > sensor.baseline_since)
    baseline = db.execute(query.order_by(Reading.seq).limit(BASELINE)).all()
    if len(baseline) < BASELINE:
        return None
    scores = []
    for index, name in enumerate(SIGNALS):
        value, normal = getattr(reading, name), [row[index] for row in baseline]
        # Sıcaklık ve akım isteğe bağlıdır; normali tam öğrenilmeyen sinyal değerlendirilmez.
        if value is None or None in normal:
            continue
        score = deviation(value, normal)
        scores.append((abs(score) if name in BOTH_WAYS else score, name))
    return max(scores)
