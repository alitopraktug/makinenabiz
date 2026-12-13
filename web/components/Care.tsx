"use client";

import { useState } from "react";
import { dateTime, type Alarm, type WorkOrder } from "@/lib/api";
import type { Work } from "@/lib/state";
import Status from "./Status";

const QUICK_NOTES = ["Rulman değiştirildi", "Yağlama yapıldı", "Soğutma temizlendi", "Mil ayarı yapıldı", "Bağlantılar sıkıldı"];
const STEPS = ["Alarm açıldı", "Teknisyene verildi", "Bakım tamamlandı"];

/** Alarmın bakım yolculuğu ve o anda yapılacak tek sıradaki iş. */
export function CareAction({ alarm, work }: { alarm: Alarm; work: Work }) {
  const order = work.orders.find((item) => item.alarm_id === alarm.id);
  const step = alarm.work_order_id ? 1 : 0;
  return (
    <div className="care">
      <ol className="steps">
        {STEPS.map((label, index) => (
          <li key={label} className={index <= step ? "done" : ""} aria-current={index === step ? "step" : undefined}>{label}</li>
        ))}
      </ol>
      <NextStep alarm={alarm} order={order} work={work} />
    </div>
  );
}

function NextStep({ alarm, order, work }: { alarm: Alarm; order?: WorkOrder; work: Work }) {
  const { user, act } = work;
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");

  async function run(path: string, body?: unknown) {
    setBusy(true);
    await act(path, body ?? {});
    setBusy(false);
  }

  if (order && order.assigned_to === user.id) {
    const lower = (text: string) => text.toLocaleLowerCase("tr-TR");
    const add = (text: string) => setNote((current) => lower(current).includes(lower(text)) ? current : current ? `${current}, ${lower(text)}` : text);
    return (
      <form className="finish" onSubmit={(event) => { event.preventDefault(); run(`/work-orders/${order.id}/complete`, { note }); }}>
        <label htmlFor={`note-${order.id}`}>Ne yaptın?</label>
        <div className="quick">{QUICK_NOTES.map((text) => <button type="button" key={text} onClick={() => add(text)}>{text}</button>)}</div>
        <textarea id={`note-${order.id}`} value={note} onChange={(event) => setNote(event.target.value)} rows={2} minLength={3} maxLength={2000}
          placeholder="Yukarıdan seç veya kendin yaz" required />
        <button className="primary" disabled={busy || note.trim().length < 3}>Bakımı tamamla</button>
      </form>
    );
  }
  if (alarm.work_order_id) {
    return <p className="waiting">{order ? `${order.technician_name} bu işle ilgileniyor.` : "Bu iş başka bir teknisyene verildi."}</p>;
  }
  if (user.role === "admin") {
    return <AssignForm path={`/alarms/${alarm.id}/work-orders`} label="İşi ver" work={work} />;
  }
  return alarm.status === "open"
    ? <button className="primary" disabled={busy} onClick={() => run(`/alarms/${alarm.id}/acknowledge`)}>Alarmı gördüm</button>
    : <p className="waiting">Alarm görüldü. Yöneticinin işi vermesi bekleniyor.</p>;
}

export function AssignForm({ path, label, work }: { path: string; label: string; work: Work }) {
  const [busy, setBusy] = useState(false);
  if (work.technicians.length === 0) return <p className="waiting">İşi verebileceğin bir teknisyen hesabı yok.</p>;
  return (
    <form className="assign" onSubmit={async (event) => {
      event.preventDefault();
      const assigned_to = Number(new FormData(event.currentTarget).get("technician"));
      setBusy(true);
      await work.act(path, { assigned_to });
      setBusy(false);
    }}>
      <label>Kim ilgilensin?
        <select name="technician">{work.technicians.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}</select>
      </label>
      <button className="primary" disabled={busy}>{label}</button>
    </form>
  );
}

export default function CarePage({ work }: { work: Work }) {
  const { alarms, orders, user } = work;
  const mine = (alarm: Alarm) => orders.some((order) => order.alarm_id === alarm.id && order.assigned_to === user.id);
  const urgency = (alarm: Alarm) => (mine(alarm) ? 0 : 2) + (alarm.severity === "critical" ? 0 : 1);
  const sorted = [...alarms].sort((a, b) => urgency(a) - urgency(b));
  const finished = orders.filter((order) => order.status === "completed");
  const myCount = alarms.filter(mine).length;
  const title = alarms.length === 0 ? "Bekleyen bakım yok"
    : user.role === "technician" && myCount > 0 ? `${myCount} iş seni bekliyor` : `${alarms.length} bakım işi açık`;

  return (
    <>
      <h1>{title}</h1>
      {alarms.length === 0 && <p className="lead">Bir makinenin titreşimi sınırı aşarsa işi burada göreceksin.</p>}
      <ul className="jobs">
        {sorted.map((alarm) => (
          <li key={alarm.id} className={alarm.severity}>
            <div className="job-info">
              <Status value={alarm.severity} />
              <h2><a href={`#/makine/${alarm.machine_id}`}>{alarm.machine_name}</a></h2>
              <p>{alarm.reason}</p>
              <small>{alarm.sensor_name}, {dateTime(alarm.opened_at)}</small>
            </div>
            <CareAction alarm={alarm} work={work} />
          </li>
        ))}
      </ul>
      {finished.length > 0 && (
        <section className="history">
          <h2>Tamamlanan bakımlar</h2>
          <History orders={finished} />
        </section>
      )}
    </>
  );
}

export function History({ orders, machineName = true }: { orders: WorkOrder[]; machineName?: boolean }) {
  return (
    <ul>
      {orders.map((order) => (
        <li key={order.id}>
          <time>{dateTime(order.completed_at!)}</time>
          <p>{machineName && <b>{order.machine_name}: </b>}{order.note}<small>{order.technician_name}</small></p>
        </li>
      ))}
    </ul>
  );
}
