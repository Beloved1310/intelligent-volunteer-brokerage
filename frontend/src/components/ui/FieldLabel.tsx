import type { ReactNode } from "react";

export function FieldLabel({ children, htmlFor }: { children: ReactNode; htmlFor?: string }) {
  return htmlFor ? <label className="field-label" htmlFor={htmlFor}>{children}</label> : <p className="field-label">{children}</p>;
}
