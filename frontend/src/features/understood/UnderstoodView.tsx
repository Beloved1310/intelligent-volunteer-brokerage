"use client";
import { CORRECTIONS } from "@/lib/actions";
import { describeValue } from "@/lib/format";
import type { CaseCheck, PanelStep } from "@/lib/types";
import { BulletList } from "@/components/ui/BulletList";
import { Card } from "@/components/ui/Card";
import { More } from "@/components/ui/More";
import { useLatestStep, useMeta } from "@/state/BrokerProvider";
import { PreferencesTable } from "./PreferencesTable";
import { RequirementsTable } from "./RequirementsTable";

function AfterCorrection({ step }: { step: PanelStep }) {
  if (!CORRECTIONS.includes(step.action) || !step.transition) return null;
  return (
    <div className="callout info">
      <strong>Updated.</strong>
      <BulletList items={[...step.transition.what_changed, ...step.transition.why]} />
    </div>
  );
}

function CaseFileNote({ check }: { check: CaseCheck | null }) {
  if (!check) return null;
  const diffs = check.differences;
  return (
    <More label={`Compared with the case file: ${diffs.length ? `${diffs.length} difference${diffs.length > 1 ? "s" : ""}` : "matches"}`}>
      {diffs.length ? (
        <>
          <BulletList items={diffs.map((d) => `${d.field.replace("preference.", "")}: read as ${describeValue(d.interpreted)}, case file says ${describeValue(d.case_file)}`)} />
          {diffs.some((d) => d.field.startsWith("preference.")) && <p className="hint">&quot;Ideally&quot; is read as a softer wish. The top three are the same either way.</p>}
        </>
      ) : <p>Every field agrees.</p>}
    </More>
  );
}

export function UnderstoodView() {
  const step = useLatestStep();
  const meta = useMeta();
  const heard = step.output.heard;
  const unknown = step.output.interpretation.unknown.map((u) => `${u.label}: ${u.text}`);
  return (
    <>
      <AfterCorrection step={step} />
      <div className="grid3">
        <Card title="Must have" note="Rules roles in or out"><RequirementsTable heard={heard} /></Card>
        <Card title="Would like" note="Only changes the order"><PreferencesTable preferences={heard.preferences} /></Card>
        <Card title="Not sure yet" note="Needs a check">
          <BulletList items={unknown} empty="Nothing open." />
          {heard.not_understood.length > 0 && <><p className="label">Didn&apos;t recognise</p><BulletList items={heard.not_understood} /></>}
        </Card>
      </div>
      <p className="hint">{meta.guide.understanding_limits}</p>
      <CaseFileNote check={step.case_check} />
    </>
  );
}
