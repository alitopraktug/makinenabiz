"use client";

import { useEffect, useState } from "react";
import { api, dateTime, type LiveEvent, type Machine, type Reading } from "@/lib/api";
import Badge from "./Badge";
import TrendChart from "./TrendChart";

const LIMIT = 300;

export default function MachinePanel({ machines, token, live }: { machines: Machine[]; token: string; live: EventTarget }) {
  const [machineId, setMachineId] = useState(machines[0]?.id);
  const [sensorId, setSensorId] = useState<number | null>(null);
  const [readings, setReadings] = useState<Reading[]>([]);
  const machine = machines.find((item) => item.id === machineId) ?? machines[0];
  const sensor = machine?.sensors.find((item) => item.id === sensorId) ?? machine?.sensors[0];

  useEffect(() => {
    if (!sensor) return;
    const id = sensor.id;
    let current = true;
    const load = () => api<Reading[]>(`/sensors/${id}/readings?limit=${LIMIT}`, token)
      .then((rows) => { if (current) setReadings((latest) => merge(rows, latest)); })
      .catch(() => {});
    const receive = (message: Event) => {
      const event = (message as CustomEvent<LiveEvent>).detail;
      if (event.type === "ready") load();
      else if (event.type === "reading" && event.reading.sensor_id === id) {
        setReadings((rows) => merge(rows, [event.reading]));
      }
    };
    setReadings([]);
    load();
    live.addEventListener("live", receive);
    return () => {
      current = false;
      live.removeEventListener("live", receive);
    };
  }, [sensor?.id, token, live]);

  if (!machine || !sensor) return <p className="empty">Henüz makine eklenmemiş.</p>;

  return (
    <div className="machines">
      <ul className="machine-list">
        {machines.map((item) => (
          <li key={item.id}>
            <button aria-pressed={item.id === machine.id} onClick={() => { setMachineId(item.id); setSensorId(null); }}>
              <span><b>{item.name}</b>{item.location}</span><Badge status={item.status} />
            </button>
          </li>
        ))}
      </ul>
      <section>
        <div className="heading">
          <h1>{machine.name}</h1>
          {machine.sensors.length > 1 ? (
            <select aria-label="Sensör" value={sensor.id} onChange={(change) => setSensorId(Number(change.target.value))}>
              {machine.sensors.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          ) : <span>{sensor.name}</span>}
        </div>
        <TrendChart title="Titreşim seviyesi (RMS)" readings={readings} field="rms" digits={3} limits={[
          { label: "Uyarı", value: sensor.warning_limit, kind: "warning" },
          { label: "Kritik", value: sensor.critical_limit, kind: "critical" },
        ]} />
        <TrendChart title="Darbe belirtisi (kurtosis)" readings={readings} field="kurtosis" digits={2} />
        {readings.length > 0 && (
          <details>
            <summary>Son ölçümleri tablo olarak göster</summary>
            <table>
              <thead><tr><th>Zaman</th><th>RMS</th><th>Kurtosis</th><th>Tepe</th></tr></thead>
              <tbody>
                {readings.slice(-20).reverse().map((row) => (
                  <tr key={row.id}><td>{dateTime(row.measured_at)}</td><td>{row.rms.toFixed(3)}</td><td>{row.kurtosis.toFixed(2)}</td><td>{row.peak.toFixed(3)}</td></tr>
                ))}
              </tbody>
            </table>
          </details>
        )}
      </section>
    </div>
  );
}

/** Yalnızca en son çalıştırmayı gösterir; farklı deneylerin zamanları aynı çizgide karışmaz. */
function merge(first: Reading[], second: Reading[]) {
  const rows = [...new Map([...first, ...second].map((row) => [row.id, row])).values()];
  if (rows.length === 0) return rows;
  const latest = rows.reduce((a, b) => (b.id > a.id ? b : a)).run_id;
  return rows.filter((row) => row.run_id === latest).sort((a, b) => a.seq - b.seq).slice(-LIMIT);
}
