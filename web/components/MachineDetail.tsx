"use client";

import { useEffect, useState } from "react";
import { api, dateTime, number, type LiveEvent, type Machine, type Reading } from "@/lib/api";
import { condition, isDrifting, isSilent, leadSensor, type Live, type Work } from "@/lib/state";
import { CareAction, History } from "./Care";
import { LimitsDialog, RelearnDialog } from "./Forms";
import { explain } from "./Overview";
import PulseRing from "./PulseRing";
import Status from "./Status";
import TrendChart from "./TrendChart";

const LIMIT = 300;
type Props = { machine: Machine; token: string; events: EventTarget; live: Live; work: Work };

export default function MachineDetail({ machine, token, events, live, work }: Props) {
  const [sensorId, setSensorId] = useState(() => leadSensor(machine).id);
  const [readings, setReadings] = useState<Reading[] | null>(null);
  const [editing, setEditing] = useState<"limits" | "normal" | null>(null);
  const sensor = machine.sensors.find((item) => item.id === sensorId) ?? machine.sensors[0];
  const alarm = work.alarms.find((item) => item.sensor_id === sensor.id);
  const history = work.orders.filter((order) => order.machine_id === machine.id && order.status === "completed");

  useEffect(() => {
    const id = sensor.id;
    let current = true;
    const load = () => api<Reading[]>(`/sensors/${id}/readings?limit=${LIMIT}`, token)
      .then((rows) => { if (current) setReadings((latest) => merge(rows, latest ?? [])); })
      .catch(() => { if (current) setReadings((latest) => latest ?? []); });
    const receive = (message: Event) => {
      const event = (message as CustomEvent<LiveEvent>).detail;
      if (event.type === "ready") load();
      else if (event.type === "reading" && event.reading.sensor_id === id) {
        setReadings((rows) => merge(rows ?? [], [event.reading]));
      }
    };
    setReadings(null);
    load();
    events.addEventListener("live", receive);
    return () => {
      current = false;
      events.removeEventListener("live", receive);
    };
  }, [sensor.id, token, events]);

  return (
    <>
      <a className="back" href="#/">Bütün makineler</a>
      <section className="faceplate">
        <PulseRing values={sensor.trend} warning={sensor.warning_limit} critical={sensor.critical_limit} silent={isSilent(sensor, live)} />
        <div>
          <Status value={condition(machine, live)} />
          <h1>{machine.name}</h1>
          <p>{machine.location}</p>
          <p className="explain">{explain({ ...machine, sensors: [sensor] }, live)}</p>
          {machine.sensors.length > 1 && (
            <label className="sensor-pick">Ölçüm noktası
              <select value={sensor.id} onChange={(event) => setSensorId(Number(event.target.value))}>
                {machine.sensors.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </label>
          )}
          <dl>
            <div><dt>Uyarı sınırı</dt><dd>{number(sensor.warning_limit)}</dd></div>
            <div><dt>Kritik sınır</dt><dd>{number(sensor.critical_limit)}</dd></div>
            {work.user.role === "admin" && <button onClick={() => setEditing("limits")}>Sınırları değiştir</button>}
            {work.user.role === "admin" && !alarm && isDrifting(sensor) && <button onClick={() => setEditing("normal")}>Yeni normali öğren</button>}
          </dl>
          <p className="ring-help">Halka son 72 ölçümü gösterir, en yenisi üsttedir. Düzgün daire sağlıklı, dışa taşan iz artan titreşim demektir.</p>
        </div>
      </section>

      {alarm && <section className="detail-care"><div><h2>Yapılacak iş</h2><p>{alarm.reason}</p></div><CareAction alarm={alarm} work={work} /></section>}

      {readings === null ? <p className="lead">Ölçümler yükleniyor.</p> : (
        <div className="charts">
          <TrendChart title="Titreşim seviyesi" note="Makinenin genel sarsıntısı (RMS)." readings={readings} field="rms" digits={3} limits={[
            { label: "Uyarı", value: sensor.warning_limit, kind: "warning" },
            { label: "Kritik", value: sensor.critical_limit, kind: "critical" },
          ]} />
          <TrendChart title="Darbe belirtisi" note="Sağlıklı rulmanda genelde 3 civarındadır (kurtosis)." readings={readings} field="kurtosis" digits={1} />
        </div>
      )}
      {readings && readings.length > 0 && (
        <details>
          <summary>Son 20 ölçümü tabloda gör</summary>
          <div className="table-scroll"><table>
            <thead><tr><th>Zaman</th><th>Titreşim (RMS)</th><th>Darbe (kurtosis)</th><th>Tepe</th></tr></thead>
            <tbody>
              {readings.slice(-20).reverse().map((row) => (
                <tr key={row.id}><td>{dateTime(row.measured_at)}</td><td>{number(row.rms, 3)}</td><td>{number(row.kurtosis)}</td><td>{number(row.peak, 3)}</td></tr>
              ))}
            </tbody>
          </table></div>
        </details>
      )}
      {history.length > 0 && <section className="history"><h2>Bakım geçmişi</h2><History orders={history} machineName={false} /></section>}
      {editing === "limits" && <LimitsDialog sensor={sensor} act={work.act} onClose={() => setEditing(null)} />}
      {editing === "normal" && <RelearnDialog sensor={sensor} act={work.act} onClose={() => setEditing(null)} />}
    </>
  );
}

/** Yalnızca en son çalıştırmayı gösterir; farklı deneylerin zamanları aynı çizgide karışmaz. */
function merge(first: Reading[], second: Reading[]) {
  const rows = [...new Map([...first, ...second].map((row) => [row.id, row])).values()];
  if (rows.length === 0) return rows;
  const latest = rows.reduce((a, b) => (b.id > a.id ? b : a)).run_id;
  return rows.filter((row) => row.run_id === latest).sort((a, b) => a.seq - b.seq).slice(-LIMIT);
}
