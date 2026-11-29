"use client";
import { fillFacts } from "@/lib/format";
import { BulletList } from "@/components/ui/BulletList";
import { More } from "@/components/ui/More";
import { useMeta } from "@/state/BrokerProvider";
import { RephrasingView } from "./RephrasingView";

export function LimitsView() {
  const { guide, facts } = useMeta();
  return (
    <>
      <div className="limit-grid">
        {guide.limitations.map((l) => (
          <article key={l.id} className="card limit">
            <h3>{l.title}</h3>
            <p>{l.detail}</p>
            {l.fact && <p className="fact">{fillFacts(l.fact, facts)}</p>}
            <p className="next"><span className="label">Next</span>{l.next}</p>
          </article>
        ))}
      </div>
      <RephrasingView />
      <More label="Questions to answer before a pilot" open>
        <BulletList items={guide.research_before_pilot} />
      </More>
    </>
  );
}
