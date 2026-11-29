"use client";
import { useState } from "react";
import type { CheckName, Story } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { useLatestStep, useMeta } from "@/state/BrokerProvider";

function Considered({ story }: { story: Story }) {
  return (
    <Card title="Why these roles matched" note="Phrases from both sides">
      <ul className="plain-list">
        {story.considered.map((c) => (
          <li key={c.title}>
            <strong>{c.title}</strong>
            {c.because.map((b) => (
              <div key={b.need} className="match-line">
                <span className="said">{b.from_words ? `“${b.you_said}”` : b.need}</span>
                <span className="arrow">matches</span>
                <span className="says">“{b.listing_says}”</span>
                <span className="hint">{b.need}</span>
              </div>
            ))}
          </li>
        ))}
      </ul>
      {story.not_considered.length > 0 && (
        <p className="hint">Not considered because they did not match a stated preference: {story.not_considered.map((n) => n.title).join(", ")}</p>
      )}
    </Card>
  );
}

function Checks({ story }: { story: Story }) {
  const [reasons, setReasons] = useState(false);
  const names = useMeta().labels.checks;
  const order = Object.keys(names) as CheckName[];
  return (
    <Card title="Practical checks" note="Same checks for every role">
      <div className="scroll">
        <table className="checks">
          <thead><tr><th>Role</th>{order.map((k) => <th key={k}>{names[k]}</th>)}<th>Result</th></tr></thead>
          <tbody>
            {story.feasibility.map((f) => (
              <tr key={f.title}>
                <td><strong>{f.title}</strong><div><Badge label={f.fit} /></div></td>
                {order.map((n) => {
                  const c = f.checks[n];
                  return <td key={n} title={c?.detail}>{c ? <><Badge label={c.shown} />{reasons && <div className="hint">{c.detail}</div>}</> : "–"}</td>;
                })}
                <td><Badge label={f.result} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <button type="button" className="link" aria-pressed={reasons} onClick={() => setReasons((r) => !r)}>{reasons ? "Hide reasons" : "Show reasons"}</button>
    </Card>
  );
}

export function CheckedView() {
  const story = useLatestStep().output.story;
  return <><Considered story={story} /><Checks story={story} /></>;
}
