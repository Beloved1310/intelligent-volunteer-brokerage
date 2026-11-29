"use client";
import { usePathname, useRouter } from "next/navigation";
import { routeFor } from "@/lib/routes";
import { useBroker, useJourney } from "@/state/BrokerProvider";

/** A slim reminder of where the journey stands, with undo and start over. */
export function JourneyBar() {
  const { busy, undo, startOver, meta } = useBroker();
  const router = useRouter();
  const journey = useJourney();
  const route = routeFor(usePathname());
  const last = journey[journey.length - 1];
  if (!meta || !last || route?.href === "/") return null;
  return (
    <div className="journey" aria-live="polite">
      <p>
        {busy ? <span className="pulse">Updating...</span> : <span className="journey-step">Step {last.number}</span>}
        <span className="journey-label" title={last.label}>{last.label}</span>
      </p>
      <div className="journey-actions">
        <button className="link" onClick={() => void undo()} disabled={busy || journey.length < 2}>Undo</button>
        <button className="link" onClick={() => { startOver(); router.push("/input"); }}>Start over</button>
      </div>
    </div>
  );
}
