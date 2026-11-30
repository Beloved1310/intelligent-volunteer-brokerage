"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { describe } from "@/lib/actions";
import { Card } from "@/components/ui/Card";
import { CommunityIllustration } from "@/components/ui/CommunityIllustration";
import { useBroker, useMeta } from "@/state/BrokerProvider";
import { Spinner } from "@/components/ui/Spinner";

/** A new statement starts a new journey; corrections happen on the next page. */
export function StatementForm() {
  const meta = useMeta();
  const { steps, run, busy } = useBroker();
  const router = useRouter();
  const first = steps[0];
  const current = first?.action === "describe" ? first.statement : meta.cases.A.statement;
  const [text, setText] = useState(current);
  const [problem, setProblem] = useState("");
  const [reviewing, setReviewing] = useState(false);
  useEffect(() => setText(current), [current]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const statement = text.trim();
    if (!statement) { setProblem("Write what the volunteer says first."); return; }
    setProblem("");
    setReviewing(true);
  }

  async function confirm() {
    const statement = text.trim();
    if (!statement) { setReviewing(false); setProblem("Write what the volunteer says first."); return; }
    // Start matching only after the person has reviewed and confirmed their request.
    if (await run([describe(statement)])) router.push("/match");
  }

  return (
    <div className="input-layout">
      {reviewing ? (
        <Card className="statement-card" title="Review the request" note="Nothing has been matched yet">
          <p>Is this the request you want us to check?</p>
          <blockquote className="request-summary-quote">“{text.trim()}”</blockquote>
          {problem && <p className="error inline" role="alert">{problem}</p>}
          <div className="row">
            <button type="button" className="btn ghost" disabled={busy} onClick={() => setReviewing(false)}>
              Change request
            </button>
            <button type="button" className="btn primary" disabled={busy} onClick={() => void confirm()}>
              {busy ? <><Spinner /> Checking demo roles…</> : "Looks right, find matches"}
            </button>
          </div>
        </Card>
      ) : (
      <Card className="statement-card">
        <form onSubmit={submit}>
          <label className="label" htmlFor="statement">Example request · edit before sending</label>
          <textarea id="statement" rows={5} aria-describedby="statement-help"
            maxLength={meta.vocabulary.max_statement_chars} value={text} onChange={(e) => setText(e.target.value)} />
          <p id="statement-help" className="field-help">
            This is an example. Edit it to try the demo roles.
          </p>
          {!steps.length && <p className="field-help request-cue">Results appear once you send the request.</p>}
          {problem && <p className="error inline" role="alert">{problem}</p>}
          <div className="row">
            <button type="submit" className="btn primary" disabled={busy}>
              {busy ? <><Spinner /> Checking…</> : "Review request"}
            </button>
            {text !== meta.cases.A.statement && (
              <button type="button" className="btn ghost" disabled={busy}
                onClick={() => setText(meta.cases.A.statement)}>
                Restore example request
              </button>
            )}
          </div>
        </form>
      </Card>
      )}
      <aside className="input-aside">
        <CommunityIllustration scene="statement"
          alt={"A volunteer tells a coordinator which activities they want to do; "
            + "the coordinator listens and writes notes."} />
        <h2>Start with their own words</h2>
        <p>What they want to do, and what is practical for them, is where a match starts.</p>
        <span className="aside-note">Fictional roles · nothing is saved</span>
      </aside>
    </div>
  );
}
