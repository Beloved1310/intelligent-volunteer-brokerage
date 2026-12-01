"use client";
// The coordinator's page (decision 08): the volunteer's needs, every opportunity to choose from, and what
// to do about the chosen one. Before any request, <Ready> shows the shared empty state (decision 09).
// It reads only the coordinator's payload (decision 08). Everything shown is the engine's. The page only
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
  const [reviewing, setReviewing] = useState(false);
  // Keep the choice while it still exists. After a change, fall back to the top match.
  const selected = items.find((o) => o.title === chosen) ?? items[0];
  const matched = step.output.recommendations.length > 0;
  const choose = (title: string) => { setChosen(title); setReviewing(true); };
  return (
    <>
      {step.update && <ChangeNotice update={step.update} />}
      <VolunteerSummary needs={step.output.needs} />
      {items.length ? reviewing && selected ? (
        <section aria-labelledby="review-stage-title" className="coordinator-stage">
          <button type="button" className="btn ghost coordinator-back" onClick={() => setReviewing(false)}>
            Back to roles
          </button>
          <h2 id="review-stage-title" className="coordinator-review-title">Review this role</h2>
          <OpportunityDetail id="review-action-title" o={selected}
            restricted={step.output.restricted[selected.title]} />
          <PolicyPanel current={step.output.policy} alternative={step.policy_alternative} />
          {rule && <p className="hint coordinator-rule">{rule}</p>}
        </section>
      ) : (
        <section aria-labelledby="choose-role-title" className="coordinator-stage">
          <header className="coordinator-stage-heading">
            <h2 id="choose-role-title">{matched ? "Choose a role to review" : "No role is recommended"}</h2>
            <p>
              {matched
                ? "Start with the recommended roles. Select one to see what needs checking."
                : "Nothing fits what the volunteer needs right now. Select any role to see why."}
            </p>
          </header>
          <OpportunityList items={items} onSelect={choose} was={step.update?.was} />
        </section>
      ) : <p className="muted">No opportunities to review.</p>}
    </>
  );
}
