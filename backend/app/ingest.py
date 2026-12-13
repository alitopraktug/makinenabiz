import logging
import threading

import paho.mqtt.client as mqtt
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from .config import settings
from .db import SessionLocal
from .readings import save_reading
from .schemas import ReadingIn

TOPIC = "makinenabiz/sensors/+/readings"
log = logging.getLogger("ingest")


class Ingestor:
    def __init__(self, client_id: str = "makinenabiz-ingest"):
        self.stopping = threading.Event()
        # Kalıcı oturum: servis kapalıyken gelen QoS 1 mesajları broker'da bekler.
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=False, manual_ack=True
        )
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT bağlantısı reddedildi: %s", reason_code)
            return
        client.subscribe(TOPIC, qos=1)
        log.info("MQTT bağlandı")

    def on_message(self, client, userdata, message):
        if self.process(message.payload):
            client.ack(message.mid, message.qos)

    def process(self, payload: bytes) -> bool:
        """Mesaj onaylanabilir olduğunda True döner."""
        try:
            data = ReadingIn.model_validate_json(payload)
        except ValidationError as error:
            log.warning("Bozuk mesaj atlandı (%d hata)", error.error_count())
            return True
        while not self.stopping.is_set():
            try:
                with SessionLocal() as db:
                    save_reading(db, data)
                return True
            except LookupError:
                log.warning("Bilinmeyen sensör atlandı: %s", data.sensor_key)
                return True
            except OperationalError:
                log.warning("Veritabanına ulaşılamıyor, yeniden denenecek")
                self.stopping.wait(2)
        return False

    def run(self):
        self.client.connect_async(settings.mqtt_host, settings.mqtt_port)
        self.client.loop_forever(retry_first_connection=True)

    def stop(self):
        self.stopping.set()
        self.client.disconnect()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ingestor = Ingestor()
    try:
        ingestor.run()
    except KeyboardInterrupt:
        ingestor.stop()
