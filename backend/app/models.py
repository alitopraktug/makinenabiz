from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('admin', 'technician')", name="ck_users_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(String(20))


class Machine(Base):
    __tablename__ = "machines"
    __table_args__ = (CheckConstraint("downtime_cost >= 0", name="ck_machines_downtime_cost"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    location: Mapped[str] = mapped_column(String(100))
    # Makine durursa bir saatlik kayıp (TL). Bakım sırasını belirlemek için yönetici girer.
    downtime_cost: Mapped[float | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    sensors: Mapped[list["Sensor"]] = relationship(back_populates="machine", order_by="Sensor.id")


class Sensor(Base):
    __tablename__ = "sensors"
    __table_args__ = (
        CheckConstraint("warning_limit > 0 AND critical_limit > warning_limit", name="ck_sensors_limits"),
        CheckConstraint("measure IN ('rms', 'temperature', 'motor_current')", name="ck_sensors_measure"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"), index=True)
    key: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    # Alarm sınırlarının ve nabız halkasının ait olduğu ölçüm.
    measure: Mapped[str] = mapped_column(String(20), server_default="rms")
    warning_limit: Mapped[float]
    critical_limit: Mapped[float]
    # Yönetici makineyi sağlıklı bulursa normal, bu andan sonraki ölçümlerden yeniden öğrenilir.
    baseline_since: Mapped[datetime | None]
    machine: Mapped[Machine] = relationship(back_populates="sensors")


class Reading(Base):
    __tablename__ = "readings"
    __table_args__ = (
        UniqueConstraint("sensor_id", "run_id", "seq", name="uq_readings_message"),
        Index("ix_readings_sensor_time", "sensor_id", "measured_at"),
        Index("ix_readings_sensor_latest", "sensor_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sensor_id: Mapped[int] = mapped_column(ForeignKey("sensors.id"))
    run_id: Mapped[str] = mapped_column(String(64))
    seq: Mapped[int]
    measured_at: Mapped[datetime]
    received_at: Mapped[datetime] = mapped_column(server_default=func.clock_timestamp())
    rms: Mapped[float | None]
    kurtosis: Mapped[float | None]
    skewness: Mapped[float | None]
    peak: Mapped[float | None]
    crest_factor: Mapped[float | None]
    temperature: Mapped[float | None]
    motor_current: Mapped[float | None]
    pressure: Mapped[float | None]
    # Makine yük altındayken ürettiği iş; örneğin kompresörde dakikadaki basınç artışı.
    efficiency: Mapped[float | None]
    anomaly_score: Mapped[float | None]
    anomaly_signal: Mapped[str | None] = mapped_column(String(20))


class Alarm(Base):
    __tablename__ = "alarms"
    __table_args__ = (
        CheckConstraint("severity IN ('warning', 'critical')", name="ck_alarms_severity"),
        CheckConstraint("status IN ('open', 'acknowledged', 'resolved')", name="ck_alarms_status"),
        # Aynı sensörde tek aktif alarm kuralını eşzamanlı yazımlarda da korur.
        Index("uq_alarms_active_sensor", "sensor_id", unique=True, postgresql_where=text("status <> 'resolved'")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sensor_id: Mapped[int] = mapped_column(ForeignKey("sensors.id"))
    severity: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(300))
    signal: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default="open")
    opened_at: Mapped[datetime] = mapped_column(server_default=func.clock_timestamp())
    acknowledged_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None]
    sensor: Mapped[Sensor] = relationship()
    work_order: Mapped["WorkOrder | None"] = relationship(back_populates="alarm")


class WorkOrder(Base):
    __tablename__ = "work_orders"
    __table_args__ = (CheckConstraint("status IN ('open', 'completed')", name="ck_work_orders_status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    alarm_id: Mapped[int] = mapped_column(ForeignKey("alarms.id"), unique=True)
    assigned_to: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), server_default="open")
    note: Mapped[str | None] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    completed_at: Mapped[datetime | None]
    alarm: Mapped[Alarm] = relationship(back_populates="work_order")
    technician: Mapped[User] = relationship()
