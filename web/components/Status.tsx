import { CONDITION_LABEL, type Condition } from "@/lib/state";

const SHAPES: Record<Condition, React.ReactNode> = {
  critical: <path d="M5.5 1h5L15 5.5v5L10.5 15h-5L1 10.5v-5z" />,
  warning: <path d="M8 1.2 15.4 14.5H.6z" />,
  drift: <path d="M8 .8 15.2 8 8 15.2.8 8z" />,
  silent: <circle cx="8" cy="8" r="5.6" fill="none" strokeWidth="2.2" strokeDasharray="3.2 2.6" />,
  normal: <circle cx="8" cy="8" r="6.6" />,
};

/** Renk görmeyenler için her durumun şekli de farklıdır. */
export default function Status({ value }: { value: Condition }) {
  return (
    <span className={`status ${value}`}>
      <svg viewBox="0 0 16 16" aria-hidden>{SHAPES[value]}</svg>{CONDITION_LABEL[value]}
    </span>
  );
}
