import type { Output, VolunteerRec } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { STATUS_SYMBOL } from "@/lib/format";

/** What the volunteer sees: why it fits, the practical checks, and what happens next.
 *  Built from the volunteer's payload only: plain language, no ids or scores (NFR13, decision 08). */
export function VolunteerCard({ r }: { r: VolunteerRec }) {
  const toCheck = !r.confirmed;
  return (
    <article className="card match">
      <div className="match-head">
        <span className="rank">{r.rank}</span>
        <h3>{r.title}</h3>
        <span className="badges"><Badge label={r.fit} /><Badge label={r.status} /></span>
      </div>
      <p className="match-kind">{r.kind}</p>
      {/* The evidence as pairs: their words, then the listing's. The full sentences stay for screen readers. */}
      <ul className="match-links" aria-label="Why it matches">
        {r.links.map((l) => (
          <li key={l.meaning} title={`Both mean ${l.meaning}`}>
            {l.said ? <>“{l.said}”</> : <span className="hint">{l.meaning}</span>} <span className="hint">matches</span> “{l.listing}”
          </li>
        ))}
        {r.missing.length > 0 && <li className="match-missing">No {r.missing.join(" or ")}</li>}
      </ul>
      <p className="sr-only">{r.why.join(" ")}</p>
      <ul className="facts" aria-label="Checks">
        {r.checks.map((c) => (
          <li key={c.name} className={`fact-chip ${c.result}`} title={c.detail}>
            <span aria-hidden>{STATUS_SYMBOL[c.result] ?? "•"}</span> {c.name}
            <span className="sr-only">: {c.detail}</span>
          </li>
        ))}
      </ul>
      <p className="hint">{r.when_where}{toCheck && <>. {r.next_step}</>}</p>
    </article>
  );
}

export function NoResult({ result }: { result: Output["no_result"] }) {
  if (!result) return null;
  return (
    <div className="card callout bad">
      <h3>{result.message}</h3>
      <BulletList items={result.why} />
      <p className="hint">{result.next_step}</p>
    </div>
  );
}
