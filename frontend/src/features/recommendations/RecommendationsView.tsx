"use client";
import { useState } from "react";
import { useLatestStep } from "@/state/BrokerProvider";
import { CoordinatorCard, NoResult, VolunteerCard } from "./cards";
import { OtherOutcomes } from "./OtherOutcomes";
import { PolicyPanel } from "./PolicyPanel";

type Perspective = "volunteer" | "coordinator";
const PERSPECTIVES: [Perspective, string][] = [["volunteer", "For the volunteer"], ["coordinator", "For the coordinator"]];

export function RecommendationsView() {
  const step = useLatestStep();
  const story = step.output.story;
  const [perspective, setPerspective] = useState<Perspective>("volunteer");
  const MatchCard = perspective === "volunteer" ? VolunteerCard : CoordinatorCard;
  return (
    <>
      <div className="segmented" role="group" aria-label="View">
        {PERSPECTIVES.map(([k, label]) => (
          <button key={k} type="button" aria-pressed={perspective === k} onClick={() => setPerspective(k)}>{label}</button>
        ))}
      </div>
      {story.recommendations.length
        ? story.recommendations.map((r) => <MatchCard key={r.title} r={r} />)
        : <NoResult result={step.output.no_result} />}
      <PolicyPanel current={step.output.policy} alternative={step.policy_alternative} />
      <OtherOutcomes story={story} />
    </>
  );
}
