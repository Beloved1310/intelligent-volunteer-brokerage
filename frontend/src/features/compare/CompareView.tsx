"use client";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { Card } from "@/components/ui/Card";
import { RankedList } from "@/components/ui/RankedList";
import { useLatestStep } from "@/state/BrokerProvider";

export function CompareView() {
  const b = useLatestStep().baseline;
  return (
    <>
      <div className="grid2">
        <Card title="Keyword search" note="Counts matching words">
          <ol className="ranked">
            {b.keyword_results.map((k) => (
              <li key={k.id} title={k.brokerage}>
                <strong>{k.title}</strong> <Badge label={k.brokerage_label} />
                <div className="hint">matched {k.hits.join(", ")}</div>
              </li>
            ))}
          </ol>
        </Card>
        <Card title="The broker" note="Matches meaning, then checks">
          <RankedList rows={b.brokerage_results.map((r) => ({ key: r.id, title: r.title, status: r.status }))} />
        </Card>
      </div>
      <Card title="What the difference shows">
        <BulletList items={[...b.lessons.relevance_is_not_feasibility, ...b.lessons.keyword_is_not_brokerage]} />
      </Card>
    </>
  );
}
