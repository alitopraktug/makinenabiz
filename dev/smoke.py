"""Çalışan sistemde ana akışı dener: sensör → alarm → iş emri → bakım → kapanan alarm.

Ana klasörde, DEMO_PASSWORD tanımlıyken: python -m dev.smoke
Veritabanına ölçüm ve bakım kaydı ekler; gerçek veri bulunan kurulumda çalıştırma.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

API = os.environ.get("API_URL", "http://localhost:8000")


def call(path: str, token: str | None = None, body: dict | None = None):
    headers = {"Content-Type": "application/json"} | ({"Authorization": f"Bearer {token}"} if token else {})
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(API + path, data, headers), timeout=10) as response:
        return json.load(response)


def login(name: str) -> tuple[str, int]:
    session = call("/auth/login", body={
        "email": f"{name}@makinenabiz.test", "password": os.environ["DEMO_PASSWORD"],
    })
    return session["token"], session["user"]["id"]


def wait_for(what: str, check, seconds: int = 30):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if result := check():
            print(f"tamam: {what}")
            return result
        time.sleep(0.5)
    raise SystemExit(f"BAŞARISIZ: {what}")


def main():
    admin, _ = login("admin")
    technician, technician_id = login("teknisyen")
    sensor = next(
        sensor for machine in call("/machines", admin) for sensor in machine["sensors"]
        if sensor["key"] == "motor-1-rulman"
    )

    def open_alarm():
        return next((item for item in call("/alarms", admin) if item["sensor_id"] == sensor["id"]), None)

    if open_alarm():
        raise SystemExit("Motor 1'de zaten açık alarm var; önce onu kapat.")
    subprocess.run([
        sys.executable, "-m", "simulator.publish", "--sensor", sensor["key"], "--count", "60", "--interval", "0.02",
    ], check=True)
    alarm = wait_for("bozulan motor kritik alarm açtı", lambda: (
        (item := open_alarm()) and item["severity"] == "critical" and item
    ))
    wait_for("60 ölçümün hepsi kaydedildi", lambda: (
        len(call(f"/sensors/{sensor['id']}/readings?limit=1000", admin)) >= 60
    ))
    order = call(f"/alarms/{alarm['id']}/work-orders", admin, {"assigned_to": technician_id})
    call(f"/work-orders/{order['id']}/complete", technician, {"note": "Rulman değiştirildi"})
    wait_for("teknisyen işi bitirince alarm kapandı", lambda: open_alarm() is None)


if __name__ == "__main__":
    main()
