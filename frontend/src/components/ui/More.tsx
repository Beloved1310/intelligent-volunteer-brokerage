import type { ReactNode } from "react";

/** Detail that most readers can skip: closed until asked for. */
export function More({ label, children, open = false }: { label: ReactNode; children: ReactNode; open?: boolean }) {
  return (
    <details className="more-detail" open={open}>
      <summary><span>{label}</span></summary>
      <div className="more-body">{children}</div>
    </details>
  );
}
