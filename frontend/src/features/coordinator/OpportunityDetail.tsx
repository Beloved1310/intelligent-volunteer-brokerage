import { asSentence } from "@/lib/format";
import type { CoordinatorRec } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { LabelledList } from "@/components/ui/LabelledList";
import { More } from "@/components/ui/More";
import type { Opportunity } from "./opportunities";

function Head({ title, badges, rank, id }: { title: string; badges: string[]; rank?: number; id?: string }) {
  return (
    <div className="match-head">
      {rank !== undefined && <span className="rank">{rank}</span>}
      <h2 id={id}>{title}</h2>
      <span className="badges">{badges.map((b) => <Badge key={b} label={b} />)}</span>
    </div>
  );
}

/** A matched opportunity: the verdict, who to ask about what, and why it ranks where it does. */
function Matched({ r, id }: { r: CoordinatorRec; id?: string }) {
  const b = r.brief, orgs = b.check_with_organisation, vol = b.ask_the_volunteer;
  return (
    <>
      <Head title={r.title} badges={[r.fit, r.status]} rank={r.rank} id={id} />
      {/* The verdict already says when nothing is open, so there is no second message for that. */}
      <p className={orgs.length || vol.length ? undefined : "ok"}><strong>{asSentence(b.verdict)}</strong></p>
      {(orgs.length > 0 || vol.length > 0) && (
        <div className="grid2">
          <div><p className="label">Ask the organisation</p><BulletList items={orgs} empty="Nothing." /></div>
          <div><p className="label">Ask the volunteer</p><BulletList items={vol} empty="Nothing." /></div>
        </div>
      )}
      <More label="Why it ranks here">
        <p>{b.why_considered}</p>
        <p className="hint">{b.rank_reason}</p>
        <p className="hint">Eligibility: {asSentence(b.eligibility)}</p>
        {b.conflicts.length > 0 && <BulletList items={b.conflicts} />}
        <LabelledList label="Worth confirming" items={b.worth_confirming} />
      </More>
    </>
  );
}

/** Details the organisation shares with coordinators only. Volunteers never receive them (decision 08). */
function Restricted({ details }: { details?: Record<string, string> }) {
  if (!details || !Object.keys(details).length) return null;
  return (
    <div className="restricted" role="note">
      <p className="label">For coordinators only</p>
      <dl>{Object.entries(details).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
    </div>
  );
}

/** The selected opportunity, with what a coordinator needs to act on it. */
interface DetailProps { o: Opportunity; restricted?: Record<string, string>; id?: string }

export function OpportunityDetail({ o, restricted, id }: DetailProps) {
  return (
    <article className="card review-detail" aria-live="polite">
      {o.kind === "match" && <Matched r={o.item} id={id} />}
      {o.kind === "possible" && (
        <>
          <Head title={o.title} badges={[o.item.fit, o.item.status]} id={id} />
          <p>Not recommended: {o.item.why_not}.</p>
          <p className="label">Still to confirm</p>
          <BulletList items={o.item.open} empty="Nothing." />
        </>
      )}
      {o.kind === "ruled_out" && (
        <>
          <Head title={o.title} badges={[o.item.fit, o.badge]} id={id} />
          <p>Ruled out by a hard requirement: {o.item.reason}</p>
          {o.item.would_match.length > 0 && (
            <p className="hint">It would otherwise match: {o.item.would_match.join(", ")}.</p>
          )}
        </>
      )}
      <Restricted details={restricted} />
    </article>
  );
}
