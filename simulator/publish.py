"""Örnek: python -m simulator.publish --sensor motor-1-rulman --count 120 --interval 0.5"""
import argparse
import json
import time
from itertools import islice, repeat
from pathlib import Path
from uuid import uuid4

import paho.mqtt.client as mqtt

from .features import features
from .sources import ims, operating_values, synthetic

FAULTS = ("rulman", "asiri-isinma", "zorlanma", "bosa-donme", "yok")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Titreşim verisini canlı sensör gibi MQTT'ye gönderir.")
    parser.add_argument("--sensor", required=True, help="API'de kayıtlı sensör anahtarı")
    parser.add_argument("--ims-dir", type=Path, help="IMS deney klasörü; verilmezse yapay sinyal kullanılır")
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


def main():
    args = arguments()
    run_id = args.run_id or f"run-{uuid4().hex[:12]}"
    if args.ims_dir:
        source, extras = ims(args.ims_dir, args.channel), repeat({})
    else:
        source = synthetic(args.count, healthy=args.fault != "rulman")
        extras = operating_values(args.count, args.fault)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(args.host, args.port)
    client.loop_start()
    seq = -1
    try:
        rows = islice(zip(source, extras, strict=False), args.stop_after)
        for seq, ((measured_at, signal), extra) in enumerate(rows):
            message = {
                "sensor_key": args.sensor, "run_id": run_id, "seq": seq,
                "measured_at": measured_at.isoformat(), **features(signal), **extra,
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
