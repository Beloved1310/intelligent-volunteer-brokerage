"use client";

import { useEffect, useMemo, useState } from "react";
import { getHeldout } from "@/lib/api";
import type { HeldoutComparison, HeldoutMethodRun, HeldoutProposal, HeldoutSummary } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { More } from "@/components/ui/More";

const METHODS = ["concept", "embedding"] as const;
type Method = (typeof METHODS)[number];

const pct = (value: number | null) => value === null ? "—" : `${Math.round(value * 100)}%`;
const shortText = (text: string) => text.length > 76 ? `${text.slice(0, 76).trimEnd()}…` : text;
const outcomeTone: Record<string, string> = {
  recommended: "pass",
  ranked_lower: "unknown",
  failed_check: "fail",
  no_evidence: "nofit",
};

/** One method's bar in a metric: its name, the bar, and the figure. */
function MeterRow({ method, label, width, value }: { method: Method; label: string; width: number; value: string }) {
  return (
    <>
      <span>{label}</span>
      <div className="model-meter"><i className={`${method}-meter`} style={{ width: `${width}%` }} /></div>
      <strong>{value}</strong>
    </>
  );
}

function Metric({
  label,
  help,
  summary,
  field,
}: {
  label: string;
  help: string;
  summary: Record<Method, HeldoutSummary>;
  field: "recall" | "precision" | "recommendation_precision";
}) {
  const getValue = (item: HeldoutSummary) => item[field] === null ? 0 : Math.round((item[field] ?? 0) * 100);
  return (
    <section className="model-metric" aria-label={label}>
      <div className="model-metric-heading">
        <h3>{label}</h3>
      </div>
      <p className="model-metric-help">{help}</p>
      <div className="model-metric-pair">
        {METHODS.map((m) => (
          <div className="model-metric-row" key={m}>
            <MeterRow method={m} label={summary[m].label} width={getValue(summary[m])} value={pct(summary[m][field])} />
          </div>
        ))}
      </div>
    </section>
  );
}

/** One role a method suggested, and what the rules did with it. */
function Proposal({ proposal: p }: { proposal: HeldoutProposal }) {
  return (
    <li>
      <div className="model-proposal-title">
        <strong>{p.title}</strong>
        <Badge label={p.relevant ? "Activity match" : "No activity match"} tone={p.relevant ? "strong" : "nofit"} />
      </div>
      <p className="model-outcome">
        <Badge label={p.outcome_text} tone={outcomeTone[p.outcome]} />
      </p>
      {p.detail && <p className="model-detail">{p.detail}</p>}
      {p.evidence.length > 0 && <p className="model-evidence"><span>Evidence</span> {p.evidence.join("; ")}</p>}
      {p.why_wrong && <p className="model-warning">Recommended by mistake: {p.why_wrong}</p>}
      {p.similarity !== null && <p className="model-score">Similarity: {p.similarity.toFixed(2)}</p>}
    </li>
  );
}

function MethodRun({
  method,
  run,
  names,
}: {
  method: Method;
  run: HeldoutMethodRun;
  names: HeldoutSummary;
}) {
  const { label: title, description } = names;
  return (
    <section className={`model-method ${method}`} aria-label={title}>
      <header className="model-method-head">
        <div><h3>{title}</h3><p>{description}</p></div>
        <span className="model-count">{run.proposed.length} suggested</span>
      </header>
      {run.proposed.length ? (
        <ul className="model-proposals">
          {run.proposed.map((proposal) => <Proposal key={proposal.title} proposal={proposal} />)}
        </ul>
      ) : <p className="model-empty">No roles suggested for this statement.</p>}
      {run.missed.length > 0 && (
        <div className="model-missed"><strong>Relevant roles missed</strong><p>{run.missed.join(", ")}</p></div>
      )}
    </section>
  );
}

export function ModelsView() {
  const [data, setData] = useState<HeldoutComparison | null>(null);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(0);

  useEffect(() => {
    getHeldout().then(setData).catch((e: Error) => setError(e.message));
  }, []);

  const row = useMemo(() => data?.rows[selected], [data, selected]);
  if (error) return <p className="error" role="alert">{error}</p>;
  if (!data || !row) return <p className="muted loading" role="status">Loading comparison...</p>;

  const summary = data.summary;
  const previous = () => setSelected((index) => Math.max(0, index - 1));
  const next = () => setSelected((index) => Math.min(data.rows.length - 1, index + 1));

  return (
    <div className="models-page">
      <div className="models-finding">
        <strong>What the results show</strong>
        <p>{data.finding}</p>
      </div>
      <Card title="Comparison at a glance" note={`${data.volunteers} statements · ${data.listings} role listings`}>
        <div className="model-metrics">
          <Metric label="Coverage" help="How many relevant roles each method found." summary={summary} field="recall" />
          <Metric label="Useful suggestions" help="How many suggested roles were relevant."
            summary={summary} field="precision" />
          <Metric label="Relevant after checks" help="How many recommended roles were relevant."
            summary={summary} field="recommendation_precision" />
        </div>
        <p className="model-legend">
          {METHODS.map((m) => <span key={m}><i className={`legend-${m}`} /> {summary[m].label}</span>)}
        </p>
      </Card>
      {/* Who wrote what: visible, because a panellist will ask. A warning if the key is unreviewed. */}
      <p className={data.provenance.reviewed ? "hint" : "callout warn"} role="note" title={data.provenance.limitation}>
        <strong>Who wrote what:</strong> {data.provenance.short}
      </p>
      <details className="models-method-note">
        <summary>How the test works</summary>
        <p>
          The test uses {data.volunteers} volunteer statements and {data.listings} role listings. They are stored
          apart from the sample records and use wording not listed in the concept map. Relevance means an activity
          match. The {summary.embedding.label.toLowerCase()} returns its closest {data.top_k} roles.
        </p>
        <p className="hint">Model: {data.model}</p>
      </details>

      <More label="Explore one statement: what each method suggested">
      <Card title="Explore one volunteer statement" note={`Example ${selected + 1} of ${data.rows.length}`}>
        <label className="model-select-label" htmlFor="model-example">Choose a statement</label>
        <select id="model-example" className="model-select" value={row.id} onChange={(event) => {
          const index = data.rows.findIndex((item) => item.id === event.target.value);
          if (index >= 0) setSelected(index);
        }}>
          {data.rows.map((item, index) => (
            <option key={item.id} value={item.id}>Statement {index + 1}: {shortText(item.text)}</option>
          ))}
        </select>

        <blockquote className="model-statement">“{row.text}”</blockquote>
        <p className="model-answer">
          <strong>Activity matches used for comparison:</strong>{" "}
          {row.relevant.length ? row.relevant.join(", ") : "None"}
        </p>

        <div className="model-run-grid">
          {METHODS.map((method) => (
            <MethodRun key={method} method={method} run={row.methods[method]} names={summary[method]} />
          ))}
        </div>
        {row.model_only.length > 0 && (
          <p className="model-only">
            <strong>Found only by the {summary.embedding.label.toLowerCase()}:</strong> {row.model_only.join(", ")}
          </p>
        )}

        <nav className="model-example-nav" aria-label="Browse volunteer statements">
          <button type="button" className="btn" onClick={previous} disabled={selected === 0}>Previous statement</button>
          <span>{selected + 1} / {data.rows.length}</span>
          <button type="button" className="btn" onClick={next} disabled={selected === data.rows.length - 1}>
            Next statement
          </button>
        </nav>
      </Card>
      </More>
    </div>
  );
}
