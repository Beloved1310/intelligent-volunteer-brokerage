"use client";
import { useState, type ReactNode } from "react";
import { Card } from "@/components/ui/Card";
import { useLatestStep } from "@/state/BrokerProvider";

function Layer({ title, children }: { title: string; children: ReactNode }) {
  return <div className="layer"><p className="label">{title}</p>{children}</div>;
}

/** The four evidence layers, kept apart: what was said and how it was read, then what one role's record
 *  says and what was derived from it. One role at a time, chosen from the list. */
export function LayersView() {
  const L = useLatestStep().output.layers;
  const [title, setTitle] = useState(L.record[0]?.title ?? "");
  const record = L.record.find((r) => r.title === title);
  const derived = L.derived.find((d) => d.title === title);
  const derivedLines = derived ? [
    ...Object.entries(derived.attributes).map(([k, a]) => `${k}: ${a.value}, from “${a.from}”`),
    ...Object.entries(derived.concepts).map(([k, v]) => `${k}, from “${v[0]}”`),
  ] : [];
  return (
    <>
      <Card title="The volunteer">
        <div className="layer-pair">
          <Layer title={L.labels.said}>{L.said.statements.map((s) => <blockquote key={s} className="quote">{s}</blockquote>)}</Layer>
          <Layer title={L.labels.interpreted}>
            <ul className="plain-list">
              {L.interpreted.hard.map((h) => <li key={h.label}><strong>{h.label}:</strong> {h.text}</li>)}
              {L.interpreted.preferences.map((p) => <li key={p.label}>{p.label}</li>)}
            </ul>
          </Layer>
        </div>
      </Card>
      <Card title="One role">
        <label className="label" htmlFor="layer-role">Choose a role</label>
        <select id="layer-role" value={title} onChange={(e) => setTitle(e.target.value)}>
          {L.record.map((r) => <option key={r.title}>{r.title}</option>)}
        </select>
        <div className="layer-pair">
          <Layer title={L.labels.record}>
            <ul className="plain-list">{Object.entries(record?.record ?? {}).map(([k, v]) => <li key={k}>{v}</li>)}</ul>
          </Layer>
          <Layer title={L.labels.derived}>
            <ul className="plain-list">{derivedLines.length ? derivedLines.map((d) => <li key={d}>{d}</li>) : <li>Nothing derived.</li>}</ul>
          </Layer>
        </div>
      </Card>
    </>
  );
}
