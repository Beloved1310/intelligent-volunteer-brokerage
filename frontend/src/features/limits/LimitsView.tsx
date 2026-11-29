"use client";
import { fillFacts } from "@/lib/format";
import { BulletList } from "@/components/ui/BulletList";
import { More } from "@/components/ui/More";
import { useMeta } from "@/state/BrokerProvider";
import { RephrasingView } from "./RephrasingView";

/** Each limit as a title and one line; its figure and what to do next are one click away. */
export function LimitsView() {
  const { guide, facts } = useMeta();
  return (
    <>
      <div className="limit-grid">
        {guide.limitations.map((l) => (
          <article key={l.id} className="card limit">
            <h3>{l.title}</h3>
            <p>{l.detail}</p>
            <details className="limit-more">
              <summary>Figure and next step</summary>
              {l.fact && <p className="fact">{fillFacts(l.fact, facts)}</p>}
              <p className="next"><span className="label">Next</span>{l.next}</p>
            </details>
          </article>
        ))}
      </div>
      <More label="Questions to answer before a pilot" open>
        <BulletList items={guide.research_before_pilot} />
      </More>
      <More label="See it on Case A: the same needs in other words">
        <RephrasingView />
      </More>
    </>
  );
}
