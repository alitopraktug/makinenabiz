import os
from datetime import UTC, datetime, timedelta

URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://makinenabiz:local-only@127.0.0.1:55432/makinenabiz_test"
)
if not URL.endswith("_test"):
    raise RuntimeError("Testler yalnızca adı _test ile biten veritabanında çalışır.")
os.environ["DATABASE_URL"] = URL
os.environ["JWT_SECRET"] = "test-only-secret-" + "x" * 32

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Machine, Sensor, User  # noqa: E402
from app.routes.auth import limiter  # noqa: E402
from app.schemas import ReadingIn  # noqa: E402
from app.security import create_token, hasher  # noqa: E402

PASSWORD = "test-password"
PASSWORD_HASH = hasher.hash(PASSWORD)


@pytest.fixture(scope="session", autouse=True)
def schema():
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def db():
    with SessionLocal() as session:
        session.execute(text(
            "TRUNCATE work_orders, alarms, readings, sensors, machines, users RESTART IDENTITY CASCADE"
        ))
        session.add_all([
            User(email=f"{name}@example.test", name=name, role=role, password_hash=PASSWORD_HASH)
            for name, role in (("admin", "admin"), ("tech", "technician"), ("other", "technician"))
        ])
        machine = Machine(name="Motor", location="Hat A")
        machine.sensors = [Sensor(key="motor", name="Rulman", warning_limit=1, critical_limit=2)]
        session.add(machine)
        session.commit()
        yield session


@pytest.fixture
def client(db):
    limiter.failures.clear()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth(db):
    def headers(name: str) -> dict[str, str]:
        user = db.query(User).filter_by(name=name).one()
        return {"Authorization": f"Bearer {create_token(user)}"}
    return headers


def reading(seq: int, rms: float = 0.5, **changes) -> ReadingIn:
    values = {
        "sensor_key": "motor", "run_id": "run-1", "seq": seq,
        "measured_at": datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=seq),
        "rms": rms, "kurtosis": 3, "skewness": 0, "peak": (rms or 0) * 3, "crest_factor": 3,
    }
    return ReadingIn(**(values | changes))
