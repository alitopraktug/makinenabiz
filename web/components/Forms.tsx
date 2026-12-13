"use client";

import { useState } from "react";
import type { Sensor } from "@/lib/api";
import type { Act } from "@/lib/state";
import Dialog from "./Dialog";

const read = (form: FormData, name: string) => Number(String(form.get(name)).replace(",", "."));
const LETTERS: Record<string, string> = { ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u" };
const toKey = (name: string) => name.toLocaleLowerCase("tr-TR").replace(/[çğıöşü]/g, (letter) => LETTERS[letter])
  .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 50);

function limitsError(warning: number, critical: number) {
  if (!(warning > 0) || !(critical > 0)) return "Sınırları sıfırdan büyük bir sayı olarak yaz. Örnek: 0,15";
  return critical <= warning ? "Kritik sınır, uyarı sınırından büyük olmalı." : "";
}

function LimitFields({ sensor }: { sensor?: Sensor }) {
  const text = (value?: number) => value?.toString().replace(".", ",");
  return (
    <div className="pair">
      <label>Uyarı sınırı<input name="warning" inputMode="decimal" defaultValue={text(sensor?.warning_limit)} placeholder="0,15" required /></label>
      <label>Kritik sınır<input name="critical" inputMode="decimal" defaultValue={text(sensor?.critical_limit)} placeholder="0,25" required /></label>
    </div>
  );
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
        <p>Titreşim art arda üç ölçümde sınırı geçerse alarm açılır. Değişiklik yeni ölçümlerde geçerli olur.</p>
        <LimitFields sensor={sensor} />
        {error && <p className="error" role="alert">{error}</p>}
        <Buttons busy={busy} label="Sınırları kaydet" onClose={onClose} />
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
        <p>Bunu makineyi kontrol edip sağlam bulduysan kullan. Örneğin yük, hız veya parça değiştiyse titreşim kalıcı olarak farklı olabilir.</p>
        <p>Sistem sonraki 20 ölçümü normal kabul eder. Alarm sınırları değişmez.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <Buttons busy={busy} label="Makine sağlam, yeniden öğren" onClose={onClose} />
      </form>
    </Dialog>
  );
}

export function MachineDialog({ act, onClose }: { act: Act; onClose: () => void }) {
  const { error, busy, save } = useSave(onClose);
  const [name, setName] = useState("");
  const key = toKey(name);
  return (
    <Dialog title="Makine ekle" onClose={onClose}>
      <form onSubmit={(event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const [warning, critical] = [read(form, "warning"), read(form, "critical")];
        save(key ? limitsError(warning, critical) : "Makine adında en az bir harf veya rakam olmalı.", () => act("/machines", {
          name, location: form.get("location"),
          sensors: [{ key: `${key}-titresim`, name: form.get("sensor"), warning_limit: warning, critical_limit: critical }],
        }));
      }}>
        <label>Makine adı<input value={name} onChange={(event) => setName(event.target.value)} maxLength={100} placeholder="Pompa 3" required /></label>
        <label>Bulunduğu yer<input name="location" maxLength={100} placeholder="Üretim hattı A" required /></label>
        <label>Ölçüm noktası<input name="sensor" maxLength={100} defaultValue="Rulman titreşimi" required /></label>
        <LimitFields />
        <p className="hint">Sınırlar için makine üreticisinin değerlerini kullan.{key && <> Sensör anahtarı <code>{key}-titresim</code> olacak.</>}</p>
        {error && <p className="error" role="alert">{error}</p>}
        <Buttons busy={busy} label="Makineyi ekle" onClose={onClose} />
      </form>
    </Dialog>
  );
}
