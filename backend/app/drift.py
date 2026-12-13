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

# 1: artış, -1: düşüş, 0: iki yön de arıza belirtisidir. Akım, kayış koparsa veya pompa boşa dönerse düşer.
SIGNALS = {"rms": 1, "kurtosis": 1, "temperature": 1, "motor_current": 0, "pressure": -1}
# Verim, normalinin %25'ine inince skor tam LIMIT olur. Oran gerçek kompresör verisinde seçildi.
EFFICIENCY_SPREAD = (1 - 0.25) / LIMIT
MIN_EFFICIENCY_BASELINE = 10
# Yüke bağlı ölçümler. Verim biliniyorsa yalnızca çok çalışmak uyarı sebebi sayılmaz.
LOAD_SIGNALS = {"temperature", "motor_current", "pressure"}


def deviation(value: float, baseline: list[float]) -> float:
    mean = fmean(baseline)
    spread = max(pstdev(baseline), abs(mean) * MIN_SPREAD, 1e-9)
    return (value - mean) / spread


def drift_score(db: Session, sensor: Sensor, reading: ReadingIn) -> tuple[float, str] | None:
    """En çok sapan sinyali ve sapmasını verir; birim, sağlıklı dönemin standart sapmasıdır."""
    query = select(*(getattr(Reading, name) for name in SIGNALS), Reading.efficiency).where(
        Reading.sensor_id == sensor.id, Reading.run_id == reading.run_id, Reading.seq < reading.seq
    )
    if sensor.baseline_since is not None:
        query = query.where(Reading.received_at > sensor.baseline_since)
    baseline = db.execute(query.order_by(Reading.seq).limit(BASELINE)).all()
    if len(baseline) < BASELINE:
        return None
    scores = []
    # Makine durduğunda verim ölçülemez; bu yüzden boş değerler normalin dışında bırakılır.
    efficiency = [row.efficiency for row in baseline if row.efficiency is not None]
    knows_efficiency = len(efficiency) >= MIN_EFFICIENCY_BASELINE and fmean(efficiency) > 0
    if knows_efficiency and reading.efficiency is not None:
        scores.append(((1 - reading.efficiency / fmean(efficiency)) / EFFICIENCY_SPREAD, "efficiency"))
    for index, (name, direction) in enumerate(SIGNALS.items()):
        value, normal = getattr(reading, name), [row[index] for row in baseline]
        # Her makinede her ölçüm bulunmaz; normali tam öğrenilmeyen sinyal değerlendirilmez.
        if value is None or None in normal or (knows_efficiency and name in LOAD_SIGNALS):
            continue
        score = deviation(value, normal)
        scores.append((score * direction if direction else abs(score), name))
    return max(scores, default=None)
