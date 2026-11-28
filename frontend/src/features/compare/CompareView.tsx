"use client";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { Card } from "@/components/ui/Card";
import { useLatestStep } from "@/state/BrokerProvider";

const VERDICT: Record<string, [string, string]> = {
  relevant_but_infeasible: ["Excluded", "fail"],
  not_relevant: ["Not relevant", "nofit"],
  relevant_but_uncertain: ["Needs confirmation", "unknown"],
};

export function CompareView() {
  const b = useLatestStep().baseline;
  return (
    <>
      <div className="grid2">
        <Card title="Keyword search" note="Counts matching words">
          <ol className="ranked">
            {b.keyword_results.map((k) => {
              const [label, tone] = VERDICT[k.brokerage_match_level] ?? ["Confirmed", "pass"];
              return <li key={k.id}><strong>{k.title}</strong> <Badge label={label} tone={tone} /><div className="hint">matched {k.hits.join(", ")}</div></li>;
            })}
          </ol>
        </Card>
        <Card title="The broker" note="Matches meaning, then checks">
          <ol className="ranked">{b.brokerage_results.map((r) => <li key={r.id}><strong>{r.title}</strong> <Badge label={r.status} /></li>)}</ol>
        </Card>
      </div>
      <Card title="What the difference shows">
        <BulletList items={[...b.lessons.relevance_is_not_feasibility, ...b.lessons.keyword_is_not_brokerage]} />
      </Card>
    </>
  );
}
