"use client";
import Link from "next/link";
import { describe } from "@/lib/actions";
import type { PanelStep, RankedRow } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { Card } from "@/components/ui/Card";
import { More } from "@/components/ui/More";
import { useBroker, useJourney, useMeta } from "@/state/BrokerProvider";

function Ranked({ rows }: { rows: RankedRow[] }) {
  if (!rows.length) return <p className="muted">No matches.</p>;
  return <ol className="ranked">{rows.map((r) => <li key={r.title}><strong>{r.title}</strong> <Badge label={r.status} /></li>)}</ol>;
}

function Transition({ step }: { step: PanelStep }) {
  const t = step.transition, story = step.output.story;
  if (!t) return null;
  const flipped = (step.changes?.roles ?? []).filter((r) => r.checks_flipped.length).map((r) =>
    `${r.title}: ${r.checks_flipped.map((f) => `${f.check} was ${f.before}, now ${f.after}`).join(", ")}`);
  // List unresolved checks for each role.
  const incomplete = story.reasoning.filter((r) => r.unknowns.length).map((r) => `${r.title}: ${r.unknowns.join(" ")}`);
  // These are already complete coordinator instructions.
  return (
    <>
      <div className="before-after">
        <Card title="Before"><Ranked rows={t.previous} /></Card>
        <Card title="After" className="after"><Ranked rows={t.now} /></Card>
      </div>
      <Card title="Why it changed"><BulletList items={t.why} /></Card>
      <More label="More details">
        <p className="label">Checks that flipped</p><BulletList items={flipped} />
        <p className="label">Still unknown</p><BulletList items={incomplete} empty="Nothing." />
        <p className="hint">What to confirm, and who to ask, is under <Link href="/coordinator">For coordinators</Link>.</p>
      </More>
    </>
  );
}

export function ChangeView() {
  const meta = useMeta();
  const { push, run, busy } = useBroker();
  const journey = useJourney();
  const caseB = meta.cases.B.statement;
  const applied = journey.find((s) => s.action === "describe" && s.detail.statement === caseB);
  return (
    <>
      <blockquote className="quote">{caseB}</blockquote>
      {applied ? (
        <>
          <Transition step={applied} />
          <button className="btn ghost" disabled={busy} onClick={() => void run([describe(meta.cases.A.statement)])}>Go back to Case A</button>
        </>
      ) : (
        <button className="btn primary large" disabled={busy} onClick={() => void push(describe(caseB))}>Apply this change</button>
      )}
    </>
  );
}
