from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .drift import CONSECUTIVE, drift_score
from .events import publish
from .models import Alarm, Reading, Sensor
from .schemas import ReadingIn, ReadingOut

SIGNAL_TEXT = {
    "rms": ("Titreşim", "{:.3f}"), "kurtosis": ("Darbe belirtisi", "{:.1f}"),
    "temperature": ("Sıcaklık", "{:.1f} °C"), "motor_current": ("Motor akımı", "{:.1f} A"),
    "pressure": ("Basınç", "{:.1f} bar"), "efficiency": ("Çalışma verimi", "{:.2f}"),
}


def describe(signal: str, value: float) -> tuple[str, str]:
    name, shape = SIGNAL_TEXT[signal]
    return name, shape.format(value).replace(".", ",")


def save_reading(db: Session, data: ReadingIn) -> Reading | None:
    """Tek ölçümü ekler ve işlemi tamamlar."""
    reading = add_reading(db, lock_sensors(db, {data.sensor_key})[data.sensor_key], data)
    db.commit()
    return reading


def lock_sensors(db: Session, keys: set[str]) -> dict[str, Sensor]:
    """Satır kilidi, aynı sensörün alarm değerlendirmelerini sıraya koyar. Sabit sıra kilitlenmeyi önler."""
    query = select(Sensor).where(Sensor.key.in_(keys)).order_by(Sensor.id).with_for_update()
    return {sensor.key: sensor for sensor in db.scalars(query)}


def add_reading(db: Session, sensor: Sensor, data: ReadingIn) -> Reading | None:
    """Ölçümü işleme ekler; daha önce kaydedildiyse None döner. Sensör önceden kilitlenmiş olmalı."""
    score, signal = drift_score(db, sensor, data) or (None, None)
    reading = db.scalar(
        insert(Reading)
        .values(
            sensor_id=sensor.id,
            anomaly_score=score,
            anomaly_signal=signal,
            **data.model_dump(exclude={"sensor_key"}),
        )
        .on_conflict_do_nothing(constraint="uq_readings_message")
        .returning(Reading)
    )
    if reading is None:
        return None
    evaluate_alarm(db, sensor, reading)
    publish(db, "reading", reading=ReadingOut.model_validate(reading).model_dump(mode="json"))
    return reading


def evaluate_alarm(db: Session, sensor: Sensor, reading: Reading) -> None:
    # Tek bir sıçrama yerine art arda gelen ölçümler alarm açar.
    # Son ölçüm sınırın altındaysa art arda aşım olamaz; sağlıklı veride sorguya gerek kalmaz.
    # Sınırın ait olduğu ölçüm bu mesajda yoksa alarm değerlendirilmez.
    value = getattr(reading, sensor.measure)
    if value is None or value < sensor.warning_limit:
        return
    last_resolved = db.scalar(
        select(Alarm.resolved_at)
        .where(Alarm.sensor_id == sensor.id, Alarm.status == "resolved")
        .order_by(Alarm.resolved_at.desc())
        .limit(1)
    )
    column = getattr(Reading, sensor.measure)
    query = select(Reading).where(
        Reading.sensor_id == sensor.id, Reading.run_id == reading.run_id, column.is_not(None)
    )
    if last_resolved is not None:
        query = query.where(Reading.received_at > last_resolved)
    recent = db.scalars(query.order_by(Reading.seq.desc()).limit(CONSECUTIVE)).all()
    # Geç gelen eski bir mesaj güncel durumu değiştirmemeli.
    if len(recent) < CONSECUTIVE or recent[0].id != reading.id:
        return

    lowest = min(getattr(item, sensor.measure) for item in recent)
    if lowest < sensor.warning_limit:
        return
    severity = "critical" if lowest >= sensor.critical_limit else "warning"
    limit = sensor.critical_limit if severity == "critical" else sensor.warning_limit
    shown_limit = f"{limit:g}".replace(".", ",")
    name, shown_value = describe(sensor.measure, value)
    reason = f"{name} art arda {CONSECUTIVE} ölçümde {shown_limit} sınırını aştı (son değer {shown_value})."

    active = db.scalar(select(Alarm).where(Alarm.sensor_id == sensor.id, Alarm.status != "resolved"))
    if active is None:
        active = Alarm(sensor_id=sensor.id, severity=severity, reason=reason, signal=sensor.measure)
        db.add(active)
    elif active.severity == "warning" and severity == "critical":
        active.severity, active.reason, active.signal = severity, reason, sensor.measure
    else:
        return
    db.flush()
    publish(db, "alarm", alarm_id=active.id)
