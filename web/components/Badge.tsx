const LABELS = { normal: "Normal", warning: "Uyarı", critical: "Kritik" };
const ICONS = { normal: "✓", warning: "!", critical: "✕" };

export default function Badge({ status }: { status: keyof typeof LABELS }) {
  return <span className={`badge ${status}`}><i aria-hidden>{ICONS[status]}</i>{LABELS[status]}</span>;
}
