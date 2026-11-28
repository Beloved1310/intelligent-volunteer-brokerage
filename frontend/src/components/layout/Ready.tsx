"use client";
import type { ReactNode } from "react";
import { useBroker } from "@/state/BrokerProvider";

/** Renders children once the data they read has arrived: meta always, the first run when `run`. */
export function Ready({ children, run = false }: { children: ReactNode; run?: boolean }) {
  const { meta, views, error, busy, retry } = useBroker();
  if (meta && (!run || views?.panel.steps.length)) return <>{children}</>;
  if (error && !busy) {
    // The shell shows the message; here the page offers the way back.
    return (
      <p className="muted loading">
        Could not load the results.{" "}
        <button type="button" className="btn small" onClick={() => void retry()}>Try again</button>
      </p>
    );
  }
  return <p className="muted loading" role="status">{meta ? "Running the broker..." : "Loading..."}</p>;
}
