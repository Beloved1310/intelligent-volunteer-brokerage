"use client";
// What the system did in one test, laid out like the match cards: one block per role, then what was
// recommended, what changed, or why nothing was offered. Built from the server's `output` fields only.
import type { TestOutput, TestRole } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { STATUS_SYMBOL } from "@/lib/format";
import { LabelledList } from "@/components/ui/LabelledList";

function Role({ r }: { r: TestRole }) {
  if (!r.proposed) {
    return <div className="out-role"><strong>{r.title}</strong><p className="hint">Not proposed: {r.why_not}</p></div>;
  }
  return (
    <div className="out-role">
      <div className="out-role-head">
        <strong>{r.title}</strong>
        <span className="badges">{r.fit && <Badge label={r.fit} />}{r.status && <Badge label={r.status} />}</span>
        <span className="out-placed">{r.placed}</span>
      </div>
      {!!r.links?.length && (
        <ul className="match-links" aria-label="Linked words">
          {r.links.map((l) => (
            <li key={l.meaning} title={`Both mean ${l.meaning}`}>
              “{l.said}” <span className="hint">matches</span> “{l.listing}”{" "}
              <span className="hint">{l.meaning}</span>
            </li>
          ))}
        </ul>
      )}
      <ul className="facts" aria-label="Checks">
        {r.checks?.map((c) => (
          <li key={c.name} className={`fact-chip ${c.status}`} title={c.detail}>
            <span aria-hidden="true">{STATUS_SYMBOL[c.status] ?? "•"}</span> {c.name}
            <span className="sr-only">: {c.detail}</span>
          </li>
        ))}
      </ul>
      {!!r.conflicts?.length && <BulletList items={r.conflicts} />}
      {!!r.confirm?.length && (
        <div className="out-confirm">
          <LabelledList label="Before referral, confirm" items={r.confirm} />
        </div>
      )}
    </div>
  );
}

export function TestOutputView({ o }: { o: TestOutput }) {
  return (
    <div className="out">
      {o.roles.map((r) => <Role key={r.title} r={r} />)}
      {o.change && (
        <div className="out-block">
          <p className="label">What changed</p>
          <ul className="plain-list">
            <li>Input changed: {o.change.fields.join(", ") || "nothing"}</li>
            <li>
              Left the top three: {o.change.left.join(", ") || "none"}; joined: {o.change.entered.join(", ") || "none"}
            </li>
            {o.change.flips.map((f) => (
              <li key={f.title + f.check}>
                {f.title}: {f.check} {f.before.toUpperCase()} → {f.after.toUpperCase()}
              </li>
            ))}
          </ul>
        </div>
      )}
      {o.no_result ? (
        <div className="out-block">
          <p className="label">Result</p>
          <p><strong>{o.no_result.message}</strong></p>
          <BulletList items={o.no_result.reasons} />
        </div>
      ) : (
        <div className="out-block">
          <p className="label">Recommended</p>
          <ol className="out-recs">{o.recommended.map((t) => <li key={t}>{t}</li>)}</ol>
        </div>
      )}
    </div>
  );
}
