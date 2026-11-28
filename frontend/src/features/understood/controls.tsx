"use client";
// Controls that correct one field of the profile. Each sends an action; the engine reruns.
import { useEffect, useState } from "react";
import { setAvailability, setClearance, setDistance, setMode } from "@/lib/actions";
import type { Heard } from "@/lib/types";
import { useBroker, useMeta } from "@/state/BrokerProvider";

type Raw = Heard["raw"];

function toggle(order: string[], current: string[] | null, item: string): string[] {
  const chosen = new Set(current ?? []);
  if (chosen.has(item)) chosen.delete(item); else chosen.add(item);
  return order.filter((x) => chosen.has(x));   // keep the vocabulary's order
}

export function AvailabilityControl({ raw }: { raw: Raw }) {
  const { days, periods } = useMeta().vocabulary;
  const { push, busy } = useBroker();
  return (
    <fieldset className="plain" disabled={busy}>
      <legend className="sr-only">Availability</legend>
      <div className="chips">
        {days.map((d) => (
          <label key={d}><input type="checkbox" checked={!!raw.days?.includes(d)}
            onChange={() => void push(setAvailability(toggle(days, raw.days, d), raw.periods ?? []))} /> {d}</label>
        ))}
      </div>
      <div className="chips">
        {periods.map((p) => (
          <label key={p}><input type="checkbox" checked={!!raw.periods?.includes(p)}
            onChange={() => void push(setAvailability(raw.days ?? [], toggle(periods, raw.periods, p)))} /> {p}</label>
        ))}
      </div>
    </fieldset>
  );
}

function TriState({ id, value, onChange }: { id: string; value: boolean | null; onChange: (v: boolean | null) => void }) {
  const selected = value === true ? "yes" : value === false ? "no" : "";
  return (
    <select id={id} value={selected} onChange={(e) => onChange(e.target.value === "yes" ? true : e.target.value === "no" ? false : null)}>
      <option value="yes">yes</option><option value="no">no</option><option value="">not stated</option>
    </select>
  );
}

export function ModeControl({ raw }: { raw: Raw }) {
  const { push } = useBroker();
  return (
    <div className="row">
      <label>Online <TriState id="ctl-online" value={raw.online} onChange={(v) => void push(setMode("online", v))} /></label>
      <label>In person <TriState id="ctl-in-person" value={raw.in_person} onChange={(v) => void push(setMode("in_person", v))} /></label>
    </div>
  );
}

export function DistanceControl({ raw }: { raw: Raw }) {
  const { push, busy } = useBroker();
  const saved = raw.max_distance_miles === null ? "" : String(raw.max_distance_miles);
  const [value, setValue] = useState(saved);
  useEffect(() => setValue(saved), [saved]);
  return (
    <form className="row" onSubmit={(e) => { e.preventDefault(); void push(setDistance(value === "" ? null : Number(value))); }}>
      <input type="number" min={0} step={0.5} value={value} aria-label="Maximum travel in miles" onChange={(e) => setValue(e.target.value)} /> miles
      <button type="submit" className="btn small" disabled={busy || value === saved}>Apply</button>
    </form>
  );
}

const CLEARANCE: [string, string][] = [
  ["", "not mentioned"], ["unknown", "unknown"], ["claimed", "says they hold it"], ["verified", "verified"], ["not_held", "not held"],
];

export function ClearanceControl({ raw }: { raw: Raw }) {
  const { push } = useBroker();
  return (
    <select aria-label="Safeguarding clearance" value={raw.safeguarding_clearance ?? ""} onChange={(e) => void push(setClearance(e.target.value))}>
      {CLEARANCE.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
    </select>
  );
}
