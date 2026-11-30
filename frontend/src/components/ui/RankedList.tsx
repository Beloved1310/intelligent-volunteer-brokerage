import { Badge } from "./Badge";

export interface RankedItem {
  title: string;
  status: string;
  key?: string;
}

/** Roles in order, each with its status badge from the engine. */
export function RankedList({ rows, empty = "No matches." }: { rows: RankedItem[]; empty?: string }) {
  if (!rows.length) return <p className="muted">{empty}</p>;
  return (
    <ol className="ranked">
      {rows.map((r) => (
        <li key={r.key ?? r.title}>
          <strong>{r.title}</strong> <Badge label={r.status} />
        </li>
      ))}
    </ol>
  );
}
