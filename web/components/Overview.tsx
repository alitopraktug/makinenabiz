"use client";

import { useState } from "react";
import { number, type Machine } from "@/lib/api";
import { ago, byUrgency, condition, isDrifting, isSilent, leadSensor, type Live, type Work } from "@/lib/state";
import { CareAction } from "./Care";
import { MachineDialog } from "./Forms";
import PulseRing from "./PulseRing";
import Status from "./Status";

/** Ham sayıyı sınırla karşılaştırarak anlatır. */
export function explain(machine: Machine, live: Live) {
  const sensor = leadSensor(machine);
  const value = sensor.trend.at(-1);
  if (value === undefined) return "Bu makineden henüz ölçüm gelmedi.";
  if (isSilent(sensor, live)) return `Son ölçüm ${ago(live.now - live.seenAt[sensor.id])} geldi.`;
  const ratio = value / sensor.warning_limit;
  if (ratio < 1 && isDrifting(sensor)) {
    return `Henüz alarm sınırında değil (%${Math.round(ratio * 100)}) ama kendi normalinden uzaklaşıyor. Yakında kontrol et.`;
  }
  return ratio >= 1
    ? `Titreşim uyarı sınırının ${number(ratio, 1)} katı.`
    : `Titreşim uyarı sınırının %${Math.round(ratio * 100)} seviyesinde.`;
}

function headline(machines: Machine[], live: Live) {
  const list = machines.map((machine) => condition(machine, live));
  const alarms = list.filter((item) => item === "critical" || item === "warning").length;
  const silent = list.filter((item) => item === "silent").length;
  if (alarms) return `${alarms} makine bakım bekliyor`;
  const drifting = list.filter((item) => item === "drift").length;
  if (drifting) return `${drifting} makine normalinden sapıyor`;
  if (silent) return silent === list.length ? "Makinelerden veri gelmiyor" : `${silent} makineden veri gelmiyor`;
  return "Bütün makineler sağlıklı çalışıyor";
}

export default function Overview({ machines, live, work }: { machines: Machine[]; live: Live; work: Work }) {
  const [adding, setAdding] = useState(false);
  const sorted = [...machines].sort(byUrgency(live));
  const urgent = sorted.filter((machine) => machine.status !== "normal");
  const others = sorted.filter((machine) => machine.status === "normal");
  const admin = work.user.role === "admin";

  return (
    <>
      <div className="page-head">
        <h1>{machines.length ? headline(machines, live) : "İlk makineni ekle"}</h1>
        {admin && <button onClick={() => setAdding(true)}>Makine ekle</button>}
      </div>
      {machines.length === 0 && <p className="lead">{admin
        ? "Makinenin adını ve alarm sınırlarını gir. Sensör veri gönderdiğinde burada görünecek."
        : "Yönetici makine eklediğinde burada görünecek."}</p>}

      {urgent.map((machine) => {
        const sensor = leadSensor(machine);
        const alarm = work.alarms.find((item) => item.machine_id === machine.id);
        return (
          <article key={machine.id} className="urgent">
            <a className="urgent-ring" href={`#/makine/${machine.id}`} aria-label={`${machine.name} ayrıntıları`}>
              <PulseRing values={sensor.trend} warning={sensor.warning_limit} critical={sensor.critical_limit} silent={isSilent(sensor, live)} />
            </a>
            <div className="urgent-text">
              <Status value={machine.status} />
              <h2><a href={`#/makine/${machine.id}`}>{machine.name}</a></h2>
              <p>{machine.location}</p>
              <p className="explain">{explain(machine, live)}</p>
            </div>
            {alarm && <CareAction alarm={alarm} work={work} />}
          </article>
        );
      })}

      <ul className="fleet">
        {others.map((machine) => {
          const sensor = leadSensor(machine);
          return (
            <li key={machine.id}>
              <a href={`#/makine/${machine.id}`}>
                <PulseRing values={sensor.trend} warning={sensor.warning_limit} critical={sensor.critical_limit} silent={isSilent(sensor, live)} />
                <span>
                  <b>{machine.name}</b>
                  <small>{machine.location}</small>
                  <Status value={condition(machine, live)} />
                  <small>{explain(machine, live)}</small>
                </span>
              </a>
            </li>
          );
        })}
      </ul>
      {adding && <MachineDialog act={work.act} onClose={() => setAdding(false)} />}
    </>
  );
}
