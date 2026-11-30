"use client";
import { useState } from "react";
import type { CheckName, FeasibilityStatus, Story } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { More } from "@/components/ui/More";
import { useLatestStep, useMeta } from "@/state/BrokerProvider";
import { ToggleLink } from "@/components/ui/ToggleLink";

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
        <p className="hint">
          Not considered, as they don't offer what was asked for:{" "}
          {story.not_considered.map((n) => n.title).join(", ")}
        </p>
      )}
    </Card>
  );
}

const TONE: Record<FeasibilityStatus, string> = { confirmed: "pass", needs_checking: "unknown", excluded: "fail" };

/** The outcome first, then one line per role naming only what stopped or held it up. */
function Outcome({ story }: { story: Story }) {
  const names = useMeta().labels.checks as Record<string, string>;
  return (
    <>
      <p className="checks-outcome" aria-label="Outcome of the checks">
        {story.checks_outcome.map((o) => (
          <span key={o.status} className={`badge ${TONE[o.status]}`}>{o.count} {o.label}</span>
        ))}
      </p>
      <ul className="role-outcomes">
        {story.checks_outcome.flatMap((o) => o.roles).map((r) => (
          <li key={r.title}>
            <div className="role-outcome-head"><strong>{r.title}</strong><Badge label={r.result} /></div>
            {r.problems.length
              ? r.problems.map((p) => (
                  <p key={p.check} className={`role-outcome-why ${p.status}`}>
                    <span>{names[p.check] ?? p.check}:</span> {p.detail}
                  </p>
                ))
              : <p className="role-outcome-why pass">Every check passed.</p>}
          </li>
        ))}
      </ul>
    </>
  );
}

type CheckResult = Story["feasibility"][number]["checks"][CheckName];

/** One check for one role: its result, and the reason when reasons are shown. */
function CheckCell({ check, reasons }: { check?: CheckResult; reasons: boolean }) {
  if (!check) return <td>–</td>;
  return (
    <td title={check.detail}>
      <Badge label={check.shown} />
      {reasons && <div className="hint">{check.detail}</div>}
    </td>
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
                {order.map((n) => <CheckCell key={n} check={f.checks[n]} reasons={reasons} />)}
                <td><Badge label={f.result} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ToggleLink on={reasons} onToggle={() => setReasons((r) => !r)} labels={["Show reasons", "Hide reasons"]} />
    </Card>
  );
}

/** The outcome first. The full grid and how the roles were found are one click away. */
export function CheckedView() {
  const story = useLatestStep().output.story;
  return (
    <>
      <Outcome story={story} />
      <More label="See every check"><Checks story={story} /></More>
      <More label="How these roles were found"><Considered story={story} /></More>
    </>
  );
}
