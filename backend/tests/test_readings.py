import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import numpy as np
import paho.mqtt.client as mqtt
import pytest
from pydantic import ValidationError
from simulator.features import features
from simulator.sources import operating_values, synthetic
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from app.config import settings
from app.db import SessionLocal
from app.ingest import Ingestor
from app.models import Alarm, Reading, Sensor
from app.readings import save_reading
from app.schemas import VIBRATION

from .conftest import reading


def count(db, model):
    db.rollback()
    return db.scalar(select(func.count()).select_from(model))


def test_duplicate_message_is_saved_once(db):
    assert save_reading(db, reading(0)) is not None
    assert save_reading(db, reading(0)) is None
    assert count(db, Reading) == 1


def test_alarm_needs_consecutive_high_readings(db):
    for seq, rms in enumerate([1.5, 1.5, 0.5, 1.5, 1.5]):
        save_reading(db, reading(seq, rms))
    assert count(db, Alarm) == 0
    save_reading(db, reading(5, 1.5))
    assert count(db, Alarm) == 1


def test_active_alarm_escalates_without_duplicate(db):
    for seq, rms in enumerate([1.5] * 4 + [2.5] * 4 + [1.5] * 3):
        save_reading(db, reading(seq, rms))
    assert db.scalars(select(Alarm.severity)).all() == ["critical"]


def test_drift_warns_before_the_alarm_limit(db):
    """Sağlıklı veride sessiz kalır, bozulmayı sınır aşılmadan önce gösterir."""
    def scores(healthy, run_id):
        result = []
        for seq, (_, signal) in enumerate(synthetic(100, seed=3, healthy=healthy)):
            saved = save_reading(db, reading(seq, run_id=run_id, **features(signal)))
            result.append((saved.rms, saved.anomaly_score))
        return result

    healthy = scores(True, "healthy")
    assert [score for _, score in healthy[:20]] == [None] * 20
    assert max(score for _, score in healthy[20:]) < 5
    failing = scores(False, "failing")
    first_drift = next(index for index, (_, score) in enumerate(failing) if score and score >= 5)
    first_limit = next(index for index, (rms, _) in enumerate(failing) if rms >= 0.15)
    assert 60 <= first_drift < first_limit


@pytest.mark.parametrize(("fault", "signal"), [
    ("asiri-isinma", "temperature"), ("zorlanma", "motor_current"), ("bosa-donme", "motor_current"), ("yok", None),
])
def test_drift_names_the_failing_signal(db, fault, signal):
    """Titreşim sağlıklıyken sıcaklık veya akım arızasını fark eder."""
    saved = [save_reading(db, reading(seq, **values)) for seq, values in enumerate(operating_values(100, fault))]
    high = [row for row in saved if (row.anomaly_score or 0) >= 5]
    assert {row.anomaly_signal for row in high} == ({signal} if signal else set())
    assert not high or high[0].seq >= 60
    assert count(db, Alarm) == 0


def bare(seq, **values):
    """Titreşim sensörü olmayan makinenin ölçümü."""
    return reading(seq, **dict.fromkeys(VIBRATION), **values)


def test_machine_without_vibration_sensor(db):
    sensor = db.scalar(select(Sensor))
    sensor.measure, sensor.warning_limit, sensor.critical_limit = "motor_current", 5, 7
    db.commit()
    for seq in range(20):
        save_reading(db, bare(seq, motor_current=2, pressure=9))
    saved = save_reading(db, bare(20, motor_current=2, pressure=7))
    assert saved.anomaly_signal == "pressure" and saved.anomaly_score > 5
    assert save_reading(db, bare(21, motor_current=2, pressure=11)).anomaly_score == 0
    for seq in range(22, 25):
        save_reading(db, bare(seq, motor_current=5.5, pressure=9))
    assert db.scalar(select(Alarm.reason)) == "Motor akımı art arda 3 ölçümde 5 sınırını aştı (son değer 5,5 A)."


def test_hard_work_is_normal_while_it_pays_off(db):
    """Verim korunuyorsa yüksek akım uyarı vermez; verim düşerse verir."""
    for seq in range(20):
        save_reading(db, bare(seq, motor_current=1.2, temperature=56, efficiency=None if seq % 4 == 0 else 1.2))
    busy = save_reading(db, bare(20, motor_current=5.5, temperature=75, efficiency=1.0))
    assert busy.anomaly_signal == "efficiency" and busy.anomaly_score < 5
    assert save_reading(db, bare(21, motor_current=0, temperature=50)).anomaly_score is None
    leak = save_reading(db, bare(22, motor_current=5.5, temperature=75, efficiency=0.04))
    assert leak.anomaly_signal == "efficiency" and leak.anomaly_score > 5
    assert save_reading(db, bare(23, efficiency=0.3)).anomaly_score == pytest.approx(5)


def test_vibration_is_sent_whole_or_not_at_all():
    for values in ({}, {"rms": 1, "temperature": 50}):
        with pytest.raises(ValidationError):
            reading(0, **(dict.fromkeys(VIBRATION) | values))


def test_signal_without_a_full_baseline_is_ignored(db):
    for seq in range(20):
        save_reading(db, reading(seq, temperature=None if seq == 3 else 50))
    saved = save_reading(db, reading(20, temperature=90))
    assert (saved.anomaly_score, saved.anomaly_signal) != (None, None)
    assert saved.anomaly_signal != "temperature" and saved.anomaly_score < 5


def test_late_message_does_not_open_alarm(db):
    for seq, rms in ((0, 1.5), (2, 1.5), (3, 0.5), (1, 1.5)):
        save_reading(db, reading(seq, rms))
    assert count(db, Alarm) == 0


def test_concurrent_messages_open_one_alarm(db):
    def save(seq):
        with SessionLocal() as session:
            save_reading(session, reading(seq, 1.5))

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(save, range(30)))
    assert count(db, Reading) == 30
    assert count(db, Alarm) <= 1
    save_reading(db, reading(30, 1.5))
    assert count(db, Alarm) == 1


def test_bad_messages_are_skipped(db):
    ingestor = Ingestor("unused")
    valid = json.loads(reading(0).model_dump_json())
    for change in (
        {"rms": float("nan")}, {"rms": -1}, {"seq": "x"}, {"temperature": 5000}, {"motor_current": -1},
        {"measured_at": "2026-01-01T00:00:00"},
    ):
        assert ingestor.process([json.dumps(valid | change).encode()])
    unknown = json.dumps(valid | {"sensor_key": "yok"}).encode()
    good = json.dumps(valid).encode()
    assert ingestor.process([b"\xff{", unknown, good, good])
    assert count(db, Reading) == 1


def test_batch_is_retried_when_database_is_down(db, monkeypatch):
    ingestor = Ingestor("unused")
    monkeypatch.setattr(ingestor.stopping, "wait", lambda _: None)
    calls = []

    def flaky_session():
        calls.append(1)
        if len(calls) == 1:
            raise OperationalError("SELECT 1", {}, Exception("kapalı"))
        return SessionLocal()

    monkeypatch.setattr("app.ingest.SessionLocal", flaky_session)
    assert ingestor.process([reading(seq).model_dump_json().encode() for seq in range(3)])
    assert len(calls) == 2 and count(db, Reading) == 3


def test_messages_from_an_old_connection_are_not_acknowledged(monkeypatch):
    ingestor = Ingestor("unused")
    ingestor.connection = 2
    acknowledged = []
    monkeypatch.setattr(ingestor.client, "ack", lambda mid, qos: acknowledged.append(mid))
    old, new = mqtt.MQTTMessage(mid=1), mqtt.MQTTMessage(mid=2)
    ingestor.acknowledge([(1, old), (2, new)])
    assert acknowledged == [2]


def test_messages_sent_while_ingestor_is_down_are_saved(db):
    """Servis kapalıyken gönderilen QoS 1 mesajları açılınca işlenir."""
    client_id = f"test-{uuid4().hex}"
    publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    publisher.connect(settings.mqtt_host, settings.mqtt_port)
    publisher.loop_start()

    def send(seqs):
        for seq in seqs:
            publisher.publish(
                "makinenabiz/sensors/motor/readings", reading(seq).model_dump_json(), qos=1
            ).wait_for_publish(5)

    def run_until(expected):
        ingestor = Ingestor(client_id)
        subscribed = threading.Event()
        ingestor.client.on_subscribe = lambda *args: subscribed.set()
        thread = threading.Thread(target=ingestor.run)
        thread.start()
        try:
            assert subscribed.wait(5)
            if expected == 5:
                send(range(5))
            deadline = time.monotonic() + 10
            while count(db, Reading) < expected and time.monotonic() < deadline:
                time.sleep(0.05)
        finally:
            ingestor.stop()
            thread.join(5)
        assert not thread.is_alive()

    try:
        run_until(5)
        send(range(5, 25))
        assert count(db, Reading) == 5
        run_until(25)
        db.rollback()
        assert db.scalars(select(Reading.seq).order_by(Reading.seq)).all() == list(range(25))
    finally:
        publisher.disconnect()
        publisher.loop_stop()


def test_signal_features():
    result = features(np.sin(np.linspace(0, 20 * np.pi, 20_000, endpoint=False)))
    assert result["rms"] == pytest.approx(0.7071, abs=1e-3)
    assert result["kurtosis"] == pytest.approx(1.5, abs=1e-3)
    with pytest.raises(ValueError):
        features(np.array([1, np.nan]))


def test_synthetic_source_degrades():
    values = [features(signal)["rms"] for _, signal in synthetic(20)]
    assert max(values[:10]) < 0.15 < 0.25 < values[-1]
