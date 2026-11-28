"use client";
import { useState } from "react";
import type { CheckName, Story } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { useLatestStep } from "@/state/BrokerProvider";

const CHECKS: [CheckName, string][] = [["availability", "Time"], ["mode", "Mode"], ["distance", "Distance"], ["eligibility", "Eligibility"]];

function Considered({ story }: { story: Story }) {
  return (
    <Card title="Why these roles came up" note="Your words, matched to the role's words">
      <ul className="plain-list">
        {story.considered.map((c) => (
          <li key={c.title}>
            <strong>{c.title}</strong>
            {c.because.map((b, i) => (
              <div key={i} className="match-line">
                <span className="said">{b.from_words ? `“${b.you_said}”` : b.need}</span>
                <span aria-hidden className="arrow">↔</span>
                <span className="says">“{b.listing_says}”</span>
                <span className="hint">{b.need}</span>
              </div>
            ))}
          </li>
        ))}
      </ul>
      {story.not_considered.length > 0 && (
        <p className="hint">Skipped, nothing asked for: {story.not_considered.map((n) => n.title).join(", ")}</p>
      )}
    </Card>
  );
}

function Checks({ story }: { story: Story }) {
  const [reasons, setReasons] = useState(false);
  return (
    <Card title="The four checks" note="Every role, same checks">
      <div className="scroll">
        <table className="checks">
          <thead><tr><th>Role</th>{CHECKS.map(([k, l]) => <th key={k}>{l}</th>)}<th>Result</th></tr></thead>
          <tbody>
            {story.feasibility.map((f) => (
              <tr key={f.title}>
                <td><strong>{f.title}</strong><div><Badge label={f.fit} /></div></td>
                {CHECKS.map(([n]) => {
                  const c = f.checks[n];
                  return <td key={n} title={c?.detail}>{c ? <><Badge label={c.shown} />{reasons && <div className="hint">{c.detail}</div>}</> : "–"}</td>;
                })}
                <td><Badge label={f.result} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <button className="link" onClick={() => setReasons((r) => !r)}>{reasons ? "Hide reasons" : "Show reasons"}</button>
    </Card>
  );
}

export function CheckedView() {
  const story = useLatestStep().output.story;
  return <><Considered story={story} /><Checks story={story} /></>;
}
