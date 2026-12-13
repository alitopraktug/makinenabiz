"use client";

import { useEffect, useState } from "react";
import { ADVICE } from "@/lib/advice";
import { api, dateTime, money, number, type LiveEvent, type Machine, type Reading, type Signal } from "@/lib/api";
import { limitText, MEASURES } from "@/lib/measures";
import { condition, isDrifting, isSilent, leadSensor, type Live, type Work } from "@/lib/state";
import { AssignForm, CareAction, History } from "./Care";
import { CostDialog, LimitsDialog, RelearnDialog } from "./Forms";
import { explain } from "./Overview";
import PulseRing from "./PulseRing";
import Status from "./Status";
import TrendChart from "./TrendChart";

const LIMIT = 300;
const CHARTS: { field: Signal; title: string; note: string; digits: number; unit?: string }[] = [
  { field: "rms", title: "Titreşim seviyesi", note: "Makinenin genel sarsıntısı (RMS).", digits: 3 },
  { field: "kurtosis", title: "Darbe belirtisi", note: "Sağlıklı rulmanda genelde 3 civarındadır (kurtosis).", digits: 1 },
  { field: "temperature", title: "Sıcaklık", note: "Makinenin ölçülen sıcaklığı.", digits: 1, unit: " °C" },
  { field: "motor_current", title: "Motor akımı", note: "Makinenin ne kadar zorlandığını gösterir.", digits: 1, unit: " A" },
  { field: "efficiency", title: "Çalışma verimi", note: "Yük altında yaptığı iş. Düşerse makine boşa çalışıyor olabilir.", digits: 2 },
  { field: "pressure", title: "Basınç", note: "Düşmesi kaçak belirtisi olabilir.", digits: 1, unit: " bar" },
];
type Props = { machine: Machine; token: string; events: EventTarget; live: Live; work: Work };

export default function MachineDetail({ machine, token, events, live, work }: Props) {
  const [sensorId, setSensorId] = useState(() => leadSensor(machine).id);
  const [readings, setReadings] = useState<Reading[] | null>(null);
  const [editing, setEditing] = useState<"limits" | "normal" | "cost" | null>(null);
  const sensor = machine.sensors.find((item) => item.id === sensorId) ?? machine.sensors[0];
  const alarm = work.alarms.find((item) => item.sensor_id === sensor.id);
  const advice = isDrifting(sensor) && !isSilent(sensor, live) ? ADVICE[sensor.signal ?? "rms"] : null;
  const limits = [
    { label: "Uyarı", value: sensor.warning_limit, kind: "warning" as const },
    { label: "Kritik", value: sensor.critical_limit, kind: "critical" as const },
  ];
  // Her makinede her ölçüm yoktur; yalnızca gelenler gösterilir, sınırı olan ölçüm en başta durur.
  const charts = CHARTS.filter(({ field }) => field === sensor.measure || readings?.some((row) => row[field] !== null))
    .sort((a, b) => Number(b.field === sensor.measure) - Number(a.field === sensor.measure));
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
        <PulseRing values={sensor.trend} warning={sensor.warning_limit} critical={sensor.critical_limit} measure={sensor.measure} silent={isSilent(sensor, live)} />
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
            <div><dt>Uyarı sınırı</dt><dd>{limitText(sensor.warning_limit, sensor.measure)}</dd></div>
            <div><dt>Kritik sınır</dt><dd>{limitText(sensor.critical_limit, sensor.measure)}</dd></div>
            {machine.downtime_cost !== null && <div><dt>Bir saatlik duruş</dt><dd>{money(machine.downtime_cost)}</dd></div>}
          </dl>
          {work.user.role === "admin" && <div className="plate-buttons">
            <button onClick={() => setEditing("limits")}>Sınırları değiştir</button>
            <button onClick={() => setEditing("cost")}>Duruş maliyeti</button>
            {!alarm && isDrifting(sensor) && <button onClick={() => setEditing("normal")}>Yeni normali öğren</button>}
          </div>}
          <p className="ring-help">Halka son 72 ölçümü gösterir, en yenisi üsttedir. Düzgün daire sağlıklı, dışa taşan iz {MEASURES[sensor.measure].name.toLocaleLowerCase("tr-TR")} artıyor demektir.</p>
        </div>
      </section>

      {alarm && <section className="detail-care"><div><h2>Yapılacak iş</h2><p>{alarm.reason}</p></div><CareAction alarm={alarm} work={work} /></section>}

      {advice && (
        <section className="advice">
          <div>
            <h2>{advice.title}</h2>
            <p>{advice.causes}</p>
            <ul>{advice.checks.map((check) => <li key={check}>{check}</li>)}</ul>
            <small>Bunlar olası nedenlerdir, kesin teşhis değildir. Kontrolden önce makineyi güvenli biçimde durdur.</small>
          </div>
          {!alarm && work.user.role === "admin" && (
            <div className="care"><h3>Alarmı bekleme, kontrol ettir</h3><AssignForm path={`/sensors/${sensor.id}/inspection`} label="Kontrol işi ver" work={work} /></div>
          )}
        </section>
      )}

      {readings === null ? <p className="lead">Ölçümler yükleniyor.</p> : (
        <div className="charts">
          {charts.map((chart) => <TrendChart key={chart.field} {...chart} readings={readings} limits={chart.field === sensor.measure ? limits : []} />)}
        </div>
      )}
      {readings && readings.length > 0 && (
        <details>
          <summary>Son 20 ölçümü tabloda gör</summary>
          <div className="table-scroll"><table>
            <thead><tr><th>Zaman</th>{charts.map((chart) => <th key={chart.field}>{chart.title}</th>)}</tr></thead>
            <tbody>
              {readings.slice(-20).reverse().map((row) => (
                <tr key={row.id}><td>{dateTime(row.measured_at)}</td>{charts.map(({ field, digits, unit = "" }) => (
                  <td key={field}>{row[field] === null ? "–" : number(row[field], digits) + unit}</td>
                ))}</tr>
              ))}
            </tbody>
          </table></div>
        </details>
      )}
      {history.length > 0 && <section className="history"><h2>Bakım geçmişi</h2><History orders={history} machineName={false} /></section>}
      {editing === "limits" && <LimitsDialog sensor={sensor} act={work.act} onClose={() => setEditing(null)} />}
      {editing === "cost" && <CostDialog machine={machine} act={work.act} onClose={() => setEditing(null)} />}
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
