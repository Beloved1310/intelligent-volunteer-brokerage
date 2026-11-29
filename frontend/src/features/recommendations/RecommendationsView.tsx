"use client";
import Link from "next/link";
import { useVolunteerStep } from "@/state/BrokerProvider";
import { NoResult, VolunteerCard } from "./cards";

/** The volunteer's matches, from the volunteer's payload only (decision 08). The coordinator's view of
 *  the same run, with every other role and why, is on its own page (decision 08). */
export function RecommendationsView() {
  const out = useVolunteerStep().output;
  return (
    <>
      {out.recommendations.length
        ? out.recommendations.map((r) => <VolunteerCard key={r.title} r={r} />)
        : <NoResult result={out.no_result} />}
      <p className="hint">Coordinators: every other role, what to confirm and who to ask are under <Link href="/coordinator">For coordinators</Link>.</p>
    </>
  );
}
