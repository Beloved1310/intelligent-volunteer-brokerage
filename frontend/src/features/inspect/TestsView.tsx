"use client";
import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { BulletList } from "@/components/ui/BulletList";
import { useBroker } from "@/state/BrokerProvider";
import { SimpleTable } from "./SimpleTable";

/** Runs data/evaluation_tests.json, which brings its own inputs; the page caption says so. */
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
        {running ? "Running..." : "Run the tests"}
      </button>
    );
  }
  return (
    <>
      <p className="hint">{evaluation.disclaimer}</p>
      <p><Badge label={`${evaluation.passed}/${evaluation.total} pass`} tone={evaluation.ok ? "pass" : "fail"} /></p>
      <SimpleTable head={["Test", "Expected", "Actual", "Result"]} rows={evaluation.tests.map((x) => [
        <div key="t"><strong>{x.number}. {x.title}</strong><div className="hint">{x.input.volunteer}</div></div>,
        x.expected,
        <BulletList key="a" items={x.actual} />,
        <div key="r"><Badge label={x.result} tone={x.result === "PASS" ? "pass" : "fail"} /><div className="hint">{x.reason}</div></div>,
      ])} />
    </>
  );
}
