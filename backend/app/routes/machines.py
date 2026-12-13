from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import AwareDatetime
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..models import Alarm, Machine, Reading, Sensor
from ..schemas import CostIn, Limits, MachineIn, MachineOut, ReadingOut, SensorOut
from ..security import Admin, CurrentUser, Db

router = APIRouter(tags=["machines"])


# Her sensörün son çalıştırmasındaki son ölçümler; halkayı ek istek yapmadan çizmek için.
TRENDS = text("""
    SELECT s.id, latest.run_id, recent.trend, recent.scores, recent.signal, recent.age
    FROM sensors s
    JOIN LATERAL (
        SELECT run_id FROM readings WHERE sensor_id = s.id ORDER BY id DESC LIMIT 1
    ) latest ON true
    JOIN LATERAL (
        SELECT array_agg(value ORDER BY seq) FILTER (WHERE value IS NOT NULL) AS trend,
               array_agg(anomaly_score ORDER BY seq)
                   FILTER (WHERE s.baseline_since IS NULL OR received_at > s.baseline_since) AS scores,
               (array_agg(anomaly_signal ORDER BY seq DESC)
                   FILTER (WHERE s.baseline_since IS NULL OR received_at > s.baseline_since))[1] AS signal,
               EXTRACT(EPOCH FROM clock_timestamp() - max(received_at))::float AS age
        FROM (
            SELECT seq, anomaly_score, anomaly_signal, received_at,
                   CASE s.measure WHEN 'temperature' THEN temperature WHEN 'motor_current' THEN motor_current
                                  ELSE rms END AS value
            FROM readings
            WHERE sensor_id = s.id AND run_id = latest.run_id ORDER BY seq DESC LIMIT 72
        ) last_readings
    ) recent ON true
    WHERE s.id = ANY(:ids)
""")


def machine_views(db: Session, machines: list[Machine]) -> list[dict]:
    severities = active_severities(db)
    ids = [sensor.id for machine in machines for sensor in machine.sensors]
    trends = {row.id: row for row in db.execute(TRENDS, {"ids": ids})}

    def sensor_view(sensor: Sensor) -> dict:
        live = trends.get(sensor.id)
        return SensorOut.model_validate(sensor).model_dump() | {
            "run_id": live.run_id if live else None,
            "trend": (live.trend or []) if live else [],
            "scores": (live.scores or [])[-3:] if live else [],
            "signal": live.signal if live else None,
            "data_age_seconds": max(live.age, 0) if live else None,
        }

    def status(machine: Machine) -> str:
        active = severities.get(machine.id, set())
        return "critical" if "critical" in active else "warning" if active else "normal"

    return [
        {
            "id": machine.id, "name": machine.name, "location": machine.location,
            "downtime_cost": machine.downtime_cost, "status": status(machine),
            "sensors": [sensor_view(sensor) for sensor in machine.sensors],
        }
        for machine in machines
    ]


def active_severities(db: Session) -> dict[int, set[str]]:
    query = (
        select(Sensor.machine_id, Alarm.severity)
        .join(Alarm, Alarm.sensor_id == Sensor.id)
        .where(Alarm.status != "resolved")
    )
    result: dict[int, set[str]] = {}
    for owner, severity in db.execute(query):
        result.setdefault(owner, set()).add(severity)
    return result


@router.get("/machines", response_model=list[MachineOut])
def machines(db: Db, _: CurrentUser):
    rows = db.scalars(select(Machine).options(selectinload(Machine.sensors)).order_by(Machine.name))
    return machine_views(db, list(rows))


@router.post("/machines", response_model=MachineOut, status_code=201)
def create_machine(data: MachineIn, db: Db, _: Admin):
    machine = Machine(name=data.name, location=data.location, downtime_cost=data.downtime_cost)
    machine.sensors = [Sensor(**sensor.model_dump()) for sensor in data.sensors]
    db.add(machine)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Makine adı veya sensör anahtarı zaten kullanılıyor.") from error
    return machine_views(db, [machine])[0]


@router.get("/machines/{machine_id}", response_model=MachineOut)
def machine_detail(machine_id: int, db: Db, _: CurrentUser):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(404, "Makine bulunamadı.")
    return machine_views(db, [machine])[0]


@router.patch("/machines/{machine_id}", response_model=MachineOut)
def update_cost(machine_id: int, data: CostIn, db: Db, _: Admin):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(404, "Makine bulunamadı.")
    machine.downtime_cost = data.downtime_cost
    db.commit()
    return machine_views(db, [machine])[0]


@router.get("/sensors/{sensor_id}/readings", response_model=list[ReadingOut])
def sensor_readings(
    sensor_id: int,
    db: Db,
    _: CurrentUser,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    before_id: int | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 300,
):
    """En yeni ölçümleri döndürür; önceki sayfa için before_id kullanılır."""
    if db.get(Sensor, sensor_id) is None:
        raise HTTPException(404, "Sensör bulunamadı.")
    query = select(Reading).where(Reading.sensor_id == sensor_id)
    if start is not None:
        query = query.where(Reading.measured_at >= start)
    if end is not None:
        query = query.where(Reading.measured_at <= end)
    if before_id is not None:
        query = query.where(Reading.id < before_id)
    return db.scalars(query.order_by(Reading.id.desc()).limit(limit)).all()


@router.patch("/sensors/{sensor_id}/limits", response_model=SensorOut)
def update_limits(sensor_id: int, data: Limits, db: Db, _: Admin):
    sensor = db.get(Sensor, sensor_id)
    if sensor is None:
        raise HTTPException(404, "Sensör bulunamadı.")
    sensor.warning_limit, sensor.critical_limit = data.warning_limit, data.critical_limit
    db.commit()
    return sensor


@router.post("/sensors/{sensor_id}/baseline", response_model=SensorOut)
def relearn_baseline(sensor_id: int, db: Db, _: Admin):
    """Makine bilinçli olarak değiştiğinde normalini yeniden öğretir. Alarm sınırlarını etkilemez."""
    sensor = db.get(Sensor, sensor_id)
    if sensor is None:
        raise HTTPException(404, "Sensör bulunamadı.")
    active = select(Alarm.id).where(Alarm.sensor_id == sensor_id, Alarm.status != "resolved")
    if db.scalar(active) is not None:
        raise HTTPException(409, "Önce açık alarmın bakımını tamamla.")
    sensor.baseline_since = func.clock_timestamp()
    db.commit()
    return sensor
