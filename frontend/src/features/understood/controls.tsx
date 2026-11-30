"use client";
// Each control edits one field and reruns the engine. Controls lock while a run is in flight.
import { useEffect, useState, type FormEvent } from "react";
import { setAvailability, setClearance, setDistance, setMode } from "@/lib/actions";
import { capitalise } from "@/lib/format";
import type { Heard } from "@/lib/types";
import { useBroker, useMeta } from "@/state/BrokerProvider";

type Raw = Heard["raw"];

/** Add or remove one item, keeping the vocabulary's order. */
function toggle(order: string[], current: string[] | null, item: string): string[] {
  const chosen = new Set(current ?? []);
  if (chosen.has(item)) chosen.delete(item); else chosen.add(item);
  return order.filter((x) => chosen.has(x));
}

interface CheckboxRowProps {
  options: string[];
  chosen: string[] | null;
  onToggle: (item: string) => void;
}

function CheckboxRow({ options, chosen, onToggle }: CheckboxRowProps) {
  return (
    <div className="chips">
      {options.map((o) => (
        <label key={o}>
          <input type="checkbox" checked={!!chosen?.includes(o)} onChange={() => onToggle(o)} /> {o}
        </label>
      ))}
    </div>
  );
}

export function AvailabilityControl({ raw }: { raw: Raw }) {
  const { days, periods } = useMeta().vocabulary;
  const { push, busy } = useBroker();
  return (
    <fieldset className="plain" disabled={busy}>
      <legend className="sr-only">Availability</legend>
      <CheckboxRow options={days} chosen={raw.days}
        onToggle={(d) => void push(setAvailability(toggle(days, raw.days, d), raw.periods ?? []))} />
      <CheckboxRow options={periods} chosen={raw.periods}
        onToggle={(p) => void push(setAvailability(raw.days ?? [], toggle(periods, raw.periods, p)))} />
    </fieldset>
  );
}

const TRI_STATE: [string, boolean | null, string][] = [
  ["yes", true, "yes"],
  ["no", false, "no"],
  ["", null, "not stated"],
];

function TriState({ id, value, disabled, onChange }: {
  id: string; value: boolean | null; disabled: boolean; onChange: (v: boolean | null) => void;
}) {
  const selected = TRI_STATE.find(([, v]) => v === value)?.[0] ?? "";
  return (
    <select id={id} value={selected} disabled={disabled}
      onChange={(e) => onChange(TRI_STATE.find(([k]) => k === e.target.value)?.[1] ?? null)}>
      {TRI_STATE.map(([k, , label]) => <option key={k} value={k}>{label}</option>)}
    </select>
  );
}

/** Yes, no or not stated for one delivery mode. */
function ModeSelect({ mode, label, raw }: { mode: "online" | "in_person"; label: string; raw: Raw }) {
  const { push, busy } = useBroker();
  return (
    <label>
      {label}{" "}
      <TriState id={`ctl-${mode.replace("_", "-")}`} value={raw[mode]} disabled={busy}
        onChange={(v) => void push(setMode(mode, v))} />
    </label>
  );
}

export function ModeControl({ raw }: { raw: Raw }) {
  return (
    <div className="row">
      <ModeSelect mode="online" label="Online" raw={raw} />
      <ModeSelect mode="in_person" label="In person" raw={raw} />
    </div>
  );
}

/** Parse a distance limit; an empty value clears it. */
function parseMiles(text: string): { miles: number | null } | { problem: string } {
  if (text.trim() === "") return { miles: null };
  const miles = Number(text);
  return Number.isFinite(miles) && miles >= 0 ? { miles } : { problem: "Enter a number of miles, 0 or more." };
}

export function DistanceControl({ raw }: { raw: Raw }) {
  const { push, busy } = useBroker();
  const saved = raw.max_distance_miles === null ? "" : String(raw.max_distance_miles);
  const [value, setValue] = useState(saved);
  const [problem, setProblem] = useState("");
  useEffect(() => { setValue(saved); setProblem(""); }, [saved]);

  function submit(e: FormEvent) {
    e.preventDefault();
    const parsed = parseMiles(value);
    if ("problem" in parsed) { setProblem(parsed.problem); return; }
    setProblem("");
    void push(setDistance(parsed.miles));
  }

  return (
    <form className="row" onSubmit={submit} noValidate>
      <input type="number" min={0} step={0.5} value={value} aria-label="Maximum travel in miles"
        aria-invalid={problem ? true : undefined} aria-describedby={problem ? "distance-problem" : undefined}
        onChange={(e) => setValue(e.target.value)} /> miles
      <button type="submit" className="btn small" disabled={busy || value === saved}>Apply</button>
      {problem && <p id="distance-problem" className="error inline" role="alert">{problem}</p>}
    </form>
  );
}

/** What the volunteer says about their clearance. "Verified" is not offered: only a coordinator
 *  can verify it, on the coordinator's page (decision 08). Once verified, this shows it and stays read-only. */
export function ClearanceControl({ raw }: { raw: Raw }) {
  const { push, busy } = useBroker();
  const meta = useMeta();
  const statuses = meta.vocabulary.self_reported_credential_statuses;
  const words = (status: string) => meta.labels.credentials[status] ?? status;
  const current = raw.safeguarding_clearance ?? "";
  if (current && !statuses.includes(current)) {
    return <p className="hint">{capitalise(words(current))} by a coordinator. Only a coordinator can change this.</p>;
  }
  return (
    <select aria-label="Safeguarding clearance" value={current} disabled={busy}
      onChange={(e) => void push(setClearance(e.target.value))}>
      <option value="">not mentioned</option>
      {statuses.map((s) => <option key={s} value={s}>{words(s)}</option>)}
    </select>
  );
}
