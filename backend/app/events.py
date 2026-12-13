import json

from sqlalchemy import text
from sqlalchemy.orm import Session

CHANNEL = "makinenabiz_live"


def publish(db: Session, kind: str, **data) -> None:
    """Olay, yalnızca içinde bulunduğu işlem kaydedilirse dinleyicilere ulaşır."""
    payload = json.dumps({"type": kind, **data}, default=str)
    db.execute(text("SELECT pg_notify(:channel, :payload)"), {"channel": CHANNEL, "payload": payload})
