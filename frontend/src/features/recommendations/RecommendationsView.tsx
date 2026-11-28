"use client";
import Link from "next/link";
import { useLatestStep } from "@/state/BrokerProvider";
import { NoResult, VolunteerCard } from "./cards";
import { OtherOutcomes } from "./OtherOutcomes";

/** The volunteer's matches. The coordinator's view of the same run has its own page (D-88). */
export function RecommendationsView() {
  const step = useLatestStep();
  const story = step.output.story;
  return (
    <>
      {story.recommendations.length
        ? story.recommendations.map((r) => <VolunteerCard key={r.title} r={r} />)
        : <NoResult result={step.output.no_result} />}
      <OtherOutcomes story={story} />
      <p className="hint">Coordinators: what to confirm, and who to ask, is under <Link href="/coordinator">For coordinators</Link>.</p>
    </>
  );
}
