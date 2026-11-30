"use client";
import { setPolicy } from "@/lib/actions";
import type { PolicyAlternative } from "@/lib/types";
import { More } from "@/components/ui/More";
import { useBroker, useMeta } from "@/state/BrokerProvider";

/** The ranking rule, and what every other rule would have recommended (decision 06). */
export function PolicyPanel({ current, alternative }: { current: string; alternative: PolicyAlternative }) {
  const meta = useMeta();
  const { push, busy } = useBroker();
  return (
    <More label={<>Ranking rule: <strong>{alternative.current.label}</strong></>}>
      <div className="row">
        <label className="label" htmlFor="ctl-policy">Rank by</label>
        <select id="ctl-policy" value={current} disabled={busy} onChange={(e) => void push(setPolicy(e.target.value))}>
          {Object.entries(meta.policies).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
        </select>
      </div>
      {Object.entries(alternative.alternatives).map(([k, a]) => (
        <p key={k}>
          With <strong>{a.label}</strong>:{" "}
          {a.same_as_current ? "the same three, in the same order." : `${a.order.join(", then ") || "nothing"}.`}
        </p>
      ))}
      <p className="hint">{meta.guide.policy_tradeoff}</p>
    </More>
  );
}
