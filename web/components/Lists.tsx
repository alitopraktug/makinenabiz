"use client";

import { useState } from "react";
import { dateTime, type Alarm, type User, type WorkOrder } from "@/lib/api";
import Badge from "./Badge";

type Act = (path: string, body?: unknown) => Promise<void>;

function useBusy() {
  const [busy, setBusy] = useState(false);
  return [busy, async (work: () => Promise<void>) => {
    setBusy(true);
    await work();
    setBusy(false);
  }] as const;
}

export function AlarmList({ alarms, technicians, admin, act }: { alarms: Alarm[]; technicians: User[]; admin: boolean; act: Act }) {
  return (
    <section>
      <h1>Aktif alarmlar</h1>
      {alarms.length === 0 && <p className="empty">Aktif alarm yok.</p>}
      <ul className="rows">
        {alarms.map((alarm) => <AlarmRow key={alarm.id} alarm={alarm} technicians={technicians} admin={admin} act={act} />)}
      </ul>
    </section>
  );
}

function AlarmRow({ alarm, technicians, admin, act }: { alarm: Alarm; technicians: User[]; admin: boolean; act: Act }) {
  const [busy, run] = useBusy();

  function assign(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const technician = Number(new FormData(event.currentTarget).get("technician"));
    run(() => act(`/alarms/${alarm.id}/work-orders`, { assigned_to: technician }));
  }

  return (
    <li>
      <div>
        <h2>{alarm.machine_name}<Badge status={alarm.severity} /></h2>
        <p>{alarm.reason}</p>
        <small>{alarm.sensor_name}, {dateTime(alarm.opened_at)}</small>
      </div>
      <div className="actions">
        {alarm.status === "open" && <button disabled={busy} onClick={() => run(() => act(`/alarms/${alarm.id}/acknowledge`))}>Gördüm</button>}
        {alarm.work_order_id ? <span>İş emri açıldı</span> : admin && technicians.length > 0 && (
          <form onSubmit={assign}>
            <select name="technician" aria-label="Teknisyen">
              {technicians.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
            </select>
            <button className="primary" disabled={busy}>İş emri aç</button>
          </form>
        )}
      </div>
    </li>
  );
}

export function WorkOrderList({ orders, userId, act }: { orders: WorkOrder[]; userId: number; act: Act }) {
  return (
    <section>
      <h1>İş emirleri</h1>
      {orders.length === 0 && <p className="empty">Henüz iş emri yok.</p>}
      <ul className="rows">
        {orders.map((order) => <OrderRow key={order.id} order={order} mine={order.assigned_to === userId} act={act} />)}
      </ul>
    </section>
  );
}

function OrderRow({ order, mine, act }: { order: WorkOrder; mine: boolean; act: Act }) {
  const [busy, run] = useBusy();

  function complete(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const note = new FormData(event.currentTarget).get("note");
    run(() => act(`/work-orders/${order.id}/complete`, { note }));
  }

  return (
    <li>
      <div>
        <h2>{order.machine_name}{order.status === "open" && <Badge status={order.severity} />}</h2>
        <p>{order.reason}</p>
        <small>{order.technician_name}, {dateTime(order.created_at)}</small>
        {order.note && <p className="note">{order.note}</p>}
      </div>
      <div className="actions">
        {order.status === "completed" ? <span>Tamamlandı</span> : mine ? (
          <form onSubmit={complete}>
            <input name="note" aria-label="Yapılan işlem" placeholder="Yapılan işlemi yaz" minLength={3} maxLength={2000} required />
            <button className="primary" disabled={busy}>Tamamla</button>
          </form>
        ) : <span>Bakım bekleniyor</span>}
      </div>
    </li>
  );
}
