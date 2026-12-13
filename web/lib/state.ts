import type { Alarm, Machine, Reading, Sensor, User, WorkOrder } from "./api";

export type Live = { seenAt: Record<number, number>; now: number };
export type Condition = "critical" | "warning" | "drift" | "silent" | "normal";
export type Act = (path: string, body?: unknown, method?: string) => Promise<boolean>;
export type Work = { alarms: Alarm[]; orders: WorkOrder[]; technicians: User[]; user: User; act: Act };

export const TREND = 72;
const SILENT_AFTER = 60_000;
const DRIFT_LIMIT = 5;
export const CONDITION_LABEL: Record<Condition, string> = {
  critical: "Kritik", warning: "Uyarı", drift: "Normalinden sapıyor", silent: "Veri gelmiyor", normal: "Normal",
};
const ORDER: Condition[] = ["critical", "warning", "drift", "silent", "normal"];

/** Art arda üç ölçüm, makinenin kendi sağlıklı döneminden belirgin biçimde uzaksa erken uyarı verilir. */
export const isDrifting = (sensor: Sensor) =>
  sensor.scores.length === 3 && sensor.scores.every((score) => score !== null && score >= DRIFT_LIMIT);

export const isSilent = (sensor: Sensor, live: Live) =>
  !live.seenAt[sensor.id] || live.now - live.seenAt[sensor.id] > SILENT_AFTER;

/** Verisi kesilen makine "Normal" sayılmaz; aktif alarm ise veri kesilse de öncelikli kalır. */
export function condition(machine: Machine, live: Live): Condition {
  if (machine.status !== "normal") return machine.status;
  if (machine.sensors.some((sensor) => !isSilent(sensor, live) && isDrifting(sensor))) return "drift";
  return machine.sensors.some((sensor) => isSilent(sensor, live)) ? "silent" : "normal";
}

/** Aynı durumdaki makinelerden, durması en pahalı olan önce gelir. */
export const byUrgency = (live: Live) => (a: Machine, b: Machine) =>
  ORDER.indexOf(condition(a, live)) - ORDER.indexOf(condition(b, live))
  || (b.downtime_cost ?? 0) - (a.downtime_cost ?? 0) || a.name.localeCompare(b.name, "tr");

/** Normalinden sapan, yoksa sınırına en çok yaklaşan sensör makineyi temsil eder. */
export const leadSensor = (machine: Machine) =>
  machine.sensors.reduce((a, b) => (load(b) > load(a) ? b : a));
const load = (sensor: Sensor) => (isDrifting(sensor) ? 1 : 0) + (sensor.trend.at(-1) ?? 0) / sensor.critical_limit;

const newValue = (value: number | null) => value === null ? [] : [value];

export function addReading(machines: Machine[], reading: Reading): Machine[] {
  return machines.map((machine) => !machine.sensors.some((sensor) => sensor.id === reading.sensor_id) ? machine : {
    ...machine,
    sensors: machine.sensors.map((sensor) => sensor.id !== reading.sensor_id ? sensor : {
      ...sensor,
      run_id: reading.run_id,
      signal: reading.anomaly_signal,
      trend: [...(sensor.run_id === reading.run_id ? sensor.trend : []), ...newValue(reading[sensor.measure])].slice(-TREND),
      scores: [...(sensor.run_id === reading.run_id ? sensor.scores : []), reading.anomaly_score].slice(-3),
    }),
  });
}

export function ago(milliseconds: number) {
  const minutes = Math.floor(milliseconds / 60_000);
  if (minutes < 1) return "şimdi";
  if (minutes < 60) return `${minutes} dakika önce`;
  return minutes < 1440 ? `${Math.floor(minutes / 60)} saat önce` : `${Math.floor(minutes / 1440)} gün önce`;
}
