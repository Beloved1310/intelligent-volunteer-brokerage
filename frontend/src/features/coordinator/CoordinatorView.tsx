"use client";
// The coordinator's page (decision 08): the volunteer's needs, every opportunity to choose from, and what
// to do about the chosen one. Before any request, <Ready> shows the shared empty state (decision 09).
// It reads only the coordinator's payload (decision 08). Everything shown is the engine's; the page only
// groups it and remembers which one is open.
import { useState } from "react";
import { useCoordinatorStep, useMeta } from "@/state/BrokerProvider";
import { ChangeNotice } from "./ChangeNotice";
import { OpportunityDetail } from "./OpportunityDetail";
import { OpportunityList } from "./OpportunityList";
import { PolicyPanel } from "./PolicyPanel";
import { VolunteerSummary } from "./VolunteerSummary";
import { opportunitiesOf } from "./opportunities";

export function CoordinatorView() {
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
      {step.update && <ChangeNotice update={step.update} />}
      <VolunteerSummary needs={step.output.needs} />
      {items.length ? (
        <div className="review-layout">
          <OpportunityList items={items} selected={selected?.title} onSelect={setChosen} was={step.update?.was} />
          {selected && <OpportunityDetail o={selected} restricted={step.output.restricted[selected.title]} />}
        </div>
      ) : <p className="muted">No opportunities to review.</p>}
      <PolicyPanel current={step.output.policy} alternative={step.policy_alternative} />
      {rule && <p className="hint">{rule}</p>}
    </>
  );
}
