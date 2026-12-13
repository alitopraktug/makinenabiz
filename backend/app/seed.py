"""Yerel demo verisi. Şifre DEMO_PASSWORD ortam değişkeninden okunur."""
import os

from sqlalchemy import select

from .db import SessionLocal
from .models import Machine, Sensor, User
from .security import hasher

USERS = [
    ("admin@makinenabiz.test", "Demo Yönetici", "admin"),
    ("teknisyen@makinenabiz.test", "Demo Teknisyen", "technician"),
]


def main():
    password = os.environ["DEMO_PASSWORD"]
    if len(password) < 10:
        raise SystemExit("DEMO_PASSWORD en az 10 karakter olmalı.")
    with SessionLocal() as db:
        for email, name, role in USERS:
            if db.scalar(select(User).where(User.email == email)) is None:
                db.add(User(email=email, name=name, role=role, password_hash=hasher.hash(password)))
        if db.scalar(select(Machine).limit(1)) is None:
            for number, location in ((1, "Üretim hattı A"), (2, "Üretim hattı B")):
                machine = Machine(name=f"Motor {number}", location=location)
                machine.sensors = [Sensor(
                    key=f"motor-{number}-rulman", name="Rulman titreşimi", warning_limit=0.15, critical_limit=0.25
                )]
                db.add(machine)
        db.commit()
    print("Demo verisi hazır.")


if __name__ == "__main__":
    main()
