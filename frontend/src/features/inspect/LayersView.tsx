"use client";
import { useState, type ReactNode } from "react";
import { Card } from "@/components/ui/Card";
import { useLatestStep, useMeta } from "@/state/BrokerProvider";
import { FieldList } from "@/components/ui/FieldList";

function Layer({ title, children }: { title: string; children: ReactNode }) {
  return <div className="layer"><p className="label">{title}</p>{children}</div>;
}

/** The four evidence layers, kept apart: what was said and how it was read, then what one role's record
 *  says and what was derived from it. One role at a time, chosen from the list. Every kind and field name
 *  comes from the server (meta.labels); the page only looks them up. */
export function LayersView() {
  const L = useLatestStep().output.layers;
  const { concept_kinds: kindName, record_fields: fieldName } = useMeta().labels;
  const [title, setTitle] = useState(L.record[0]?.title ?? "");
  const record = L.record.find((r) => r.title === title);
  const derived = L.derived.find((d) => d.title === title);
  const recordFields = Object.entries(record?.record ?? {}).map(([key, value]) => ({
    label: fieldName[key] ?? key, value,
  }));
  const derivedAttributes = Object.entries(derived?.attributes ?? {}).map(([label, attribute]) => ({
    label, value: `${attribute.value} · from “${attribute.from}”`,
  }));
  const derivedConcepts = Object.entries(derived?.concepts ?? {}).map(([label, phrases]) => ({
    label: kindName[derived!.concept_kinds[label]],
    value: `${label} · from “${phrases[0]}”`,
  }));
  const derivedFields = [...derivedAttributes, ...derivedConcepts];
  return (
    <>
      <Card title="The volunteer">
        <div className="layer-pair">
          <Layer title={L.labels.said}>
            {L.said.statements.map((s) => <blockquote key={s} className="quote">{s}</blockquote>)}
          </Layer>
          <Layer title={L.labels.interpreted}>
            <ul className="plain-list">
              {L.interpreted.hard.map((h) => <li key={h.label}><strong>{h.label}:</strong> {h.text}</li>)}
              {L.interpreted.preferences.map((p) => (
                <li key={p.label}><strong>{kindName[p.concept_kind]}:</strong> {p.label}</li>
              ))}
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
            <FieldList fields={recordFields} />
          </Layer>
          <Layer title={L.labels.derived}>
            {derivedFields.length ? <FieldList fields={derivedFields} /> : <p className="hint">Nothing derived.</p>}
          </Layer>
        </div>
      </Card>
    </>
  );
}
