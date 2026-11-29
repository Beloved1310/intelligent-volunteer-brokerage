"use client";
// Concept map versus a language model on held-out text (decision 01). Everything shown is computed by
// the server from stored data; the page only lays it out.
import { useEffect, useState } from "react";
import { getHeldout } from "@/lib/api";
import type { HeldoutComparison, HeldoutMethodRun, HeldoutSummary } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { Card } from "@/components/ui/Card";
import { More } from "@/components/ui/More";

const METHODS = ["concept", "embedding"] as const;
const OUTCOME_TONE: Record<string, string> = {
  recommended: "pass", ranked_lower: "unknown", failed_check: "fail", no_evidence: "nofit",
};
const pct = (x: number | null) => (x === null ? "–" : `${Math.round(x * 100)}%`);

function Summary({ s }: { s: Record<(typeof METHODS)[number], HeldoutSummary> }) {
  const rows: [string, (x: HeldoutSummary) => string][] = [
    ["Relevant roles found (recall)", (x) => `${pct(x.recall)} (${x.proposed_relevant} of ${x.relevant})`],
    ["Proposals that were relevant (precision)", (x) => `${pct(x.precision)} (${x.proposed_relevant} of ${x.proposed})`],
    ["Recommendations that were relevant", (x) => `${pct(x.recommendation_precision)} (${x.recommended} recommended)`],
    ["Wrong proposals stopped by a check", (x) => String(x.failed_check)],
    ["Wrong proposals held back: no evidence of fit", (x) => String(x.no_evidence)],
    ["Wrong proposals still recommended", (x) => String(x.wrong_recommended)],
  ];
  return (
    <div className="scroll">
      <table>
        <thead><tr><th></th>{METHODS.map((m) => <th key={m}>{s[m].label}</th>)}</tr></thead>
        <tbody>{rows.map(([label, f]) => <tr key={label}><th scope="row">{label}</th>{METHODS.map((m) => <td key={m}>{f(s[m])}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

function Run({ title, run }: { title: string; run: HeldoutMethodRun }) {
  return (
    <div>
      <p className="label">{title}</p>
      {run.proposed.length ? (
        <ul className="plain-list">
          {run.proposed.map((p) => (
            <li key={p.title}>
              <strong>{p.title}</strong>{p.similarity !== null && <span className="hint"> · similarity {p.similarity.toFixed(2)}</span>}
              {" "}<Badge label={p.relevant ? "Relevant" : "Not relevant"} tone={p.relevant ? "strong" : "nofit"} />
              <div><Badge label={p.outcome_text} tone={OUTCOME_TONE[p.outcome]} /> <span className="hint">{p.outcome === "no_evidence" ? "" : p.detail}</span></div>
              {p.evidence.length > 0 && <div className="hint">Evidence: {p.evidence.join("; ")}</div>}
              {p.why_wrong && <div className="error inline">Wrongly recommended: {p.why_wrong}.</div>}
            </li>
          ))}
        </ul>
      ) : <p className="muted">Proposed nothing.</p>}
      {run.missed.length > 0 && <p className="hint">Missed: {run.missed.join(", ")}</p>}
    </div>
  );
}

export function ModelsView() {
  const [data, setData] = useState<HeldoutComparison | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { getHeldout().then(setData).catch((e: Error) => setError(e.message)); }, []);
  if (error) return <p className="error" role="alert">{error}</p>;
  if (!data) return <p className="muted loading" role="status">Loading...</p>;
  return (
    <>
      <p className="hint">{data.about}</p>
      <Card title="On held-out text" note={`${data.volunteers} volunteers · ${data.listings} listings · model: ${data.model}`}>
        <Summary s={data.summary} />
      </Card>
      <div className="callout info"><strong>What it shows.</strong> {data.finding}</div>
      <Card title="Each volunteer" note="What each method proposed, and what the rules did with it">
        {data.rows.map((r) => (
          <More key={r.id} label={<>{r.text.slice(0, 90)}… {r.model_only.length > 0 && <Badge label={`model found ${r.model_only.length} more`} tone="strong" />}</>}>
            <p>{r.text}</p>
            <p className="hint">Relevant (answer key): {r.relevant.join(", ")}</p>
            <div className="grid2">
              {METHODS.map((m) => <Run key={m} title={data.summary[m].label} run={r.methods[m]} />)}
            </div>
            {r.model_only.length > 0 && <BulletList items={r.model_only.map((t) => `Found only by the model: ${t}`)} />}
          </More>
        ))}
      </Card>
    </>
  );
}
