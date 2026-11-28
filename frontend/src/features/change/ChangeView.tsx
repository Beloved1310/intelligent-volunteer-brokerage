"use client";
import { describe } from "@/lib/actions";
import type { PanelStep, RankedRow } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { Card } from "@/components/ui/Card";
import { More } from "@/components/ui/More";
import { useBroker, useJourney, useMeta } from "@/state/BrokerProvider";

function Ranked({ rows }: { rows: RankedRow[] }) {
  if (!rows.length) return <p className="muted">No match.</p>;
  return <ol className="ranked">{rows.map((r) => <li key={r.title}><strong>{r.title}</strong> <Badge label={r.status} /></li>)}</ol>;
}

function Transition({ step }: { step: PanelStep }) {
  const t = step.transition, story = step.output.story;
  if (!t) return null;
  const flipped = (step.changes?.roles ?? []).filter((r) => r.checks_flipped.length).map((r) =>
    `${r.title}: ${r.checks_flipped.map((f) => `${f.check} ${f.before} → ${f.after}`).join(", ")}`);
  const incomplete = story.feasibility.filter((f) => f.result === "Needs confirmation").map((f) =>
    `${f.title}: ${Object.values(f.checks).filter((c) => c?.status === "UNKNOWN").map((c) => c!.detail).join(" ")}`);
  const next = story.recommendations.flatMap((r) => [
    ...r.check_with_organisation.map((x) => `${r.title}: ask the organisation ${x}`),
    ...r.ask_the_volunteer.map((x) => `${r.title}: ask the volunteer ${x}`),
  ]);
  return (
    <>
      <div className="before-after">
        <Card title="Before"><Ranked rows={t.previous} /></Card>
        <span className="ba-arrow" aria-hidden>→</span>
        <Card title="After" className="after"><Ranked rows={t.now} /></Card>
      </div>
      <Card title="Why it changed"><BulletList items={t.why} /></Card>
      <More label="More detail">
        <p className="label">Checks that flipped</p><BulletList items={flipped} />
        <p className="label">Still unknown</p><BulletList items={incomplete} />
        <p className="label">Coordinator&apos;s next steps</p><BulletList items={next} />
      </More>
    </>
  );
}

export function ChangeView() {
  const meta = useMeta();
  const { push, startCaseA, busy } = useBroker();
  const journey = useJourney();
  const caseB = meta.cases.B.statement;
  const applied = journey.find((s) => s.action === "describe" && s.detail.statement === caseB);
  return (
    <>
      <blockquote className="quote">{caseB}</blockquote>
      {applied ? (
        <>
          <Transition step={applied} />
          <button className="btn ghost" disabled={busy} onClick={() => void startCaseA()}>Go back to Case A</button>
        </>
      ) : (
        <button className="btn primary large" disabled={busy} onClick={() => void push(describe(caseB))}>Apply this change</button>
      )}
    </>
  );
}
