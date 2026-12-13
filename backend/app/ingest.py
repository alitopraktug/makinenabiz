import logging
import queue
import threading

import paho.mqtt.client as mqtt
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from .config import settings
from .db import SessionLocal
from .readings import add_reading, lock_sensors
from .schemas import ReadingIn

TOPIC = "makinenabiz/sensors/+/readings"
BATCH = 100
log = logging.getLogger("ingest")


class Ingestor:
    """Bekleyen mesajları tek işlemde kaydeder ve ancak kayıt tamamlanınca broker'a onay verir."""

    def __init__(self, client_id: str = "makinenabiz-ingest"):
        self.stopping = threading.Event()
        self.messages: queue.Queue[tuple[int, mqtt.MQTTMessage]] = queue.Queue()
        self.connection = 0
        # Kalıcı oturum: servis kapalıyken gelen QoS 1 mesajları broker'da bekler.
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=False, manual_ack=True
        )
        self.client.on_connect = self.on_connect
        self.client.on_message = lambda client, userdata, message: self.messages.put((self.connection, message))

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT bağlantısı reddedildi: %s", reason_code)
            return
        self.connection += 1
        client.subscribe(TOPIC, qos=1)
        log.info("MQTT bağlandı")

    def work(self):
        while not self.stopping.is_set():
            try:
                batch = [self.messages.get(timeout=0.5)]
            except queue.Empty:
                continue
            while len(batch) < BATCH:
                try:
                    batch.append(self.messages.get_nowait())
                except queue.Empty:
                    break
            if self.process([message.payload for _, message in batch]):
                self.acknowledge(batch)

    def acknowledge(self, batch):
        for connection, message in batch:
            # Mesaj numaraları yeni bağlantıda yeniden kullanılabilir. Eski bağlantının mesajı onaylanmaz;
            # broker onu tekrar gönderir ve benzersiz kayıt kuralı ikinci kopyayı eler.
            if connection == self.connection:
                self.client.ack(message.mid, message.qos)

    def process(self, payloads: list[bytes]) -> bool:
        """Mesajlar onaylanabilir olduğunda True döner."""
        readings = [reading for payload in payloads if (reading := parse(payload))]
        while not self.stopping.is_set():
            try:
                with SessionLocal() as db:
                    sensors = lock_sensors(db, {reading.sensor_key for reading in readings})
                    for reading in readings:
                        if sensor := sensors.get(reading.sensor_key):
                            add_reading(db, sensor, reading)
                        else:
                            log.warning("Bilinmeyen sensör atlandı: %s", reading.sensor_key)
                    db.commit()
                return True
            except OperationalError:
                log.warning("Veritabanına ulaşılamıyor, yeniden denenecek")
                self.stopping.wait(2)
        return False

    def run(self):
        worker = threading.Thread(target=self.work)
        worker.start()
        try:
            self.client.connect_async(settings.mqtt_host, settings.mqtt_port)
            self.client.loop_forever(retry_first_connection=True)
        finally:
            self.stopping.set()
            worker.join()

    def stop(self):
        self.stopping.set()
        self.client.disconnect()


def parse(payload: bytes) -> ReadingIn | None:
    try:
        return ReadingIn.model_validate_json(payload)
    except ValidationError as error:
        log.warning("Bozuk mesaj atlandı (%d hata)", error.error_count())
        return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ingestor = Ingestor()
    try:
        ingestor.run()
    except KeyboardInterrupt:
        ingestor.stop()
