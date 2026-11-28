import type { Output, Recommendation } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { STATUS_SYMBOL, checkLabel, toneOf } from "@/lib/format";

function Head({ r }: { r: Recommendation }) {
  return (
    <div className="match-head">
      <span className="rank">{r.rank}</span>
      <h3>{r.title}</h3>
      <span className="badges"><Badge label={r.fit} /><Badge label={r.status} /></span>
    </div>
  );
}

/** What the volunteer sees: why it fits, the practical checks, and anything still open. */
export function VolunteerCard({ r }: { r: Recommendation }) {
  const open = [...r.open, ...r.conflicts];
  return (
    <article className="card match">
      <Head r={r} />
      <p>{r.reason.join(" ")}</p>
      <ul className="facts" aria-label="Checks">
        {r.practical.map((x) => (
          <li key={x.check} className={`fact-chip ${toneOf(x.status)}`} title={x.detail}>
            <span aria-hidden>{STATUS_SYMBOL[x.status] ?? "?"}</span> {checkLabel(x.check)}
            <span className="sr-only">: {x.detail}</span>
          </li>
        ))}
      </ul>
      {open.length > 0 && <div className="callout warn"><strong>Still to check</strong><BulletList items={open} /></div>}
      <p className="hint">{r.next_step}</p>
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
