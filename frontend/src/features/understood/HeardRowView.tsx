"use client";
import { useState, type ReactNode } from "react";
import type { HeardRow } from "@/lib/types";

/** One understood value: what it is, where it came from, and an Edit button that reveals its control. */
export function HeardRowView({ row, control }: { row: HeardRow; control?: ReactNode }) {
  const [editing, setEditing] = useState(false);
  return (
    <li className="heard">
      <div className="heard-main">
        <span className="heard-label">{row.label}</span>
        <span className="heard-value">{row.value}{row.note && <span className="hint"> ({row.note})</span>}</span>
        <span className="heard-src">{row.quote ? <>“{row.quote}”</> : row.source}</span>
      </div>
      {control && <button className="link" aria-expanded={editing} onClick={() => setEditing((e) => !e)}>{editing ? "Done" : "Edit"}</button>}
      {editing && <div className="heard-edit">{control}</div>}
    </li>
  );
}
