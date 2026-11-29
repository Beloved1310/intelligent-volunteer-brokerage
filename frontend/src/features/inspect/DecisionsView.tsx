"use client";
import { BulletList } from "@/components/ui/BulletList";
import { FieldLabel } from "@/components/ui/FieldLabel";
import { useLatestStep, useMeta } from "@/state/BrokerProvider";

export function DecisionsView() {
  const decisions = useMeta().guide.design_decisions;
  const examples = useLatestStep().output.design_examples;
  return (
    <>
      {decisions.map((d) => (
        <details key={d.id} className="more-detail" open>
          <summary><strong>{d.title}</strong></summary>
          <p>{d.rule}</p>
          <FieldLabel>In this run</FieldLabel>
          <BulletList items={examples[d.id]} />
          <p className="hint">Core decision: {d.refs.join(", ")}</p>
        </details>
      ))}
    </>
  );
}
