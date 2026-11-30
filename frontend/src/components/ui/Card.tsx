import type { ReactNode } from "react";

interface CardProps {
  title?: ReactNode;
  note?: string;
  children: ReactNode;
  className?: string;
}

/** A white block on the page, optionally titled. */
export function Card({ title, note, children, className = "" }: CardProps) {
  return (
    <section className={`card ${className}`}>
      {title && <h2 className="card-title">{title}{note && <span className="card-note">{note}</span>}</h2>}
      {children}
    </section>
  );
}
