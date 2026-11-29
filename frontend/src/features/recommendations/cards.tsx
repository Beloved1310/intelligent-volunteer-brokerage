import type { Output, VolunteerRec } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { STATUS_SYMBOL, toneOf } from "@/lib/format";

/** What the volunteer sees: why it fits, the practical checks, and what happens next.
 *  Built from the volunteer's payload only: plain language, no ids or scores (NFR13, decision 08). */
export function VolunteerCard({ r }: { r: VolunteerRec }) {
  return (
    <article className="card match">
      <div className="match-head">
        <span className="rank">{r.rank}</span>
        <h3>{r.title}</h3>
        <span className="badges"><Badge label={r.fit} /><Badge label={r.status} /></span>
      </div>
      <p>{r.why.join(" ")}</p>
      <ul className="facts" aria-label="Checks">
        {r.checks.map((c) => (
          <li key={c.name} className={`fact-chip ${toneOf(c.result.toUpperCase())}`} title={c.detail}>
            <span aria-hidden>{STATUS_SYMBOL[c.result.toUpperCase()] ?? "•"}</span> {c.name}
            <span className="sr-only">: {c.detail}</span>
          </li>
        ))}
      </ul>
      <p className="hint">{r.when_where}. {r.confirmation}. {r.next_step}</p>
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
