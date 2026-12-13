from datetime import datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Key = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")]
Number = Annotated[float, Field(allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
NonNegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Measure = Literal["rms", "temperature", "motor_current"]
VIBRATION = ("rms", "kurtosis", "skewness", "peak", "crest_factor")


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class UserOut(Out):
    id: int
    name: str
    email: str
    role: Literal["admin", "technician"]


class LoginOut(BaseModel):
    token: str
    user: UserOut


class Limits(BaseModel):
    warning_limit: Positive
    critical_limit: Positive

    @model_validator(mode="after")
    def ordered(self):
        if self.critical_limit <= self.warning_limit:
            raise ValueError("Kritik sınır uyarı sınırından büyük olmalı.")
        return self


class SensorIn(Limits):
    key: Key
    name: Name
    measure: Measure = "rms"


class CostIn(BaseModel):
    downtime_cost: Annotated[float, Field(ge=0, le=1_000_000_000)] | None = None


class MachineIn(CostIn):
    name: Name
    location: Name
    sensors: list[SensorIn] = Field(min_length=1, max_length=20)


class SensorOut(Out):
    id: int
    key: str
    name: str
    measure: Measure
    warning_limit: float
    critical_limit: float


class SensorLiveOut(SensorOut):
    run_id: str | None
    trend: list[float]
    scores: list[float | None]
    signal: str | None
    data_age_seconds: float | None


class MachineOut(Out):
    id: int
    name: str
    location: str
    downtime_cost: float | None
    status: Literal["normal", "warning", "critical"]
    sensors: list[SensorLiveOut]


class ReadingIn(BaseModel):
    sensor_key: Key
    run_id: str = Field(min_length=1, max_length=64, pattern=r"^[\w.-]+$")
    seq: int = Field(ge=0, le=2_147_483_647)
    measured_at: AwareDatetime
    rms: NonNegative | None = None
    kurtosis: Number | None = None
    skewness: Number | None = None
    peak: NonNegative | None = None
    crest_factor: NonNegative | None = None
    temperature: Annotated[float, Field(ge=-100, le=1000)] | None = None
    motor_current: NonNegative | None = None
    pressure: NonNegative | None = None
    efficiency: Number | None = None

    @model_validator(mode="after")
    def something_measured(self):
        missing = [getattr(self, name) is None for name in VIBRATION]
        if any(missing) and not all(missing):
            raise ValueError("Titreşim değerleri ya birlikte gönderilmeli ya da hiç gönderilmemeli.")
        others = (self.temperature, self.motor_current, self.pressure, self.efficiency)
        if all(missing) and all(value is None for value in others):
            raise ValueError("En az bir ölçüm gönderilmeli.")
        return self


class ReadingOut(Out):
    id: int
    sensor_id: int
    run_id: str
    seq: int
    measured_at: datetime
    rms: float | None
    kurtosis: float | None
    skewness: float | None
    peak: float | None
    crest_factor: float | None
    temperature: float | None
    motor_current: float | None
    pressure: float | None
    efficiency: float | None
    anomaly_score: float | None
    anomaly_signal: str | None


class AlarmOut(BaseModel):
    id: int
    sensor_id: int
    sensor_name: str
    machine_id: int
    machine_name: str
    severity: str
    reason: str
    status: str
    opened_at: datetime
    resolved_at: datetime | None
    work_order_id: int | None


class WorkOrderIn(BaseModel):
    assigned_to: int


class CompleteIn(BaseModel):
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]


class WorkOrderOut(BaseModel):
    id: int
    alarm_id: int
    machine_id: int
    machine_name: str
    location: str
    sensor_id: int
    sensor_name: str
    reason: str
    signal: str
    severity: str
    assigned_to: int
    technician_name: str
    status: str
    note: str | None
    created_at: datetime
    completed_at: datetime | None
