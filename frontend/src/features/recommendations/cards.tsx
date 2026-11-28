import type { Output, Recommendation } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { More } from "@/components/ui/More";
import { toneOf } from "@/lib/format";

const CHECK_NAMES: Record<string, string> = { availability: "Time", mode: "Mode", distance: "Distance", eligibility: "Eligibility" };
const SYMBOL: Record<string, string> = { PASS: "✓", FAIL: "✕", UNKNOWN: "?" };

function Head({ r }: { r: Recommendation }) {
  return (
    <div className="match-head">
      <span className="rank">{r.rank}</span>
      <h3>{r.title}</h3>
      <span className="badges"><Badge label={r.fit} /><Badge label={r.status} /></span>
    </div>
  );
}

export function VolunteerCard({ r }: { r: Recommendation }) {
  const open = [...r.open, ...r.conflicts];
  return (
    <article className="card match">
      <Head r={r} />
      <p>{r.reason.join(" ")}</p>
      <ul className="facts" aria-label="Checks">
        {r.practical.map((x) => (
          <li key={x.check} className={`fact-chip ${toneOf(x.status)}`} title={x.detail}>
            <span aria-hidden>{SYMBOL[x.status] ?? "•"}</span> {CHECK_NAMES[x.check] ?? x.check}
            <span className="sr-only">: {x.detail}</span>
          </li>
        ))}
      </ul>
      {open.length > 0 && <div className="callout warn"><strong>Still to check</strong><BulletList items={open} /></div>}
      <p className="hint">{r.next_step}</p>
    </article>
  );
}

export function CoordinatorCard({ r }: { r: Recommendation }) {
  const orgs = r.check_with_organisation, vol = r.ask_the_volunteer;
  return (
    <article className="card match">
      <Head r={r} />
      <p><strong>{r.verdict}.</strong></p>
      {(orgs.length > 0 || vol.length > 0) && (
        <div className="grid2">
          {orgs.length > 0 && <div><p className="label">Ask the organisation</p><BulletList items={orgs} /></div>}
          {vol.length > 0 && <div><p className="label">Ask the volunteer</p><BulletList items={vol} /></div>}
        </div>
      )}
      <More label="Why it's ranked here">
        <p>{r.why_considered}</p>
        <p className="hint">{r.rank_reason}</p>
        <p className="hint">Eligibility: {r.eligibility}.</p>
        {r.conflicts.length > 0 && <BulletList items={r.conflicts} />}
        {r.worth_confirming.length > 0 && <><p className="label">Worth confirming</p><BulletList items={r.worth_confirming} /></>}
      </More>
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
