"""Veri alma hızını ve gecikmesini ölçer. Yalnızca adı _test ile biten veritabanında çalışır.

Diğer veri alma servisleri kapalıyken, backend klasöründe:
    python -m loadtest.run --sensors 50 --rate 100 --seconds 30
"""
import argparse
import json
import os
import threading
import time
from datetime import UTC, datetime
from uuid import uuid4

URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://makinenabiz:local-only@127.0.0.1:55432/makinenabiz_test"
)
if not URL.endswith("_test"):
    raise SystemExit("Yük testi yalnızca adı _test ile biten veritabanında çalışır.")
os.environ["DATABASE_URL"] = URL
os.environ.setdefault("JWT_SECRET", "load-test-only-" + "x" * 32)

import paho.mqtt.client as mqtt  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.config import settings  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.ingest import Ingestor  # noqa: E402
from app.models import Machine, Sensor  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sensors", type=int, default=50)
    parser.add_argument("--rate", type=int, default=100, help="Saniyede gönderilen mesaj")
    parser.add_argument("--seconds", type=int, default=30)
    args = parser.parse_args()
    run_id = uuid4().hex[:12]
    keys = [f"load-{run_id}-{index}" for index in range(args.sensors)]
    with SessionLocal() as db:
        machine = Machine(name=f"Yük testi {run_id}", location="Test")
        machine.sensors = [Sensor(key=key, name=key, warning_limit=1, critical_limit=2) for key in keys]
        db.add(machine)
        db.commit()

    ingestor = Ingestor(f"load-{run_id}")
    ready = threading.Event()
    ingestor.client.on_subscribe = lambda *_: ready.set()
    worker = threading.Thread(target=ingestor.run)
    worker.start()
    publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    publisher.max_inflight_messages_set(1000)
    publisher.connect(settings.mqtt_host, settings.mqtt_port)
    publisher.loop_start()
    total = args.rate * args.seconds
    count = text("SELECT count(*) FROM readings WHERE run_id = :run")
    try:
        if not ready.wait(10):
            raise SystemExit("Veri alma servisi broker'a bağlanamadı.")
        start = time.perf_counter()
        for index in range(total):
            delay = start + index / args.rate - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            key = keys[index % len(keys)]
            publisher.publish(f"makinenabiz/sensors/{key}/readings", json.dumps({
                "sensor_key": key, "run_id": run_id, "seq": index // len(keys),
                "measured_at": datetime.now(UTC).isoformat(),
                "rms": 0.5, "kurtosis": 3, "skewness": 0, "peak": 1.5, "crest_factor": 3,
            }), qos=1)
        sent_in = time.perf_counter() - start
        deadline = time.monotonic() + 120
        with SessionLocal() as db:
            while (saved := db.scalar(count, {"run": run_id})) < total and time.monotonic() < deadline:
                db.rollback()
                time.sleep(0.2)
            elapsed, p50, p95, p99 = db.execute(text("""
                SELECT EXTRACT(EPOCH FROM max(received_at) - min(received_at)),
                       percentile_cont(0.50) WITHIN GROUP (ORDER BY age),
                       percentile_cont(0.95) WITHIN GROUP (ORDER BY age),
                       percentile_cont(0.99) WITHIN GROUP (ORDER BY age)
                FROM (SELECT received_at, EXTRACT(EPOCH FROM received_at - measured_at) * 1000 AS age
                      FROM readings WHERE run_id = :run) ages
            """), {"run": run_id}).one()
        print(f"Gönderilen {total} ({total / sent_in:.0f}/sn), kaydedilen {saved}, kayıp {total - saved}")
        print(f"İşleme hızı {saved / float(elapsed):.0f}/sn")
        print(f"Gecikme p50 {p50:.0f} ms, p95 {p95:.0f} ms, p99 {p99:.0f} ms")
        if saved != total:
            raise SystemExit(1)
    finally:
        ingestor.stop()
        worker.join(5)
        publisher.disconnect()
        publisher.loop_stop()


if __name__ == "__main__":
    main()
