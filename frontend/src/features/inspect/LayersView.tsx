"use client";
import { useState, type ReactNode } from "react";
import { Card } from "@/components/ui/Card";
import { useLatestStep } from "@/state/BrokerProvider";
import { FieldList } from "@/components/ui/FieldList";

/** What kind of wish or concept something is, in the words the page shows. */
function kindName(kind: string): string {
  if (kind === "format") return "Format";
  if (kind === "audience") return "Who it supports";
  return "Activity";
}

/** The kind of a derived concept, from its label (the layers payload gives derived concepts no kind). */
function conceptKind(label: string): string {
  if (label === "one to one support") return "format";
  if (label === "work with young people" || label === "work with adults") return "audience";
  return "activity";
}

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
  const recordLabels: Record<string, string> = {
    involves: "Activity",
    when_where: "When and where",
    requirement: "Requirement",
  };
  const recordFields = Object.entries(record?.record ?? {}).map(([key, value]) => ({
    label: recordLabels[key] ?? key.replaceAll("_", " "), value,
  }));
  const derivedAttributes = Object.entries(derived?.attributes ?? {}).map(([label, attribute]) => ({
    label, value: `${attribute.value} · from “${attribute.from}”`,
  }));
  const derivedConcepts = Object.entries(derived?.concepts ?? {}).map(([label, phrases]) => ({
    label: kindName(conceptKind(label)),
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
                <li key={p.label}><strong>{kindName(p.kind)}:</strong> {p.label}</li>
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
