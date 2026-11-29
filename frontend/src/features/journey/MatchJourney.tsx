"use client";
// The volunteer's journey after the request, on one page: each button is the cause, and the step it
// reveals underneath is the effect (decision 09). Every step reads the same run; nothing is recomputed here.
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Card } from "@/components/ui/Card";
import { CommunityIllustration } from "@/components/ui/CommunityIllustration";
import type { IllustrationScene } from "@/lib/scenes";
import { useJourney, useMeta } from "@/state/BrokerProvider";
import { ChangeView, changeStep } from "@/features/change/ChangeView";
import { CheckedView } from "@/features/checked/CheckedView";
import { RecommendationsView } from "@/features/recommendations/RecommendationsView";
import { UnderstoodView } from "@/features/understood/UnderstoodView";

interface Step {
  /** Section id in data/demo_guide.json, for its number, title and caption. */
  section: string;
  /** The button that reveals this step. The first step needs none: the request revealed it. */
  reveal?: string;
  scene: IllustrationScene;
  alt: string;
  view: () => ReactNode;
}

const STEPS: Step[] = [
  { section: "understood", scene: "heard", view: () => <UnderstoodView />,
    alt: "A coordinator reads back a volunteer's interests and preferences so the volunteer can confirm what was understood." },
  { section: "checked", reveal: "Check the roles", scene: "checked", view: () => <CheckedView />,
    alt: "A volunteer and coordinator check time, delivery mode, distance, and eligibility on a role sheet." },
  { section: "recommendations", reveal: "Show the best matches", scene: "matches", view: () => <RecommendationsView />,
    alt: "A volunteer and coordinator compare three role cards representing different activities." },
  { section: "change", reveal: "What if their circumstances change?", scene: "change", view: () => <ChangeView />,
    alt: "The volunteer and coordinator update the plan: online volunteering is crossed out and an in-person option is marked." },
];

function StepSection({ step, children }: { step: Step; children: ReactNode }) {
  const sections = useMeta().guide.sections;
  const guide = sections.find((s) => s.id === step.section);
  const total = sections.filter((s) => s.number).length;
  return (
    <section className="stage" id={step.section} aria-labelledby={`${step.section}-title`}>
      <header className="stage-head">
        <div>
          <span className="eyebrow">Step {guide?.number} of {total}</span>
          <h2 id={`${step.section}-title`}>{guide?.title}</h2>
          {guide?.caption && <p className="caption">{guide.caption}</p>}
        </div>
        <figure className="stage-art"><CommunityIllustration scene={step.scene} alt={step.alt} /></figure>
      </header>
      {children}
    </section>
  );
}

export function MatchJourney() {
  // Once a change has been applied, every step is already part of the story, so all are shown.
  const changed = !!changeStep(useJourney());
  const [shown, setShown] = useState(changed ? STEPS.length : 1);
  const revealed = useRef<string | null>(null);

  useEffect(() => {
    if (!revealed.current) return;
    document.getElementById(revealed.current)?.scrollIntoView({ behavior: "smooth", block: "start" });
    revealed.current = null;
  }, [shown]);

  const next = STEPS[shown];
  return (
    <>
      {STEPS.slice(0, shown).map((step) => <StepSection key={step.section} step={step}>{step.view()}</StepSection>)}
      {next?.reveal && (
        <Card className="stage-next">
          <button type="button" className="btn primary large"
            onClick={() => { revealed.current = next.section; setShown((n) => n + 1); }}>
            {next.reveal}
          </button>
        </Card>
      )}
    </>
  );
}
