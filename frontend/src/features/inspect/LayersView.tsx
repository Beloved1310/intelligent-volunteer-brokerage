"use client";
import type { ReactNode } from "react";
import { BulletList } from "@/components/ui/BulletList";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { useLatestStep } from "@/state/BrokerProvider";

function Layer({ title, children }: { title: string; children: ReactNode }) {
  return <div className="layer"><FieldLabel>{title}</FieldLabel>{children}</div>;
}

/** The four evidence layers, kept apart: said, interpreted, record says, derived. */
export function LayersView() {
  const L = useLatestStep().output.layers;
  return (
    <div className="layers">
      <Layer title={L.labels.said}><BulletList items={L.said.statements} /></Layer>
      <Layer title={L.labels.interpreted}>
        <BulletList items={[...L.interpreted.hard.map((h) => `${h.label}: ${h.text} (${h.kind})`), ...L.interpreted.preferences.map((x) => `${x.label} (${x.kind})`)]} />
      </Layer>
      <Layer title={L.labels.record}>
        {L.record.map((r) => <p key={r.title}><strong>{r.title}</strong><br /><span className="hint">{Object.values(r.record).join(" · ")}</span></p>)}
      </Layer>
      <Layer title={L.labels.derived}>
        {L.derived.map((d) => {
          const parts = [
            ...Object.entries(d.attributes).map(([k, a]) => `${k} = ${a.value} (from "${a.from}")`),
            ...Object.entries(d.concepts).map(([k, v]) => `${k} (from "${v[0]}")`),
          ];
          return <p key={d.title}><strong>{d.title}</strong><br /><span className="hint">{parts.join("; ") || "nothing derived"}</span></p>;
        })}
      </Layer>
    </div>
  );
}
