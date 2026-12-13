"use client";

import { useState } from "react";
import type { Machine, Measure, Sensor } from "@/lib/api";
import { MEASURES } from "@/lib/measures";
import type { Act } from "@/lib/state";
import Dialog from "./Dialog";

const read = (form: FormData, name: string) => Number(String(form.get(name)).replace(",", "."));
const LETTERS: Record<string, string> = { ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u" };
const toKey = (name: string) => name.toLocaleLowerCase("tr-TR").replace(/[çğıöşü]/g, (letter) => LETTERS[letter])
  .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 50);

function limitsError(warning: number, critical: number) {
  if (!(warning > 0) || !(critical > 0)) return "Sınırları sıfırdan büyük bir sayı olarak yaz. Örnek: 0,15 veya 75";
  return critical <= warning ? "Kritik sınır, uyarı sınırından büyük olmalı." : "";
}

function LimitFields({ sensor, measure }: { sensor?: Sensor; measure: Measure }) {
  const { example, unit } = MEASURES[measure];
  const label = unit && ` (${unit.trim()})`;
  const text = (value?: number) => value?.toString().replace(".", ",");
  return (
    <div className="pair">
      <label>{`Uyarı sınırı${label}`}<input name="warning" inputMode="decimal" defaultValue={text(sensor?.warning_limit)} placeholder={example[0]} required /></label>
      <label>{`Kritik sınır${label}`}<input name="critical" inputMode="decimal" defaultValue={text(sensor?.critical_limit)} placeholder={example[1]} required /></label>
    </div>
  );
}

/** Boş alan null olur; geçersiz sayı NaN döner. */
function readCost(form: FormData) {
  const text = String(form.get("cost")).replace(/\s|\.(?=\d{3}(\D|$))/g, "").replace(",", ".");
  return text === "" ? null : Number(text);
}
const costError = (cost: number | null) =>
  cost === null || (cost >= 0 && cost <= 1e9) ? "" : "Duruş maliyetini sayı olarak yaz. Örnek: 12.000";

function CostField({ machine }: { machine?: Machine }) {
  return <label>Bir saat durursa kayıp (TL, isteğe bağlı)<input name="cost" inputMode="decimal" placeholder="12.000" defaultValue={machine?.downtime_cost?.toLocaleString("tr-TR")} /></label>;
}

function useSave(onClose: () => void) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function save(problem: string, work: () => Promise<boolean>) {
    setError(problem);
    if (problem) return;
    setBusy(true);
    if (await work()) onClose();
    else {
      setBusy(false);
      setError("Kaydedilemedi. Ekranın üstündeki açıklamaya bak.");
    }
  }
  return { error, busy, save };
}

function Buttons({ busy, label, onClose }: { busy: boolean; label: string; onClose: () => void }) {
  return (
    <div className="dialog-buttons">
      <button type="button" className="quiet" onClick={onClose}>Vazgeç</button>
      <button className="primary" disabled={busy}>{label}</button>
    </div>
  );
}

export function LimitsDialog({ sensor, act, onClose }: { sensor: Sensor; act: Act; onClose: () => void }) {
  const { error, busy, save } = useSave(onClose);
  return (
    <Dialog title="Alarm sınırları" onClose={onClose}>
      <form onSubmit={(event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const [warning, critical] = [read(form, "warning"), read(form, "critical")];
        save(limitsError(warning, critical),
          () => act(`/sensors/${sensor.id}/limits`, { warning_limit: warning, critical_limit: critical }, "PATCH"));
      }}>
        <p>{MEASURES[sensor.measure].name} art arda üç ölçümde sınırı geçerse alarm açılır. Değişiklik yeni ölçümlerde geçerli olur.</p>
        <LimitFields sensor={sensor} measure={sensor.measure} />
        {error && <p className="error" role="alert">{error}</p>}
        <Buttons busy={busy} label="Sınırları kaydet" onClose={onClose} />
      </form>
    </Dialog>
  );
}

export function CostDialog({ machine, act, onClose }: { machine: Machine; act: Act; onClose: () => void }) {
  const { error, busy, save } = useSave(onClose);
  return (
    <Dialog title="Duruş maliyeti" onClose={onClose}>
      <form onSubmit={(event) => {
        event.preventDefault();
        const cost = readCost(new FormData(event.currentTarget));
        save(costError(cost), () => act(`/machines/${machine.id}`, { downtime_cost: cost }, "PATCH"));
      }}>
        <p>Aynı anda birden fazla makine uyarı verirse, durması en pahalı olan önce gösterilir.</p>
        <CostField machine={machine} />
        {error && <p className="error" role="alert">{error}</p>}
        <Buttons busy={busy} label="Maliyeti kaydet" onClose={onClose} />
      </form>
    </Dialog>
  );
}

export function RelearnDialog({ sensor, act, onClose }: { sensor: Sensor; act: Act; onClose: () => void }) {
  const { error, busy, save } = useSave(onClose);
  return (
    <Dialog title="Yeni normali öğren" onClose={onClose}>
      <form onSubmit={(event) => {
        event.preventDefault();
        save("", () => act(`/sensors/${sensor.id}/baseline`, {}));
      }}>
        <p>Bunu makineyi kontrol edip sağlam bulduysan kullan. Örneğin yük, hız veya parça değiştiyse ölçümler kalıcı olarak farklı olabilir.</p>
        <p>Sistem sonraki 20 ölçümü normal kabul eder. Alarm sınırları değişmez.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <Buttons busy={busy} label="Makine sağlam, yeniden öğren" onClose={onClose} />
      </form>
    </Dialog>
  );
}

const KEY_END: Record<Measure, string> = { rms: "titresim", temperature: "sicaklik", motor_current: "akim" };

export function MachineDialog({ act, onClose }: { act: Act; onClose: () => void }) {
  const { error, busy, save } = useSave(onClose);
  const [name, setName] = useState("");
  const [measure, setMeasure] = useState<Measure>("rms");
  const key = toKey(name);
  const sensorKey = `${key}-${KEY_END[measure]}`;
  return (
    <Dialog title="Makine ekle" onClose={onClose}>
      <form onSubmit={(event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const [warning, critical] = [read(form, "warning"), read(form, "critical")];
        const cost = readCost(form);
        save(key ? limitsError(warning, critical) || costError(cost) : "Makine adında en az bir harf veya rakam olmalı.", () => act("/machines", {
          name, location: form.get("location"), downtime_cost: cost,
          sensors: [{ key: sensorKey, name: form.get("sensor"), measure, warning_limit: warning, critical_limit: critical }],
        }));
      }}>
        <label>Makine adı<input value={name} onChange={(event) => setName(event.target.value)} maxLength={100} placeholder="Pompa 3" required /></label>
        <label>Bulunduğu yer<input name="location" maxLength={100} placeholder="Üretim hattı A" required /></label>
        <label>Alarmı hangi ölçüm açsın?
          <select value={measure} onChange={(event) => setMeasure(event.target.value as Measure)}>
            {(Object.keys(MEASURES) as Measure[]).map((item) => <option key={item} value={item}>{MEASURES[item].name}</option>)}
          </select>
        </label>
        <label>Ölçüm noktası<input name="sensor" maxLength={100} placeholder="Motor gövdesi" required /></label>
        <LimitFields measure={measure} />
        <CostField />
        <p className="hint">Sınırlar için makine üreticisinin değerlerini kullan.{key && <> Sensör anahtarı <code>{sensorKey}</code> olacak.</>}</p>
        {error && <p className="error" role="alert">{error}</p>}
        <Buttons busy={busy} label="Makineyi ekle" onClose={onClose} />
      </form>
    </Dialog>
  );
}
