"use client";
import type { ReactNode } from "react";
import { useBroker } from "@/state/BrokerProvider";

/** Renders children once the data they read has arrived: meta always, the first run when `run`. */
export function Ready({ children, run = false }: { children: ReactNode; run?: boolean }) {
  const { meta, views, error } = useBroker();
  if (meta && (!run || views?.panel.steps.length)) return <>{children}</>;
  if (error) return null;   // the shell shows the error
  return <p className="muted loading" role="status">{meta ? "Running the broker…" : "Loading…"}</p>;
}
