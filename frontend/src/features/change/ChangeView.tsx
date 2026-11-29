"use client";
import Link from "next/link";
import { useState, type FormEvent } from "react";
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

const statementOf = (s: PanelStep) => String(s.detail.statement ?? "");

/** The change of circumstances: any statement the volunteer made after their first one. */
export function changeStep(journey: PanelStep[]): PanelStep | undefined {
  const said = journey.filter((s) => s.action === "describe");
  return said.length > 1 ? said[said.length - 1] : undefined;
}

/** Case B is filled in: apply it as it is, or write a different change. The server cleans and checks
 *  the text (brokerage/validation.py); the page only stops an empty box. */
function ChangeForm() {
  const meta = useMeta();
  const { push, busy } = useBroker();
  const [text, setText] = useState(meta.cases.B.statement);
  const [problem, setProblem] = useState("");
  async function submit(e: FormEvent) {
    e.preventDefault();
    const statement = text.trim();
    if (!statement) { setProblem("Write what has changed first."); return; }
    setProblem("");
    await push(describe(statement));
  }
  return (
    <form onSubmit={submit}>
      <label className="label" htmlFor="change-statement">What has changed</label>
      <textarea id="change-statement" rows={2} aria-describedby="change-help" maxLength={meta.vocabulary.max_statement_chars}
        value={text} onChange={(e) => setText(e.target.value)} />
      <p id="change-help" className="field-help">Case B is filled in. Apply it as it is, or write your own change.</p>
      {problem && <p className="error inline" role="alert">{problem}</p>}
      <button type="submit" className="btn primary large" disabled={busy}>Apply this change</button>
    </form>
  );
}

export function ChangeView() {
  const { run, busy } = useBroker();
  const journey = useJourney();
  const applied = changeStep(journey);
  const first = journey.find((s) => s.action === "describe");
  if (!applied) return <ChangeForm />;
  const heardNothing = applied.output.heard.nothing_heard;
  return (
    <>
      <blockquote className="quote">{statementOf(applied)}</blockquote>
      {heardNothing ? <p className="callout warn" role="status">{heardNothing}</p> : <Transition step={applied} />}
      {first && (
        <button className="btn ghost" disabled={busy} onClick={() => void run([describe(statementOf(first))])}>
          Go back to before the change
        </button>
      )}
    </>
  );
}
