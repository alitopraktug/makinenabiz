import { number, type Sensor } from "@/lib/api";
import { limitText, valueText } from "@/lib/measures";
import { TREND } from "@/lib/state";

type Props = { values: number[]; warning: number; critical: number; measure?: Sensor["measure"]; silent?: boolean; className?: string };

const INNER = 37;
const CRITICAL = 76;
const OUTER = 92;
const STEP = (2 * Math.PI * 0.955) / (TREND - 1);

/**
 * Son ölçümleri rulman kesiti gibi bir halkaya sarar. Saat yönünde ilerler, en yeni ölçüm en üsttedir.
 * Sağlıklı makinede iz düzgün bir dairedir; ölçüm arttıkça dışarı taşar.
 */
export default function PulseRing({ values, warning, critical, measure = "rms", silent = false, className = "" }: Props) {
  const radius = (value: number) => Math.min(INNER + (value / critical) * (CRITICAL - INNER), OUTER);
  const points = values.slice(-TREND).map((value, index, list) => {
    const angle = -(list.length - 1 - index) * STEP;
    return [100 + radius(value) * Math.sin(angle), 100 - radius(value) * Math.cos(angle)] as const;
  });
  const path = points.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" L");
  const latest = values.at(-1);
  const level = silent || latest === undefined ? "silent" : latest >= critical ? "critical" : latest >= warning ? "warning" : "normal";
  const label = latest === undefined
    ? "Henüz ölçüm yok"
    : `Son ölçüm ${valueText(latest, measure)}. Uyarı sınırı ${limitText(warning, measure)}, kritik sınır ${limitText(critical, measure)}.`;

  return (
    <svg className={`ring ${level} ${className}`} viewBox="0 0 200 200" role="img" aria-label={label}>
      {points.length > 1 && <path className="ring-fill" d={`M100,100 L${path} Z`} />}
      <circle className="ring-limit warn" cx="100" cy="100" r={radius(warning)} />
      <circle className="ring-limit crit" cx="100" cy="100" r={CRITICAL} />
      {points.length > 1 && <path className="ring-trace" d={`M${path}`} />}
      <circle className="ring-core" cx="100" cy="100" r={INNER} />
      {points.length > 0 && <circle className="ring-now" cx={points.at(-1)![0]} cy={points.at(-1)![1]} r="5" />}
      <text x="100" y="107" textAnchor="middle">{latest === undefined ? "–" : number(latest, latest >= 10 ? 1 : 2)}</text>
    </svg>
  );
}
