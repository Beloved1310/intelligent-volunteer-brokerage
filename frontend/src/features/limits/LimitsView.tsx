"use client";
import { fillFacts } from "@/lib/format";
import type { Limitation } from "@/lib/types";
import { BulletList } from "@/components/ui/BulletList";
import { More } from "@/components/ui/More";
import { useMeta } from "@/state/BrokerProvider";
import { RephrasingView } from "./RephrasingView";

function Limit({ l }: { l: Limitation }) {
  const { facts } = useMeta();
  return (
    <li className="limit-item">
      <p><strong>{l.title}.</strong> {l.detail}</p>
      <details className="limit-more">
        <summary>Figure and next step</summary>
        {l.fact && <p className="fact">{fillFacts(l.fact, facts)}</p>}
        <p className="next"><span className="label">Next</span>{l.next}</p>
      </details>
    </li>
  );
}

/** The limits in three themes (data/demo_guide.json): a headline each, then its limits in one line
 *  apiece. The figures, the Case A example and the research questions sit with the theme they belong to. */
export function LimitsView() {
  const { guide } = useMeta();
  const byId = new Map(guide.limitations.map((l) => [l.id, l]));
  return (
    <div className="limit-themes">
      {guide.limit_themes.map((t, i) => (
        <section key={t.title} className="card limit-theme" aria-labelledby={`theme-${i}`}>
          <h2 id={`theme-${i}`} className="limit-theme-title">
            <span className="limit-theme-number">{i + 1}</span>{t.title}
          </h2>
          <p className="limit-theme-summary">{t.summary}</p>
          <ul className="limit-list">
            {t.limits.map((id) => byId.get(id))
              .filter((l): l is Limitation => !!l)
              .map((l) => <Limit key={l.id} l={l} />)}
          </ul>
          {t.shows === "rephrasing" && (
            <More label="See it on Case A: the same needs in other words"><RephrasingView /></More>
          )}
          {t.shows === "research_before_pilot" && (
            <More label="What would prove it: questions to answer before a pilot">
              <BulletList items={guide.research_before_pilot} />
            </More>
          )}
        </section>
      ))}
    </div>
  );
}
