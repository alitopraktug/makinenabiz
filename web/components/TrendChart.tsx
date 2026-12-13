"use client";

import { useEffect, useRef, useState } from "react";
import { dateTime, number, type Reading, type Signal } from "@/lib/api";

type Limit = { label: string; value: number; kind: "warning" | "critical" };
type Props = { title: string; note: string; readings: Reading[]; field: Signal; digits: number; unit?: string; limits?: Limit[] };

const HEIGHT = 220;
const PAD = { top: 12, right: 12, bottom: 26, left: 46 };

function niceStep(max: number) {
  const power = 10 ** Math.floor(Math.log10(max / 4));
  return [1, 2, 5, 10].map((factor) => factor * power).find((step) => max / step <= 4.01)!;
}

export default function TrendChart({ title, note, readings: all, field, digits, unit = "", limits = [] }: Props) {
  const readings = all.filter((reading) => reading[field] !== null);
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(600);
  const [active, setActive] = useState<number | null>(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(entry.contentRect.width, 240)));
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  const values = readings.map((reading) => reading[field]!);
  const top = Math.max(...values, ...limits.map((limit) => limit.value), 0.01) * 1.1;
  const step = niceStep(top);
  const ticks = Array.from({ length: Math.floor(top / step) + 1 }, (_, index) => index * step);
  const plotWidth = width - PAD.left - PAD.right;
  const x = (index: number) => PAD.left + (plotWidth * index) / Math.max(readings.length - 1, 1);
  const y = (value: number) => PAD.top + (HEIGHT - PAD.top - PAD.bottom) * (1 - Math.max(value, 0) / top);
  const selected = active === null ? null : Math.min(active, readings.length - 1);
  const tick = (value: number) => value.toLocaleString("tr-TR", { maximumFractionDigits: 3 });

  function move(event: React.PointerEvent<SVGSVGElement>) {
    const ratio = (event.clientX - event.currentTarget.getBoundingClientRect().left - PAD.left) / plotWidth;
    setActive(Math.round(Math.min(Math.max(ratio, 0), 1) * (readings.length - 1)));
  }

  function key(event: React.KeyboardEvent) {
    const change = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!change) return;
    event.preventDefault();
    setActive(Math.min(Math.max((selected ?? readings.length - 1) + change, 0), readings.length - 1));
  }

  return (
    <figure className="chart" ref={box}>
      <figcaption><span><b>{title}</b>{note}</span><strong>{values.length ? number(values.at(-1)!, digits) + unit : "–"}</strong></figcaption>
      {readings.length === 0 ? <p className="lead">Sensör veri gönderdiğinde grafik burada başlayacak.</p> : (
        <div className="plot">
          <svg width={width} height={HEIGHT} role="img" tabIndex={0} aria-label={`${title} grafiği, ${readings.length} ölçüm`}
            onPointerMove={move} onPointerLeave={() => setActive(null)} onKeyDown={key} onBlur={() => setActive(null)}>
            {ticks.map((value) => (
              <g key={value}>
                <line className={value ? "grid" : "axis"} x1={PAD.left} x2={width - PAD.right} y1={y(value)} y2={y(value)} />
                <text x={PAD.left - 8} y={y(value) + 4} textAnchor="end">{tick(value)}</text>
              </g>
            ))}
            {limits.map((limit) => (
              <g key={limit.kind}>
                <line className={`limit ${limit.kind}`} x1={PAD.left} x2={width - PAD.right} y1={y(limit.value)} y2={y(limit.value)} />
                <text x={PAD.left + 6} y={y(limit.value) - 5}>{limit.label} {tick(limit.value)}</text>
              </g>
            ))}
            <text x={PAD.left} y={HEIGHT - 6}>{dateTime(readings[0].measured_at)}</text>
            <text x={width - PAD.right} y={HEIGHT - 6} textAnchor="end">{dateTime(readings.at(-1)!.measured_at)}</text>
            <polyline className="series" points={values.map((value, index) => `${x(index)},${y(value)}`).join(" ")} />
            {selected !== null && <line className="cursor" x1={x(selected)} x2={x(selected)} y1={PAD.top} y2={HEIGHT - PAD.bottom} />}
            <circle className="point" r={4.5} cx={x(selected ?? values.length - 1)} cy={y(values[selected ?? values.length - 1])} />
          </svg>
          {selected !== null && (
            <div className="tooltip" style={{ left: Math.min(Math.max(x(selected), 70), width - 70) }}>
              <strong>{number(values[selected], digits)}{unit}</strong>{dateTime(readings[selected].measured_at)}
            </div>
          )}
        </div>
      )}
    </figure>
  );
}
