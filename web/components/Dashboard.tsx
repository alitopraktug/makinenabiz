"use client";

import { useCallback, useEffect, useState } from "react";
import type { Session } from "@/app/page";
import { api, ApiError, type Alarm, type LiveEvent, type Machine, type User, type WorkOrder } from "@/lib/api";
import { useLive } from "@/lib/useLive";
import { AlarmList, WorkOrderList } from "./Lists";
import MachinePanel from "./MachinePanel";

type Tab = "machines" | "alarms" | "orders";

export default function Dashboard({ session, onLogout }: { session: Session; onLogout: () => void }) {
  const { token, user } = session;
  const [tab, setTab] = useState<Tab>(user.role === "technician" ? "orders" : "machines");
  const [machines, setMachines] = useState<Machine[] | null>(null);
  const [alarms, setAlarms] = useState<Alarm[]>([]);
  const [orders, setOrders] = useState<WorkOrder[]>([]);
  const [technicians, setTechnicians] = useState<User[]>([]);
  // Ölçümler state yerine doğrudan iletilir; aynı anda gelen olaylar birbirini ezmez.
  const [live] = useState(() => new EventTarget());
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [nextMachines, nextAlarms, nextOrders] = await Promise.all([
        api<Machine[]>("/machines", token), api<Alarm[]>("/alarms", token), api<WorkOrder[]>("/work-orders", token),
      ]);
      setMachines(nextMachines);
      setAlarms(nextAlarms);
      setOrders(nextOrders);
      setError("");
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 401) onLogout();
      else setError((reason as Error).message);
    }
  }, [token, onLogout]);

  const connected = useLive(token, (next) => {
    live.dispatchEvent(new CustomEvent<LiveEvent>("live", { detail: next }));
    if (next.type !== "reading") refresh();
  });

  useEffect(() => {
    refresh();
    if (user.role === "admin") api<User[]>("/technicians", token).then(setTechnicians).catch(() => {});
    // Canlı bağlantıda kaçan bir olay olursa ekran yine de güncellenir.
    const timer = setInterval(refresh, 30_000);
    return () => clearInterval(timer);
  }, [refresh, token, user.role]);

  async function act(path: string, body: unknown = {}) {
    try {
      await api(path, token, body);
      await refresh();
    } catch (reason) {
      setError((reason as Error).message);
    }
  }

  const openOrders = orders.filter((order) => order.status === "open").length;
  const tabs: [Tab, string, number][] = [
    ["machines", "Makineler", 0], ["alarms", "Alarmlar", alarms.length], ["orders", "İş emirleri", openOrders],
  ];

  return (
    <>
      <header>
        <b>MakineNabız</b>
        <nav>
          {tabs.map(([key, label, count]) => (
            <button key={key} aria-current={tab === key ? "page" : undefined} onClick={() => setTab(key)}>
              {label}{count > 0 && <span className="count">{count}</span>}
            </button>
          ))}
        </nav>
        <span className={connected ? "live" : "live off"}>{connected ? "Canlı" : "Yeniden bağlanıyor"}</span>
        <span className="user">{user.name}</span>
        <button onClick={onLogout}>Çıkış</button>
      </header>
      <main>
        {error && <p className="error" role="alert">{error}</p>}
        {tab === "machines" && (machines
          ? <MachinePanel machines={machines} token={token} live={live} />
          : !error && <p className="empty">Makineler yükleniyor.</p>)}
        {tab === "alarms" && <AlarmList alarms={alarms} technicians={technicians} admin={user.role === "admin"} act={act} />}
        {tab === "orders" && <WorkOrderList orders={orders} userId={user.id} act={act} />}
      </main>
    </>
  );
}
