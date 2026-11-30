"use client";
import { useState } from "react";
import type { CheckName, Story } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { More } from "@/components/ui/More";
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
        <p className="hint">Not considered, as they don't offer what was asked for: {story.not_considered.map((n) => n.title).join(", ")}</p>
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

/** The checks first: they decide what is possible. How the roles were found is one click away. */
export function CheckedView() {
  const story = useLatestStep().output.story;
  return (
    <>
      <Checks story={story} />
      <More label="How these roles were found"><Considered story={story} /></More>
    </>
  );
}
