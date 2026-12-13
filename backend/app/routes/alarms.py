from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..drift import CONSECUTIVE, LIMIT
from ..events import publish
from ..models import Alarm, Reading, Sensor, User, WorkOrder
from ..readings import describe
from ..schemas import AlarmOut, CompleteIn, WorkOrderIn, WorkOrderOut
from ..security import Admin, CurrentUser, Db

router = APIRouter(tags=["alarms"])

ALARM_LOADS = (joinedload(Alarm.sensor).joinedload(Sensor.machine), joinedload(Alarm.work_order))
ORDER_LOADS = (
    joinedload(WorkOrder.alarm).joinedload(Alarm.sensor).joinedload(Sensor.machine),
    joinedload(WorkOrder.technician),
)


def alarm_view(alarm: Alarm) -> AlarmOut:
    return AlarmOut(
        id=alarm.id, sensor_id=alarm.sensor_id, sensor_name=alarm.sensor.name,
        machine_id=alarm.sensor.machine_id, machine_name=alarm.sensor.machine.name,
        severity=alarm.severity, reason=alarm.reason, status=alarm.status,
        opened_at=alarm.opened_at, resolved_at=alarm.resolved_at,
        work_order_id=alarm.work_order.id if alarm.work_order else None,
    )


def order_view(order: WorkOrder) -> WorkOrderOut:
    alarm = order.alarm
    return WorkOrderOut(
        id=order.id, alarm_id=alarm.id, machine_id=alarm.sensor.machine_id,
        machine_name=alarm.sensor.machine.name, location=alarm.sensor.machine.location,
        sensor_id=alarm.sensor_id, sensor_name=alarm.sensor.name,
        reason=alarm.reason, signal=alarm.signal, severity=alarm.severity, assigned_to=order.assigned_to,
        technician_name=order.technician.name, status=order.status, note=order.note,
        created_at=order.created_at, completed_at=order.completed_at,
    )


def locked_active_alarm(db: Session, alarm_id: int) -> Alarm:
    alarm = db.scalar(select(Alarm).where(Alarm.id == alarm_id).with_for_update())
    if alarm is None:
        raise HTTPException(404, "Alarm bulunamadı.")
    if alarm.status == "resolved":
        raise HTTPException(409, "Bu alarm zaten çözülmüş.")
    return alarm


@router.get("/alarms", response_model=list[AlarmOut])
def alarms(
    db: Db,
    _: CurrentUser,
    state: Literal["active", "resolved", "all"] = "active",
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
):
    query = select(Alarm).options(*ALARM_LOADS).order_by(Alarm.id.desc()).limit(limit)
    if state == "active":
        query = query.where(Alarm.status != "resolved")
    elif state == "resolved":
        query = query.where(Alarm.status == "resolved")
    return [alarm_view(alarm) for alarm in db.scalars(query)]


@router.post("/alarms/{alarm_id}/acknowledge", response_model=AlarmOut)
def acknowledge(alarm_id: int, db: Db, user: CurrentUser):
    alarm = locked_active_alarm(db, alarm_id)
    if alarm.status == "open":
        alarm.status, alarm.acknowledged_by = "acknowledged", user.id
        publish(db, "alarm", alarm_id=alarm.id)
        db.commit()
    return alarm_view(alarm)


@router.post("/alarms/{alarm_id}/work-orders", response_model=WorkOrderOut, status_code=201)
def create_work_order(alarm_id: int, data: WorkOrderIn, db: Db, admin: Admin):
    alarm = locked_active_alarm(db, alarm_id)
    if alarm.work_order is not None:
        raise HTTPException(409, "Bu alarm için iş emri zaten var.")
    return order_view(assign(db, alarm, data.assigned_to, admin))


def assign(db: Session, alarm: Alarm, technician_id: int, admin: User) -> WorkOrder:
    technician = db.get(User, technician_id)
    if technician is None or technician.role != "technician":
        raise HTTPException(422, "Geçerli bir teknisyen seçin.")
    order = WorkOrder(alarm=alarm, technician=technician)
    db.add(order)
    if alarm.status == "open":
        alarm.status, alarm.acknowledged_by = "acknowledged", admin.id
    db.flush()
    publish(db, "work_order", work_order_id=order.id)
    db.commit()
    return order


@router.post("/sensors/{sensor_id}/inspection", response_model=WorkOrderOut, status_code=201)
def create_inspection(sensor_id: int, data: WorkOrderIn, db: Db, admin: Admin):
    """Erken uyarıyı, alarm sınırı beklenmeden bakım işine çevirir."""
    # Veri alma da aynı satırı kilitler; bu sırada ikinci bir alarm açılamaz.
    sensor = db.scalar(select(Sensor).where(Sensor.id == sensor_id).with_for_update())
    if sensor is None:
        raise HTTPException(404, "Sensör bulunamadı.")
    active = select(Alarm.id).where(Alarm.sensor_id == sensor_id, Alarm.status != "resolved")
    if db.scalar(active) is not None:
        raise HTTPException(409, "Bu ölçüm noktası için zaten açık bir iş var.")
    run = select(Reading.run_id).where(Reading.sensor_id == sensor_id).order_by(Reading.id.desc()).limit(1)
    query = select(Reading).where(Reading.sensor_id == sensor_id, Reading.run_id == run.scalar_subquery())
    if sensor.baseline_since is not None:
        query = query.where(Reading.received_at > sensor.baseline_since)
    recent = db.scalars(query.order_by(Reading.seq.desc()).limit(CONSECUTIVE)).all()
    if len(recent) < CONSECUTIVE or any((row.anomaly_score or 0) < LIMIT for row in recent):
        raise HTTPException(409, "Makine artık normalinden sapmıyor.")
    alarm = Alarm(
        sensor=sensor, severity="warning", reason=early_reason(recent[0]), signal=recent[0].anomaly_signal or "rms"
    )
    db.add(alarm)
    return order_view(assign(db, alarm, data.assigned_to, admin))


def early_reason(reading: Reading) -> str:
    # Sinyal adı eklenmeden önce kaydedilmiş ölçümlerde ad yoktur.
    signal = reading.anomaly_signal or "rms"
    name, value = describe(signal, getattr(reading, signal))
    return f"Erken uyarı: {name.lower()} makinenin normalinden uzaklaştı (son değer {value})."


@router.get("/work-orders", response_model=list[WorkOrderOut])
def work_orders(db: Db, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=200)] = 100):
    query = select(WorkOrder).options(*ORDER_LOADS).order_by(WorkOrder.id.desc()).limit(limit)
    if user.role == "technician":
        query = query.where(WorkOrder.assigned_to == user.id)
    return [order_view(order) for order in db.scalars(query)]


@router.post("/work-orders/{order_id}/complete", response_model=WorkOrderOut)
def complete_work_order(order_id: int, data: CompleteIn, db: Db, user: CurrentUser):
    order = db.scalar(select(WorkOrder).where(WorkOrder.id == order_id).with_for_update())
    # Başkasının iş emrinin varlığı da belli edilmez.
    if order is None or order.assigned_to != user.id:
        raise HTTPException(404, "İş emri bulunamadı.")
    if order.status == "completed":
        # Bağlantı yanıt gelmeden koptuysa telefon aynı notu yeniden gönderir; ikinci istek hata sayılmaz.
        if order.note == data.note:
            return order_view(order)
        raise HTTPException(409, "Bu iş emri zaten tamamlanmış.")
    order.status, order.note, order.completed_at = "completed", data.note, func.clock_timestamp()
    order.alarm.status, order.alarm.resolved_at = "resolved", func.clock_timestamp()
    publish(db, "work_order", work_order_id=order.id)
    db.commit()
    db.refresh(order)
    return order_view(order)
