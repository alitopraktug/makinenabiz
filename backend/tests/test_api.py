from datetime import UTC, datetime, timedelta

import jwt
import pytest
from starlette.websockets import WebSocketDisconnect

from app.config import settings
from app.limiter import AttemptLimiter
from app.main import hub
from app.readings import save_reading

from .conftest import PASSWORD, reading

MACHINE = {
    "name": "Pompa", "location": "Hat B",
    "sensors": [{"key": "pompa", "name": "Rulman", "warning_limit": 1, "critical_limit": 2}],
}


def open_alarm(db, start=0):
    for seq in range(start, start + 3):
        save_reading(db, reading(seq, 1.5))


def test_login(client):
    ok = client.post("/auth/login", json={"email": " ADMIN@example.test ", "password": PASSWORD})
    assert ok.status_code == 200 and ok.json()["user"]["role"] == "admin"
    assert "password_hash" not in ok.json()["user"]
    for email in ("admin@example.test", "missing@example.test"):
        assert client.post("/auth/login", json={"email": email, "password": "wrong"}).status_code == 401


def test_repeated_failed_logins_are_blocked(client):
    def attempt(email, password):
        return client.post("/auth/login", json={"email": email, "password": password})

    for _ in range(5):
        assert attempt("admin@example.test", "wrong").status_code == 401
    blocked = attempt("ADMIN@example.test", PASSWORD)
    assert blocked.status_code == 429 and 0 < int(blocked.headers["Retry-After"]) <= 900
    assert attempt("tech@example.test", PASSWORD).status_code == 200


def test_attempt_limit_expires(monkeypatch):
    now = [100.0]
    monkeypatch.setattr("app.limiter.time.monotonic", lambda: now[0])
    attempts = AttemptLimiter(attempts=2, window=10, capacity=2)
    attempts.fail("a")
    attempts.fail("a")
    assert attempts.retry_after("a") == 11
    now[0] += 10
    assert attempts.retry_after("a") == 0
    for key in "bcd":
        attempts.fail(key)
    assert len(attempts.failures) == 2


def test_invalid_tokens_are_rejected(client):
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) - timedelta(seconds=1)}, settings.jwt_secret, algorithm="HS256"
    )
    forged = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) + timedelta(hours=1)}, "another-secret-" + "y" * 32, algorithm="HS256"
    )
    for token in (expired, forged, "bozuk"):
        assert client.get("/machines", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    assert client.get("/machines").status_code == 401


def test_only_admin_manages_machines(client, auth):
    assert client.post("/machines", json=MACHINE, headers=auth("tech")).status_code == 403
    assert client.post("/machines", json=MACHINE, headers=auth("admin")).status_code == 201
    assert client.post("/machines", json=MACHINE, headers=auth("admin")).status_code == 409
    limits = {"warning_limit": 3, "critical_limit": 2}
    assert client.patch("/sensors/1/limits", json=limits, headers=auth("admin")).status_code == 422
    limits["critical_limit"] = 4
    assert client.patch("/sensors/1/limits", json=limits, headers=auth("tech")).status_code == 403
    assert client.patch("/sensors/1/limits", json=limits, headers=auth("admin")).json()["critical_limit"] == 4


def test_admin_can_relearn_the_normal_level(client, db, auth):
    def scores():
        return client.get("/machines", headers=auth("tech")).json()[0]["sensors"][0]["scores"]

    def send(start, count, rms):
        for seq in range(start, start + count):
            save_reading(db, reading(seq, rms))

    send(0, 20, 0.5)
    send(20, 3, 0.8)
    assert min(scores()) > 5
    assert client.post("/sensors/1/baseline", headers=auth("tech")).status_code == 403
    assert client.post("/sensors/1/baseline", headers=auth("admin")).status_code == 200
    assert scores() == []
    db.expire_all()
    send(23, 20, 0.8)
    assert scores() == [None] * 3
    send(43, 3, 0.8)
    assert scores() == [0, 0, 0]
    send(46, 3, 1.5)
    assert client.post("/sensors/1/baseline", headers=auth("admin")).status_code == 409


def test_early_warning_becomes_a_work_order(client, db, auth):
    def ask(user="admin", technician=2):
        return client.post("/sensors/1/inspection", json={"assigned_to": technician}, headers=auth(user))

    for seq in range(22):
        save_reading(db, reading(seq, temperature=50 if seq < 20 else 70))
    assert ask().status_code == 409
    save_reading(db, reading(22, temperature=70))
    sensor = client.get("/machines", headers=auth("tech")).json()[0]["sensors"][0]
    assert sensor["signal"] == "temperature"
    assert ask("tech").status_code == 403
    assert ask(technician=1).status_code == 422
    assert client.get("/alarms", headers=auth("tech")).json() == []
    order = ask()
    assert order.status_code == 201
    assert order.json()["reason"] == "Erken uyarı: sıcaklık makinenin normalinden uzaklaştı (son değer 70,0 °C)."
    assert order.json()["signal"] == "temperature"
    assert ask().status_code == 409
    complete = f"/work-orders/{order.json()['id']}/complete"
    done = client.post(complete, json={"note": "Fan temizlendi"}, headers=auth("tech"))
    assert done.status_code == 200
    client.post("/sensors/1/baseline", headers=auth("admin"))
    assert ask().status_code == 409


def test_trend_follows_the_chosen_measure(client, db, auth):
    pump = {"name": "Kompresör", "location": "Hat C", "sensors": [
        {"key": "komp", "name": "Motor", "measure": "motor_current", "warning_limit": 5, "critical_limit": 7}]}
    assert client.post("/machines", json=pump, headers=auth("admin")).status_code == 201
    empty = dict.fromkeys(("rms", "kurtosis", "skewness", "peak", "crest_factor"))
    for seq, current in enumerate((2, None, 3)):
        values = empty | {"motor_current": current, "pressure": 9}
        save_reading(db, reading(seq, sensor_key="komp", **values))
    sensor = client.get("/machines/2", headers=auth("tech")).json()["sensors"][0]
    assert sensor["measure"] == "motor_current" and sensor["trend"] == [2, 3]


def test_only_admin_sets_downtime_cost(client, auth):
    cost = {"downtime_cost": 12000}
    assert client.patch("/machines/1", json=cost, headers=auth("tech")).status_code == 403
    assert client.patch("/machines/1", json={"downtime_cost": -1}, headers=auth("admin")).status_code == 422
    assert client.patch("/machines/1", json=cost, headers=auth("admin")).json()["downtime_cost"] == 12000
    assert client.patch("/machines/99", json=cost, headers=auth("admin")).status_code == 404


def test_readings_are_paginated(client, db, auth):
    for seq in range(5):
        save_reading(db, reading(seq))
    first = client.get("/sensors/1/readings?limit=2", headers=auth("tech")).json()
    second = client.get(f"/sensors/1/readings?limit=2&before_id={first[-1]['id']}", headers=auth("tech")).json()
    assert [row["seq"] for row in first + second] == [4, 3, 2, 1]


def test_machines_include_trend_and_data_age(client, db, auth):
    empty = client.get("/machines", headers=auth("tech")).json()[0]["sensors"][0]
    assert empty["trend"] == [] and empty["data_age_seconds"] is None
    save_reading(db, reading(0, 0.9, run_id="old-run"))
    for seq in (1, 0, 2):
        save_reading(db, reading(seq, 0.1 * (seq + 1)))
    sensor = client.get("/machines", headers=auth("tech")).json()[0]["sensors"][0]
    assert sensor["run_id"] == "run-1"
    assert sensor["trend"] == pytest.approx([0.1, 0.2, 0.3])
    assert sensor["scores"] == [None, None, None]
    assert 0 <= sensor["data_age_seconds"] < 10


def test_alarm_to_completed_work_order(client, db, auth):
    open_alarm(db)
    assert client.get("/machines", headers=auth("tech")).json()[0]["status"] == "warning"
    alarm = client.get("/alarms", headers=auth("tech")).json()[0]
    url = f"/alarms/{alarm['id']}/work-orders"
    assert client.post(url, json={"assigned_to": 2}, headers=auth("tech")).status_code == 403
    assert client.post(url, json={"assigned_to": 1}, headers=auth("admin")).status_code == 422
    order = client.post(url, json={"assigned_to": 2}, headers=auth("admin"))
    assert order.status_code == 201
    assert (order.json()["signal"], order.json()["sensor_id"]) == ("rms", alarm["sensor_id"])
    assert client.post(url, json={"assigned_to": 2}, headers=auth("admin")).status_code == 409

    complete = f"/work-orders/{order.json()['id']}/complete"
    note = {"note": "Rulman değiştirildi."}
    assert client.get("/work-orders", headers=auth("other")).json() == []
    assert client.post(complete, json=note, headers=auth("other")).status_code == 404
    assert client.post(complete, json={"note": "  "}, headers=auth("tech")).status_code == 422
    done = client.post(complete, json=note, headers=auth("tech"))
    assert done.status_code == 200 and done.json()["status"] == "completed"
    # Yanıtı kaybolan telefon aynı notu yeniden gönderebilir; farklı not ise kaydın üstüne yazamaz.
    again = client.post(complete, json=note, headers=auth("tech"))
    assert again.status_code == 200 and again.json() == done.json()
    assert client.post(complete, json={"note": "Başka not"}, headers=auth("tech")).status_code == 409
    assert client.get("/alarms", headers=auth("tech")).json() == []
    assert client.get("/machines", headers=auth("tech")).json()[0]["status"] == "normal"


def test_live_stream(client, db, auth):
    assert hub.listening.wait(5)
    with client.websocket_connect("/live") as socket:
        socket.send_text(auth("tech")["Authorization"].removeprefix("Bearer "))
        assert socket.receive_json() == {"type": "ready"}
        save_reading(db, reading(0))
        event = socket.receive_json()
        assert event["type"] == "reading" and event["reading"]["seq"] == 0


def test_live_stream_rejects_invalid_token(client):
    with client.websocket_connect("/live") as socket:
        socket.send_text("bozuk")
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
    assert closed.value.code == 4401
