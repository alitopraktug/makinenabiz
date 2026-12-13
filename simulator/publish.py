"""Örnek: python -m simulator.publish --sensor motor-1-rulman --count 120 --interval 0.5"""
import argparse
import json
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from itertools import islice
from pathlib import Path
from uuid import uuid4

import paho.mqtt.client as mqtt

from .features import features
from .sources import compressor_table, ims, operating_values, synthetic

FAULTS = ("rulman", "asiri-isinma", "zorlanma", "bosa-donme", "yok")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Titreşim verisini canlı sensör gibi MQTT'ye gönderir.")
    parser.add_argument("--sensor", required=True, help="API'de kayıtlı sensör anahtarı")
    parser.add_argument("--ims-dir", type=Path, help="IMS deney klasörü; verilmezse yapay sinyal kullanılır")
    parser.add_argument("--compressor", type=Path, help="ml.compressor'ün saatlik tablosu")
    parser.add_argument("--start", type=datetime.fromisoformat, help="Tablonun bu tarihinden başla: 2020-06-01")
    parser.add_argument("--channel", type=int, default=1)
    parser.add_argument("--count", type=int, default=120, help="Yapay ölçüm sayısı")
    parser.add_argument("--fault", default="rulman", choices=FAULTS, help="Yapay veride gelişecek arıza")
    parser.add_argument("--healthy", action="store_const", const="yok", dest="fault", help="--fault yok ile aynı")
    parser.add_argument("--stop-after", type=int, help="Arıza ilerlemeden durmak için gönderilecek ilk ölçüm sayısı")
    parser.add_argument("--interval", type=float, default=1.0, help="Ölçümler arasındaki saniye")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    return parser.parse_args()


def measurements(args: argparse.Namespace) -> Iterator[tuple[datetime, dict[str, float]]]:
    if args.compressor:
        start = args.start.replace(tzinfo=UTC) if args.start else None
        yield from (row for row in compressor_table(args.compressor) if start is None or row[0] >= start)
    elif args.ims_dir:
        yield from ((at, features(signal)) for at, signal in ims(args.ims_dir, args.channel))
    else:
        extras = operating_values(args.count, args.fault)
        for (at, signal), extra in zip(synthetic(args.count, healthy=args.fault != "rulman"), extras, strict=True):
            yield at, features(signal) | extra


def main():
    args = arguments()
    run_id = args.run_id or f"run-{uuid4().hex[:12]}"
    rows = islice(measurements(args), args.stop_after)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(args.host, args.port)
    client.loop_start()
    seq = -1
    try:
        for seq, (measured_at, values) in enumerate(rows):
            message = {
                "sensor_key": args.sensor, "run_id": run_id, "seq": seq,
                "measured_at": measured_at.isoformat(), **values,
            }
            result = client.publish(f"makinenabiz/sensors/{args.sensor}/readings", json.dumps(message), qos=1)
            result.wait_for_publish(timeout=30)
            if not result.is_published():
                raise SystemExit(f"{seq} numaralı ölçüm broker tarafından onaylanmadı.")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    finally:
        client.disconnect()
        client.loop_stop()
    print(f"{seq + 1} ölçüm gönderildi. Çalıştırma: {run_id}")


if __name__ == "__main__":
    main()
