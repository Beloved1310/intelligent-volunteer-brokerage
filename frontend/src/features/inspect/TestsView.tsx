"use client";
import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { More } from "@/components/ui/More";
import { useBroker } from "@/state/BrokerProvider";
import { TestOutputView } from "./TestOutputView";

/** Runs data/evaluation_tests.json, which brings its own inputs; the page caption says so.
 *  One line per test: its title and what it checks. The input and each check are one click away. */
export function TestsView() {
  const { evaluation, loadEvaluation } = useBroker();
  const [running, setRunning] = useState(false);
  async function runTests() {
    setRunning(true);
    try { await loadEvaluation(); } finally { setRunning(false); }   // a failure is shown by the shell
  }
  if (!evaluation) {
    return (
      <button type="button" className="btn primary" disabled={running} onClick={() => void runTests()}>
        {running ? <><span className="loading-spinner" aria-hidden="true" /> Running the tests…</> : "Run the tests"}
      </button>
    );
  }
  return (
    <>
      <p className="tests-summary">
        <Badge label={`${evaluation.passed} of ${evaluation.total} pass`} tone={evaluation.ok ? "pass" : "fail"} />
        <span className="hint">{evaluation.disclaimer}</span>
      </p>
      <ul className="test-list">
        {evaluation.tests.map((x) => (
          <li key={x.number}>
            <details>
              <summary>
                <Badge label={x.result} tone={x.result === "PASS" ? "pass" : "fail"} />
                <span className="test-head"><strong>{x.title}</strong><span>{x.checks}</span></span>
              </summary>
              <div className="test-detail">
                <p className="label">Input</p>
                <blockquote className="quote">{x.input.volunteer}</blockquote>
                <p className="label">What was checked</p>
                <ul className="test-checks">
                  {x.checked.map((c) => (
                    <li key={c.text} className={c.ok ? "held" : "broke"}>
                      <span aria-hidden="true">{c.ok ? "✓" : "✗"}</span> {c.text}
                    </li>
                  ))}
                </ul>
                {x.output && <More label="Full output"><TestOutputView o={x.output} /></More>}
              </div>
            </details>
          </li>
        ))}
      </ul>
    </>
  );
}
