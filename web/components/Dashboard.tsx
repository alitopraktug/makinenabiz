"use client";

import { useCallback, useEffect, useState } from "react";
import type { Session } from "@/app/page";
import { api, ApiError, type Alarm, type LiveEvent, type Machine, type User, type WorkOrder } from "@/lib/api";
import { useRoute } from "@/lib/route";
import { addReading, type Act, type Live, type Work } from "@/lib/state";
import { useLive } from "@/lib/useLive";
import CarePage from "./Care";
import MachineDetail from "./MachineDetail";
import Overview from "./Overview";

export default function Dashboard({ session, onLogout }: { session: Session; onLogout: () => void }) {
  const { token, user } = session;
  const route = useRoute();
  const [machines, setMachines] = useState<Machine[] | null>(null);
  const [live, setLive] = useState<Live>({ seenAt: {}, now: Date.now() });
  const [alarms, setAlarms] = useState<Alarm[]>([]);
  const [orders, setOrders] = useState<WorkOrder[]>([]);
  const [technicians, setTechnicians] = useState<User[]>([]);
  // Ölçümler grafiğe state yerine doğrudan iletilir; aynı anda gelen olaylar birbirini ezmez.
  const [events] = useState(() => new EventTarget());
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [nextMachines, nextAlarms, nextOrders] = await Promise.all([
        api<Machine[]>("/machines", token), api<Alarm[]>("/alarms", token), api<WorkOrder[]>("/work-orders", token),
      ]);
      const now = Date.now();
      setMachines(nextMachines);
      setLive({
        now,
        seenAt: Object.fromEntries(nextMachines.flatMap((machine) => machine.sensors)
          .filter((sensor) => sensor.data_age_seconds !== null)
          .map((sensor) => [sensor.id, now - sensor.data_age_seconds! * 1000])),
      });
      setAlarms(nextAlarms);
      setOrders(nextOrders);
      setError("");
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 401) onLogout();
      else setError((reason as Error).message);
    }
  }, [token, onLogout]);

  const connected = useLive(token, (event) => {
    events.dispatchEvent(new CustomEvent<LiveEvent>("live", { detail: event }));
    if (event.type !== "reading") return void refresh();
    const now = Date.now();
    setMachines((current) => current && addReading(current, event.reading));
    setLive(({ seenAt }) => ({ now, seenAt: { ...seenAt, [event.reading.sensor_id]: now } }));
  });

  useEffect(() => {
    refresh();
    if (user.role === "admin") api<User[]>("/technicians", token).then(setTechnicians).catch(() => {});
    // Canlı bağlantıda kaçan bir olay olursa ekran yine de güncellenir.
    const reload = setInterval(refresh, 30_000);
    const clock = setInterval(() => setLive((current) => ({ ...current, now: Date.now() })), 10_000);
    return () => { clearInterval(reload); clearInterval(clock); };
  }, [refresh, token, user.role]);

  useEffect(() => {
    document.title = alarms.length ? `(${alarms.length}) MakineNabız` : "MakineNabız";
    return () => { document.title = "MakineNabız"; };
  }, [alarms.length]);

  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(""), 7000);
    return () => clearTimeout(timer);
  }, [notice]);

  const screen = route.page + (route.page === "machine" ? route.id : "");
  useEffect(() => {
    setNotice("");
    window.scrollTo(0, 0);
  }, [screen]);

  const act: Act = async (path, body = {}, method) => {
    try {
      await api(path, token, body, method);
      await refresh();
      setNotice(path.endsWith("/complete") ? "Bakım tamamlandı. Ölçümler yeniden sınırı aşarsa yeni alarm açılır."
        : path.endsWith("/work-orders") || path.endsWith("/inspection") ? "İş teknisyene verildi." : path.endsWith("/limits") ? "Sınırlar kaydedildi."
          : path.endsWith("/baseline") ? "Makinenin yeni normali öğreniliyor. 20 ölçüm sonra tamamlanır." : path.startsWith("/machines/") ? "Duruş maliyeti kaydedildi." : path === "/machines" ? "Makine eklendi. Sensörden ölçüm bekleniyor." : "Alarm görüldü olarak işaretlendi.");
      return true;
    } catch (reason) {
      setError((reason as Error).message);
      return false;
    }
  };

  const work: Work = { alarms, orders, technicians, user, act };
  const machine = route.page === "machine" ? machines?.find((item) => item.id === route.id) : undefined;

  return (
    <div className="app">
      <header>
        <a className="brand" href="#/">
          <svg viewBox="0 0 32 32" aria-hidden><circle cx="16" cy="16" r="5" /><path d="M16 3.5a12.5 12.5 0 1 0 9.6 4.5l2.9-5.2-6.6 2.2A12.5 12.5 0 0 0 16 3.5z" /></svg>
          MakineNabız
        </a>
        <nav aria-label="Ana menü">
          <a href="#/" aria-current={route.page !== "care" ? "page" : undefined}>Makineler</a>
          <a href="#/bakim" aria-current={route.page === "care" ? "page" : undefined}>
            Bakım{alarms.length > 0 && <span className="count" aria-label={`${alarms.length} açık iş`}>{alarms.length}</span>}
          </a>
        </nav>
        {!connected && machines && <span className="offline" role="status">Canlı bağlantı koptu, yeniden bağlanılıyor</span>}
        <div className="account"><span>{user.name}</span><button onClick={onLogout}>Çıkış yap</button></div>
      </header>
      <main>
        {error && <p className="error" role="alert">{error}</p>}
        {machines === null ? !error && <p className="lead">Makineler yükleniyor.</p>
          : route.page === "care" ? <CarePage work={work} />
            : route.page === "machines" ? <Overview machines={machines} live={live} work={work} />
              : machine ? <MachineDetail key={machine.id} machine={machine} token={token} events={events} live={live} work={work} />
                : <><h1>Makine bulunamadı</h1><p className="lead"><a href="#/">Bütün makinelere dön</a></p></>}
      </main>
      <p className="notice" role="status">{notice}</p>
    </div>
  );
}
