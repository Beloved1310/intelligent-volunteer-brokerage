"use client";
import { CORRECTIONS } from "@/lib/actions";
import { describeValue, plural } from "@/lib/format";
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

const PREFERENCE = "preference.";

/** "preference.digital_support" -> "Digital support"; other fields stay as the engine names them. */
function fieldName(field: string, concepts: Record<string, string>): string {
  return field.startsWith(PREFERENCE) ? concepts[field.slice(PREFERENCE.length)] ?? field : field;
}

function CaseFileNote({ check }: { check: CaseCheck | null }) {
  const { concepts } = useMeta();
  if (!check) return null;
  const diffs = check.differences;
  return (
    <More label={`Compared with the case file: ${diffs.length ? plural(diffs.length, "difference") : "matches"}`}>
      {diffs.length ? (
        <>
          <BulletList items={diffs.map((d) =>
            `${fieldName(d.field, concepts)}: read as ${describeValue(d.interpreted)}, case file says ${describeValue(d.case_file)}`)} />
          {diffs.some((d) => d.field.startsWith(PREFERENCE)) &&
            <p className="hint">&quot;Ideally&quot; and &quot;if possible&quot; are read as softer wishes; the case file weighs every wish fully.</p>}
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
