"use client";

import { useEffect, useMemo, useState } from "react";
import { getHeldout } from "@/lib/api";
import type { HeldoutComparison, HeldoutMethodRun, HeldoutSummary } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";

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
  const concept = summary.concept;
  const model = summary.embedding;
  const getCount = (item: HeldoutSummary) => {
    if (field === "recall") return `${item.proposed_relevant} of ${item.relevant} relevant roles found`;
    if (field === "precision") return `${item.proposed_relevant} of ${item.proposed} suggestions were relevant`;
    return `${item.recommended - item.wrong_recommended} of ${item.recommended} recommendations matched`;
  };
  const getValue = (item: HeldoutSummary) => item[field] === null ? 0 : Math.round((item[field] ?? 0) * 100);
  return (
    <section className="model-metric" aria-label={label}>
      <div className="model-metric-heading">
        <h3>{label}</h3>
      </div>
      <p className="model-metric-help">{help}</p>
      <div className="model-metric-pair">
        <div className="model-metric-row">
          <span>Concept map</span><div className="model-meter"><i className="concept-meter" style={{ width: `${getValue(concept)}%` }} /></div><strong>{pct(concept[field])}</strong>
          <small>{getCount(concept)}</small>
        </div>
        <div className="model-metric-row">
          <span>Sentence model</span><div className="model-meter"><i className="embedding-meter" style={{ width: `${getValue(model)}%` }} /></div><strong>{pct(model[field])}</strong>
          <small>{getCount(model)}</small>
        </div>
      </div>
    </section>
  );
}

function MethodRun({
  method,
  run,
}: {
  method: Method;
  run: HeldoutMethodRun;
}) {
  const title = method === "concept" ? "Concept map" : "Sentence model";
  const description = method === "concept" ? "Hand-written phrases" : "Finds similar wording";
  return (
    <section className={`model-method ${method}`} aria-label={title}>
      <header className="model-method-head">
        <div><h3>{title}</h3><p>{description}</p></div>
        <span className="model-count">{run.proposed.length} suggested</span>
      </header>
      {run.proposed.length ? (
        <ul className="model-proposals">
          {run.proposed.map((proposal) => (
            <li key={proposal.title}>
              <div className="model-proposal-title">
                <strong>{proposal.title}</strong>
                <Badge label={proposal.relevant ? "Activity match" : "No activity match"} tone={proposal.relevant ? "strong" : "nofit"} />
              </div>
              <p className="model-outcome">
                <Badge label={proposal.outcome_text} tone={outcomeTone[proposal.outcome]} />
              </p>
              {proposal.detail && <p className="model-detail">{proposal.detail}</p>}
              {proposal.evidence.length > 0 && <p className="model-evidence"><span>Evidence</span> {proposal.evidence.join("; ")}</p>}
              {proposal.why_wrong && <p className="model-warning">Recommended by mistake: {proposal.why_wrong}</p>}
              {proposal.similarity !== null && <p className="model-score">Similarity: {proposal.similarity.toFixed(2)}</p>}
            </li>
          ))}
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
  const extraFound = data.rows.reduce((total, item) => total + item.model_only.length, 0);
  const heldBack = summary.embedding.no_evidence;
  const wrong = METHODS.reduce((total, method) => total + summary[method].wrong_recommended, 0);
  const previous = () => setSelected((index) => Math.max(0, index - 1));
  const next = () => setSelected((index) => Math.min(data.rows.length - 1, index + 1));

  return (
    <div className="models-page">
      <p className="models-intro">Choose a statement to compare suggestions and see how shared checks change the result.</p>
      <details className="models-method-note">
        <summary>How the test works</summary>
        <p>The test uses {data.volunteers} volunteer statements and {data.listings} role listings. They are stored apart from the sample records and use wording not listed in the concept map. Relevance means an activity match. The sentence model returns its closest {data.top_k} roles.</p>
        <p className="hint">Model: {data.model}</p>
      </details>

      <div className="models-flow" aria-label="How suggestions are reviewed">
        <div><span>1</span><strong>Find roles</strong><p>Two methods suggest possible roles.</p></div>
        <div><span>2</span><strong>Check the evidence</strong><p>The same rules assess every suggestion.</p></div>
        <div><span>3</span><strong>Review the result</strong><p>A coordinator decides what happens next.</p></div>
      </div>

      <Card title="Comparison at a glance" note={`${data.volunteers} statements · ${data.listings} role listings`}>
        <div className="model-metrics">
          <Metric label="Coverage" help="How many relevant roles each method found." summary={summary} field="recall" />
          <Metric label="Useful suggestions" help="How many suggested roles were relevant." summary={summary} field="precision" />
          <Metric label="Relevant after checks" help="How many recommended roles were relevant." summary={summary} field="recommendation_precision" />
        </div>
        <p className="model-legend"><span><i className="legend-concept" /> Concept map</span><span><i className="legend-embedding" /> Sentence model</span></p>
      </Card>

      <div className="models-finding">
        <strong>What the results show</strong>
        <p>The sentence model found {extraFound} relevant roles the concept map missed. Shared rules held back {heldBack} suggestions without evidence of fit. {wrong} unsuitable {wrong === 1 ? "role was" : "roles were"} still recommended. Explore an example below to see why.</p>
      </div>

      <Card title="Explore one volunteer statement" note={`Example ${selected + 1} of ${data.rows.length}`}>
        <label className="model-select-label" htmlFor="model-example">Choose a statement</label>
        <select id="model-example" className="model-select" value={row.id} onChange={(event) => {
          const index = data.rows.findIndex((item) => item.id === event.target.value);
          if (index >= 0) setSelected(index);
        }}>
          {data.rows.map((item, index) => <option key={item.id} value={item.id}>Statement {index + 1}: {shortText(item.text)}</option>)}
        </select>

        <blockquote className="model-statement">“{row.text}”</blockquote>
        <p className="model-answer"><strong>Activity matches used for comparison:</strong> {row.relevant.length ? row.relevant.join(", ") : "None"}</p>

        <div className="model-run-grid">
          {METHODS.map((method) => <MethodRun key={method} method={method} run={row.methods[method]} />)}
        </div>
        {row.model_only.length > 0 && <p className="model-only"><strong>Found only by the sentence model:</strong> {row.model_only.join(", ")}</p>}

        <nav className="model-example-nav" aria-label="Browse volunteer statements">
          <button type="button" className="btn" onClick={previous} disabled={selected === 0}>Previous statement</button>
          <span>{selected + 1} / {data.rows.length}</span>
          <button type="button" className="btn" onClick={next} disabled={selected === data.rows.length - 1}>Next statement</button>
        </nav>
      </Card>
    </div>
  );
}
