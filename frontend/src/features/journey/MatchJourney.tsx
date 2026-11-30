"use client";
// The volunteer's journey after the request: one step at a time, with Back and Next (decision 09).
// Steps 2-5 of the journey; the request page is step 1. Every step reads the same run.
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { CommunityIllustration } from "@/components/ui/CommunityIllustration";
import type { IllustrationScene } from "@/lib/scenes";
import { plural } from "@/lib/format";
import { useBroker, useJourney, useLatestStep, useMeta, useVolunteerStep } from "@/state/BrokerProvider";
import { ChangeView, changeStep } from "@/features/change/ChangeView";
import { CheckedView } from "@/features/checked/CheckedView";
import { RecommendationsView } from "@/features/recommendations/RecommendationsView";
import { UnderstoodView } from "@/features/understood/UnderstoodView";

interface Step {
  /** Section id in data/demo_guide.json, for its number, title and caption. */
  section: string;
  /** What the Next button says when this step is the next one (the first step is reached by the request). */
  next: string;
  scene: IllustrationScene;
  alt: string;
  view: () => ReactNode;
}

const STEPS: Step[] = [
  { section: "understood", next: "", scene: "heard", view: () => <UnderstoodView />,
    alt: "A coordinator checks what they understood about a volunteer's interests." },
  { section: "checked", next: "Check the roles", scene: "checked", view: () => <CheckedView />,
    alt: "A volunteer and coordinator check the requirements for a role." },
  { section: "recommendations", next: "Show the best matches", scene: "matches", view: () => <RecommendationsView />,
    alt: "A volunteer and coordinator review role matches." },
  { section: "change", next: "Try a change", scene: "change", view: () => <ChangeView />,
    alt: "A volunteer and coordinator update a plan after circumstances change." },
];

/** How long the "working" checklist stays up. The engine takes milliseconds; this is long enough to see
 *  what it did. Every line's count comes from the run itself. */
const SHOW_WORK_MS = 1200;
const TICK_MS = SHOW_WORK_MS / 4;

/** What the engine just did, ticked off one line at a time, with the real counts from this run. */
function Working() {
  const checks = Object.values(useMeta().labels.checks).map((c) => c.toLowerCase());
  const { heard, interpretation } = useLatestStep().output;
  const roles = useLatestStep().output.story.feasibility.length;
  const matched = useVolunteerStep().output.recommendations.length;
  const [done, setDone] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setDone((d) => Math.min(d + 1, 4)), TICK_MS);
    return () => clearInterval(t);
  }, []);
  const open = interpretation.unknown.length;
  const lines = [
    "Reading the request",
    `Found ${plural(heard.requirements.length, "must-have")} and ${plural(heard.preferences.length, "preference")}`
      + (open ? `; ${open} still to confirm` : ""),
    `Checking ${plural(roles, "role")} on ${checks.slice(0, -1).join(", ")} and ${checks[checks.length - 1]}`,
    `Ranking them: ${matched === 1 ? "1 match" : `${matched} matches`}`,
  ];
  return (
    <ol className="working" role="status" aria-label="The broker is working">
      {lines.map((line, i) => (
        <li key={line} className={i < done ? "done" : i === done ? "now" : "todo"}>
          <span className="working-mark" aria-hidden="true">{i < done ? "✓" : i === done ? <span className="loading-spinner" /> : ""}</span>
          {line}
        </li>
      ))}
    </ol>
  );
}

/** Proof the result was worked out just now from these words: counts and time from the real run. */
function RunProof() {
  const { lastRunMs } = useBroker();
  const checks = Object.values(useMeta().labels.checks).map((c) => c.toLowerCase());
  const out = useLatestStep().output;
  const matched = useVolunteerStep().output.recommendations.length;
  const roles = out.story.feasibility.length;
  const on = `${checks.slice(0, -1).join(", ")} and ${checks[checks.length - 1]}`;
  return (
    <p className="run-proof" role="status">
      <span aria-hidden="true">✓</span> Worked out just now from these words: {plural(roles, "role")} checked
      on {on}; {matched === 1 ? "1 match" : `${matched} matches`}{lastRunMs !== null && <>, in {lastRunMs} ms</>}.
    </p>
  );
}

/** A run this recent was just made for this page (the request page moves here when it lands). */
const FRESH_MS = 3000;

/** True while a run is in flight, and for SHOW_WORK_MS after a fresh one is shown here, so the work
 *  can be seen. Timed from when this page shows it, not from when the run landed, so a slow move from
 *  the request page cannot eat the time. */
function useShowingWork(): boolean {
  const { busy, lastRunAt } = useBroker();
  const fresh = () => lastRunAt !== null && Date.now() - lastRunAt < FRESH_MS;
  const [holding, setHolding] = useState(fresh);
  useEffect(() => {
    if (!fresh()) { setHolding(false); return; }
    setHolding(true);
    const t = setTimeout(() => setHolding(false), SHOW_WORK_MS);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastRunAt]);
  return busy || holding;
}

export function MatchJourney() {
  const working = useShowingWork();
  const sections = useMeta().guide.sections;
  const journey = useJourney();
  // A change already applied means the story has reached its last step: open there.
  const [active, setActive] = useState(changeStep(journey) ? STEPS.length - 1 : 0);
  const heading = useRef<HTMLHeadingElement | null>(null);
  const first = useRef(true);
  const step = STEPS[active];
  const guide = sections.find((s) => s.id === step.section);
  const total = sections.filter((s) => s.number).length;
  const number = guide?.number ?? active + 2;

  useEffect(() => {
    if (first.current) { first.current = false; return; }   // move focus only when the step changes
    heading.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    heading.current?.focus({ preventScroll: true });
  }, [active]);

  const go = (to: number) => setActive(Math.max(0, Math.min(STEPS.length - 1, to)));
  const titleOf = (i: number) => sections.find((s) => s.id === STEPS[i].section)?.title ?? "";
  return (
    <section className="stage" id={step.section} aria-labelledby="stage-title">
      <div className="stage-progress">
        <div className="stage-progress-copy"><span className="eyebrow">Step {number} of {total}</span></div>
        <div className="stage-progress-track" role="progressbar" aria-valuemin={1} aria-valuemax={total}
          aria-valuenow={number} aria-label="Journey progress">
          <span style={{ width: `${(number / total) * 100}%` }} />
        </div>
      </div>
      <header className="stage-head">
        <div>
          <h1 id="stage-title" ref={heading} tabIndex={-1}>{guide?.title}</h1>
          {guide?.caption && <p className="caption">{guide.caption}</p>}
        </div>
        <figure className="stage-art"><CommunityIllustration scene={step.scene} alt={step.alt} /></figure>
      </header>
      {working ? <Working /> : <>{active === 0 && <RunProof />}{step.view()}</>}
      <nav className="stage-controls" aria-label="Journey steps">
        {active === 0
          ? <Link className="btn ghost" href="/input">Back: the request</Link>
          : <button type="button" className="btn ghost" onClick={() => go(active - 1)} disabled={working}>Back: {titleOf(active - 1)}</button>}
        {active < STEPS.length - 1
          ? <button type="button" className="btn primary" onClick={() => go(active + 1)} disabled={working}>Next: {STEPS[active + 1].next}</button>
          : <Link className="btn primary" href="/coordinator">Next: the coordinator&apos;s view</Link>}
      </nav>
    </section>
  );
}
