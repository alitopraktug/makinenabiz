from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import AwareDatetime
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..models import Alarm, Machine, Reading, Sensor
from ..schemas import Limits, MachineIn, MachineOut, ReadingOut, SensorOut
from ..security import Admin, CurrentUser, Db

router = APIRouter(tags=["machines"])


def machine_view(machine: Machine, severities: set[str]) -> dict:
    status = "critical" if "critical" in severities else "warning" if severities else "normal"
    return {
        "id": machine.id, "name": machine.name, "location": machine.location,
        "status": status, "sensors": machine.sensors,
    }


def active_severities(db: Session, machine_id: int | None = None) -> dict[int, set[str]]:
    query = (
        select(Sensor.machine_id, Alarm.severity)
        .join(Alarm, Alarm.sensor_id == Sensor.id)
        .where(Alarm.status != "resolved")
    )
    if machine_id is not None:
        query = query.where(Sensor.machine_id == machine_id)
    result: dict[int, set[str]] = {}
    for owner, severity in db.execute(query):
        result.setdefault(owner, set()).add(severity)
    return result


@router.get("/machines", response_model=list[MachineOut])
def machines(db: Db, _: CurrentUser):
    severities = active_severities(db)
    rows = db.scalars(select(Machine).options(selectinload(Machine.sensors)).order_by(Machine.name))
    return [machine_view(row, severities.get(row.id, set())) for row in rows]


@router.post("/machines", response_model=MachineOut, status_code=201)
def create_machine(data: MachineIn, db: Db, _: Admin):
    machine = Machine(name=data.name, location=data.location)
    machine.sensors = [Sensor(**sensor.model_dump()) for sensor in data.sensors]
    db.add(machine)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Makine adı veya sensör anahtarı zaten kullanılıyor.") from error
    return machine_view(machine, set())


@router.get("/machines/{machine_id}", response_model=MachineOut)
def machine_detail(machine_id: int, db: Db, _: CurrentUser):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(404, "Makine bulunamadı.")
    return machine_view(machine, active_severities(db, machine_id).get(machine_id, set()))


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
