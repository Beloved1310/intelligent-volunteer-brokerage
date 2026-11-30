"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { routeFor } from "@/lib/routes";
import { useBroker } from "@/state/BrokerProvider";

/** Before any request, a results page says so and points to where the journey starts (decision 09). */
function WaitingForRequest() {
  return (
    <section className="card waiting" aria-labelledby="waiting-title">
      <h2 id="waiting-title" className="card-title">Nothing to show yet</h2>
      <p>
        This page shows what the broker does with a volunteer's request. Send the request first, and the
        results will appear here.
      </p>
      <Link className="btn primary" href="/input">Go to the volunteer request</Link>
    </section>
  );
}

/** The one place that decides whether a page can render: the reference data must have arrived,
 *  and a page that shows a run's results (`needsRun` in lib/routes.ts) waits for a request. */
export function Ready({ children }: { children: ReactNode }) {
  const { meta, views, error, busy, retry } = useBroker();
  const needsRun = routeFor(usePathname())?.needsRun ?? false;
  const hasRun = !!views?.panel.steps.length;
  if (meta && (!needsRun || hasRun)) return <>{children}</>;
  if (error && !busy) {
    // The shell shows the message; here the page offers the way back.
    return (
      <p className="muted loading">
        Could not load the results.{" "}
        <button type="button" className="btn small" onClick={() => void retry()}>Try again</button>
      </p>
    );
  }
  if (meta && !busy) return <WaitingForRequest />;
  return <p className="muted loading" role="status">{meta ? "Running the broker..." : "Loading..."}</p>;
}
