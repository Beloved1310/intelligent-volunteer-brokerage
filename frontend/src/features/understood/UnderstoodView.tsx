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
import { LabelledList } from "@/components/ui/LabelledList";
import { RequestSummary } from "@/components/ui/RequestSummary";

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
            `${fieldName(d.field, concepts)}: read as ${describeValue(d.interpreted)}, `
              + `case file says ${describeValue(d.case_file)}`)} />
          {diffs.some((d) => d.field.startsWith(PREFERENCE)) &&
            <p className="hint">
              &quot;Ideally&quot; and &quot;if possible&quot; are read as softer wishes;
              the case file weighs every wish fully.
            </p>}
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
      {heard.nothing_heard && <p className="callout warn" role="status">{heard.nothing_heard}</p>}
      <RequestSummary statement={step.output.layers.said.statements.at(-1) ?? ""}
        understood={heard.requirements.length + heard.preferences.length}
        checks={unknown.length + heard.not_understood.length} />
      <More label="Review or correct what I understood">
        <div className="grid3">
          <Card title="Must-haves" note="Decide what is possible"><RequirementsTable heard={heard} /></Card>
          <Card title="Preferences" note="Affect ranking only">
            <PreferencesTable preferences={heard.preferences} />
          </Card>
          <Card title="Needs checking" note="Not yet confirmed">
            <BulletList items={unknown} empty="Nothing open." />
            <LabelledList label="Not understood" items={heard.not_understood} />
          </Card>
        </div>
        <p className="hint">{meta.guide.understanding_limits}</p>
        <CaseFileNote check={step.case_check} />
      </More>
    </>
  );
}
