"use client";
// Case A read twice: in its own words and in everyday words. Every value, verdict and outcome
// comes from the engine (/api/meta → rephrasing); this file only lays them out.
import { useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { describe } from "@/lib/actions";
import type { Reading, ReadingVerdict, Rephrasing, Wording } from "@/lib/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { useBroker, useMeta } from "@/state/BrokerProvider";

const WORDINGS: { key: Wording; name: string }[] = [
  { key: "original", name: "Case A's words" },
  { key: "rephrased", name: "Other words" },
];

/** The statement, with each sentence the rules could not use marked. */
function Marked({ statement, unused }: { statement: string; unused: string[] }) {
  const parts: ReactNode[] = [];
  let rest = statement;
  for (const sentence of unused) {
    const at = rest.indexOf(sentence);
    if (at < 0) continue;
    parts.push(rest.slice(0, at), <mark key={parts.length} title="Not understood">{sentence}</mark>);
    rest = rest.slice(at + sentence.length);
  }
  parts.push(rest);
  return <blockquote className="quote">{parts}</blockquote>;
}

function Tally({ counts }: { counts: Record<ReadingVerdict, number> }) {
  const { labels, rephrasing } = useMeta();
  const shown = (Object.entries(counts) as [ReadingVerdict, number][]).filter(([, n]) => n > 0);
  return <p className="tally">{shown.map(([v, n]) => {
    const name = rephrasing.verdict_labels[v];
    return <Badge key={v} label={`${n} ${name.toLowerCase()}`} tone={labels.tones[name]} />;
  })}</p>;
}

function ReadingCell({ r }: { r: Reading }) {
  return (
    <>
      <Badge label={r.verdict_label} /> {r.text}
      {r.quote && <span className="heard-from">from “{r.quote}”{r.how === "inferred" ? ", assumed" : ""}</span>}
    </>
  );
}

function Outcome({ outcome }: { outcome: Rephrasing["wordings"][Wording]["outcome"] }) {
  return (
    <>
      <ul className="plain">
        {outcome.recommended.map((r) => <li key={r.title}>{r.title} <Badge label={r.status} /></li>)}
        {!outcome.recommended.length && <li>No role to suggest</li>}
      </ul>
      {outcome.excluded.length > 0 && <p className="muted small">Ruled out: {outcome.excluded.join(", ")}</p>}
    </>
  );
}

export function RephrasingView() {
  const { guide, rephrasing } = useMeta();
  const { run, busy } = useBroker();
  const router = useRouter();
  const words = guide.rephrasing;
  const other = rephrasing.wordings.rephrased.statement;

  async function tryIt() {
    if (await run([describe(other)])) router.push("/understood");
  }

  return (
    <Card title={words.title} className="rephrasing">
      <p className="muted">{words.caption}</p>
      <div className="rephrase-grid">
        {WORDINGS.map(({ key, name }) => (
          <div key={key}>
            <h3>{name}</h3>
            <Marked statement={rephrasing.wordings[key].statement} unused={rephrasing.wordings[key].not_understood} />
            <Tally counts={rephrasing.counts[key]} />
          </div>
        ))}
      </div>

      <div className="scroll">
        <table className="stack-on-phone">
          <thead><tr><th>Fact</th><th>Case file</th>{WORDINGS.map((w) => <th key={w.key}>{w.name}</th>)}</tr></thead>
          <tbody>
            {rephrasing.rows.map((row) => (
              <tr key={row.field}>
                <th scope="row">{row.label}</th>
                <td data-label="Case file">{row.case_file}</td>
                {WORDINGS.map((w) => <td key={w.key} data-label={w.name}><ReadingCell r={row[w.key]} /></td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <dl className="verdict-key">
        <div><dt><Badge label={rephrasing.verdict_labels.missed} /></dt><dd>{words.missed}</dd></div>
        <div><dt><Badge label={rephrasing.verdict_labels.misread} /></dt><dd>{words.misread}</dd></div>
      </dl>

      <h3>What each wording suggests</h3>
      <div className="rephrase-grid">
        {WORDINGS.map(({ key, name }) => (
          <div key={key}>
            <p className="label">{name}</p>
            <Outcome outcome={rephrasing.wordings[key].outcome} />
          </div>
        ))}
      </div>

      <div className="row">
        <button type="button" className="btn primary" disabled={busy} onClick={tryIt}>
          {busy ? "Reading..." : "Try the other words"}
        </button>
      </div>
    </Card>
  );
}
