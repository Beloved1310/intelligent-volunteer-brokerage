"use client";
// The coordinator's page (D-88): empty until a volunteer has asked for something, then the
// volunteer's needs, every opportunity to choose from, and what to do about the chosen one.
// It reads only the coordinator's payload (D-89). Everything shown is the engine's; the page only
// groups it and remembers which one is open.
import Link from "next/link";
import { useState } from "react";
import { Card } from "@/components/ui/Card";
import { useBroker, useCoordinatorStep, useMeta } from "@/state/BrokerProvider";
import { OpportunityDetail } from "./OpportunityDetail";
import { OpportunityList } from "./OpportunityList";
import { PolicyPanel } from "./PolicyPanel";
import { VolunteerSummary } from "./VolunteerSummary";
import { opportunitiesOf } from "./opportunities";

function NothingYet() {
  return (
    <Card title="No volunteer to review yet">
      <p>When a volunteer sends their request, their matches appear here, with what to confirm and who to ask before referral.</p>
      <Link className="btn primary" href="/input">Go to the volunteer request</Link>
    </Card>
  );
}

export function CoordinatorView() {
  const { hasVolunteerInput } = useBroker();
  if (!hasVolunteerInput) return <NothingYet />;
  return <Review />;
}

function Review() {
  const step = useCoordinatorStep();
  const rule = useMeta().guide.design_decisions.find((d) => d.id === "human_confirmation")?.rule;
  const items = opportunitiesOf(step.output);
  const [chosen, setChosen] = useState<string>();
  // Keep the choice while it still exists; after a change, fall back to the top match.
  const selected = items.find((o) => o.title === chosen) ?? items[0];
  return (
    <>
      <VolunteerSummary needs={step.output.needs} />
      {items.length ? (
        <div className="review-layout">
          <OpportunityList items={items} selected={selected?.title} onSelect={setChosen} />
          {selected && <OpportunityDetail o={selected} />}
        </div>
      ) : <p className="muted">No opportunities to review.</p>}
      <PolicyPanel current={step.output.policy} alternative={step.policy_alternative} />
      {rule && <p className="hint">{rule}</p>}
    </>
  );
}
