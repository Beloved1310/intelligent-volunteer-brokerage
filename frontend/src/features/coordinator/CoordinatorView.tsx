"use client";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { useLatestStep, useMeta } from "@/state/BrokerProvider";

export function CoordinatorView() {
  const recs = useLatestStep().output.story.recommendations;
  const rule = useMeta().guide.design_decisions.find((d) => d.id === "human_confirmation")?.rule;
  if (!recs.length) return <p className="muted">No suitable roles to review.</p>;
  return (
    <>
      <div className="stack">
        {recs.map((r) => {
          const ready = !r.check_with_organisation.length && !r.ask_the_volunteer.length;
          return (
            <article key={r.title} className="card todo">
              <div className="match-head"><span className="rank">{r.rank}</span><h3>{r.title}</h3><Badge label={r.status} /></div>
              {ready ? <p className="ok">No open checks. A coordinator can decide whether to refer.</p> : (
                <div className="grid2">
                  <div><p className="label">Ask the organisation</p><BulletList items={r.check_with_organisation} empty="Nothing." /></div>
                  <div><p className="label">Ask the volunteer</p><BulletList items={r.ask_the_volunteer} empty="Nothing." /></div>
                </div>
              )}
            </article>
          );
        })}
      </div>
      {rule && <p className="hint">{rule}</p>}
    </>
  );
}
