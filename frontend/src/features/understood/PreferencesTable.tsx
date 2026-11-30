"use client";
import { useState } from "react";
import { addPreference, removePreference, reweightPreference } from "@/lib/actions";
import type { HeardPreference } from "@/lib/types";
import { useBroker, useMeta } from "@/state/BrokerProvider";
import { HeardRowView } from "./HeardRowView";

export function PreferencesTable({ preferences }: { preferences: HeardPreference[] }) {
  const { push, busy } = useBroker();
  const { concepts, vocabulary } = useMeta();
  const softer = vocabulary.hedged_weight;   // the engine's weight for "if possible"
  const have = new Set(preferences.map((p) => p.concept));
  const addable = Object.entries(concepts).filter(([k]) => !have.has(k));
  const [toAdd, setToAdd] = useState("");
  const chosen = addable.some(([k]) => k === toAdd) ? toAdd : addable[0]?.[0] ?? "";

  return (
    <>
      {preferences.length ? (
        <ul className="heard-list">
          {preferences.map((p) => {
            const main = p.weight >= 1;
            return (
              <HeardRowView key={p.concept} row={{ ...p, note: main ? p.note : p.note || "if possible" }} control={
                <div className="row">
                  <button className="btn small" disabled={busy}
                    onClick={() => void push(reweightPreference(p.concept, main ? softer : 1))}>
                    {main ? "Only if possible" : "Make it important"}
                  </button>
                  <button className="btn small ghost" disabled={busy}
                    onClick={() => void push(removePreference(p.concept))}>
                    Remove
                  </button>
                </div>
              } />
            );
          })}
        </ul>
      ) : <p className="muted">Nothing yet.</p>}
      {addable.length > 0 && (
        <div className="row add-row">
          <select aria-label="Wish to add" value={chosen} disabled={busy} onChange={(e) => setToAdd(e.target.value)}>
            {addable.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
          </select>
          <button className="btn small" disabled={busy || !chosen} onClick={() => void push(addPreference(chosen))}>
            Add
          </button>
        </div>
      )}
    </>
  );
}
