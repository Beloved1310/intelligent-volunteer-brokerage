import type { Story } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { More } from "@/components/ui/More";

/** Every role that is not recommended, with the engine's reason. */
export function OtherOutcomes({ story }: { story: Story }) {
  const rest = story.feasible_not_recommended, excluded = story.excluded;
  return (
    <>
      {rest.length > 0 && (
        <More label={`Possible, but not in the top three (${rest.length})`}>
          <ul className="plain-list">
            {rest.map((x) => <li key={x.title}><strong>{x.title}</strong> <Badge label={x.status} /> <span className="hint">{x.why_not}</span></li>)}
          </ul>
        </More>
      )}
      {excluded.length > 0 && (
        <More label={`Ruled out (${excluded.length})`}>
          <ul className="plain-list">
            {excluded.map((x) => <li key={x.title}><strong>{x.title}</strong><div className="hint">{x.reason}</div></li>)}
          </ul>
        </More>
      )}
    </>
  );
}
