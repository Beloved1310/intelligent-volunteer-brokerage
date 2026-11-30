import { Badge } from "@/components/ui/Badge";
import { GROUPS, type Opportunity } from "./opportunities";

/** Every opportunity, grouped as the engine sorted them. Choosing one shows it beside the list. */
export function OpportunityList({ items, selected, onSelect, was = {} }: {
  items: Opportunity[]; selected?: string; onSelect: (title: string) => void;
  /** Where each role stood before the latest change, by title. */
  was?: Record<string, string>;
}) {
  return (
    <nav className="review-list" aria-label="Opportunities">
      {GROUPS.map((g) => {
        const group = items.filter((o) => o.kind === g.kind);
        if (!group.length) return null;
        const list = <ul>
          {group.map((o) => (
            <li key={o.title}>
              <button type="button" aria-pressed={o.title === selected} onClick={() => onSelect(o.title)}>
                <span className="review-title">
                  {o.kind === "match" && <span className="rank" aria-hidden="true">{o.item.rank}</span>}
                  {o.title}
                  {was[o.title] && <span className="was">{was[o.title]}</span>}
                </span>
                <Badge label={o.badge} />
              </button>
            </li>
          ))}
        </ul>;
        return g.kind === "ruled_out" ? (
          <details className="review-fold" key={g.kind}>
            <summary>{g.title} ({group.length})</summary>
            {list}
          </details>
        ) : (
          <section key={g.kind}>
            <p className="label">{g.title} ({group.length})</p>
            {list}
          </section>
        );
      })}
    </nav>
  );
}
