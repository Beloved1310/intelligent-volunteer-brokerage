import { toneOf } from "@/lib/format";

/** A status label from the engine. The tone follows the label; it never decides it. */
export function Badge({ label, tone }: { label: string; tone?: string }) {
  return <span className={`badge ${tone ?? toneOf(label)}`}>{label}</span>;
}
