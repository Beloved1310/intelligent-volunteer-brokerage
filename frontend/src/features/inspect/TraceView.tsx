"use client";
import type { ReactNode } from "react";
import type { Trace } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { useLatestStep } from "@/state/BrokerProvider";
import { SimpleTable } from "./SimpleTable";

const q = (s: string) => (s ? <q>{s}</q> : "–");
const joined = (xs: string[]) => xs.join(", ") || "–";

const STAGES: { name: string; about: string; body: (t: Trace) => ReactNode }[] = [
  { name: "Input", about: "what the volunteer said", body: (t) => <BulletList items={t.input} /> },
  {
    name: "Interpretation", about: "what the broker understood, with the words behind it",
    body: (t) => <SimpleTable head={["Need", "Interpreted as", "Kind", "Volunteer's words"]} rows={[
      ...t.interpretation.hard.map((f) => [f.label, f.text, f.kind, q(f.quote)]),
      ...t.interpretation.preferences.map((p) => [p.label, `weight ${p.weight}`, p.kind, q(p.quote)]),
    ]} />,
  },
  {
    name: "Retrieval", about: "which roles were considered, and why (proposes; never decides)",
    body: (t) => <SimpleTable head={["Opportunity", "Considered?", "Why", "Concepts derived from the record"]} rows={t.retrieval.map((r) => [
      r.title, r.candidate ? "yes" : "no", r.reason,
      Object.entries(r.derived_concepts).map(([k, v]) => `${k} ("${v[0]}")`).join("; ") || "–",
    ])} />,
  },
  {
    name: "Feasibility", about: "hard checks: PASS / FAIL / UNKNOWN",
    body: (t) => <SimpleTable head={["Opportunity", "Checks", "Result"]} rows={t.feasibility.map((f) => [
      f.title,
      <div key="c">{f.checks.map((c) => <div key={c.check}><Badge label={c.status.toUpperCase()} /> {c.check}: {c.detail}</div>)}</div>,
      <Badge key="r" label={f.status} />,
    ])} />,
  },
  {
    name: "Fit", about: "preference fit, separate from feasibility",
    body: (t) => <SimpleTable head={["Opportunity", "Relevance", "Score", "Supported", "Not supported", "Conflicts", "Match level"]} rows={t.fit.map((p) => [
      p.title, p.relevance, p.score.toFixed(2), joined(p.supported), joined(p.unsupported), joined(p.conflicts), p.match_level,
    ])} />,
  },
  {
    name: "Uncertainty", about: "missing facts and assumptions",
    body: (t) => t.uncertainty.length ? t.uncertainty.map((u) => (
      <div key={u.title}>
        <FieldLabel>{u.title}</FieldLabel>
        <SimpleTable head={["Kind", "Who can resolve it", "What", "Blocks referral"]} rows={u.items.map((i) => [
          i.kind.replace("_", " "), i.side === "listing" ? "organisation" : "volunteer", i.detail, i.blocks_referral ? "yes" : "no",
        ])} />
      </div>
    )) : <p className="muted">Nothing uncertain.</p>,
  },
  {
    name: "Ranking", about: "explicit policy, then tie-breaks",
    body: (t) => <>
      <p>{t.ranking.policy_label}: {t.ranking.policy_description}</p>
      <p className="hint">Tie-breaks in order: {t.ranking.tie_breaks.join(" → ")}. Distance is not a tie-break, so an online role gets no advantage from having no distance.</p>
      <SimpleTable head={["#", "Opportunity", "Score", "Why here"]} rows={t.ranking.order.map((o) => [o.rank, o.title, o.score.toFixed(2), o.reason])} />
    </>,
  },
  { name: "Explanation", about: "evidence-based reasons", body: (t) => <BulletList items={t.explanation.map((x) => `${x.title}: ${x.headline}`)} /> },
  { name: "Decision support", about: "what must happen before referral", body: (t) => <BulletList items={t.decision_support.map((d) => `${d.title}: ${d.verdict}`)} /> },
];

export function TraceView() {
  const trace = useLatestStep().output.trace;
  return (
    <>
      {STAGES.map((s, i) => (
        <details key={s.name} className="more-detail" open={i === 0}>
          <summary><strong>{s.name}</strong> <span className="hint">{s.about}</span></summary>
          {s.body(trace)}
        </details>
      ))}
    </>
  );
}
