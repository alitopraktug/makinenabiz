export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type User = { id: number; name: string; email: string; role: "admin" | "technician" };
export type Measure = "rms" | "temperature" | "motor_current";
export type Signal = Measure | "kurtosis" | "pressure" | "efficiency";
export type Sensor = { id: number; key: string; name: string; measure: Measure; warning_limit: number; critical_limit: number; run_id: string | null; trend: number[]; scores: (number | null)[]; signal: Signal | null; data_age_seconds: number | null };
export type Status = "normal" | "warning" | "critical";
export type Machine = { id: number; name: string; location: string; downtime_cost: number | null; status: Status; sensors: Sensor[] };
export type Reading = {
  id: number; sensor_id: number; run_id: string; seq: number; measured_at: string;
  rms: number | null; kurtosis: number | null; skewness: number | null; peak: number | null; crest_factor: number | null;
  temperature: number | null; motor_current: number | null; pressure: number | null; efficiency: number | null;
  anomaly_score: number | null; anomaly_signal: Signal | null;
};
export type Alarm = {
  id: number; sensor_id: number; sensor_name: string; machine_id: number; machine_name: string; severity: "warning" | "critical";
  reason: string; status: "open" | "acknowledged" | "resolved"; opened_at: string; work_order_id: number | null;
};
export type WorkOrder = {
  id: number; alarm_id: number; machine_id: number; machine_name: string; sensor_name: string; reason: string;
  severity: "warning" | "critical"; assigned_to: number; technician_name: string;
  status: "open" | "completed"; note: string | null; created_at: string; completed_at: string | null;
};
export type LiveEvent =
  | { type: "ready" }
  | { type: "reading"; reading: Reading }
  | { type: "alarm"; alarm_id: number }
  | { type: "work_order"; work_order_id: number };

export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

export async function api<T>(path: string, token: string | null, body?: unknown, method = body === undefined ? "GET" : "POST"): Promise<T> {
  let response: Response;
  try {
    response = await fetch(API_URL + path, {
      method,
      headers: {
        ...(token && { Authorization: `Bearer ${token}` }),
        ...(body !== undefined && { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Sunucuya ulaşılamıyor. Bağlantını kontrol edip yeniden dene.", 0);
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : "İşlem tamamlanamadı.";
    throw new ApiError(detail, response.status);
  }
  return data as T;
}

export const number = (value: number, digits = 2) =>
  value.toLocaleString("tr-TR", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export const money = (value: number) => `${value.toLocaleString("tr-TR", { maximumFractionDigits: 0 })} TL`;

export const dateTime = (value: string) =>
  new Date(value).toLocaleString("tr-TR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
