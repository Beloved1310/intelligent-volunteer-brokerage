"use client";
import { useBroker } from "@/state/BrokerProvider";

/** A status label from the engine. Its tone comes from the server's list (meta.labels.tones),
 *  so the page never matches on wording of its own. */
export function Badge({ label, tone }: { label: string; tone?: string }) {
  const tones = useBroker().meta?.labels.tones;
  return <span className={`badge ${tone ?? tones?.[label] ?? ""}`}>{label}</span>;
}
