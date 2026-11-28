"use client";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";

/** Menu that closes after navigation, outside click or Escape. */
export function DropdownMenu({ label, active, className = "", children }: {
  label: ReactNode; active: boolean; className?: string; children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLLIElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  const path = usePathname();

  useEffect(() => setOpen(false), [path]);

  useEffect(() => {
    if (!open) return;
    const onClick = (e: MouseEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      toggle.current?.focus();
    };
    document.addEventListener("click", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("click", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <li ref={root} className="more">
      <button ref={toggle} type="button" className={`more-toggle ${active ? "active" : ""}`}
        aria-expanded={open} aria-haspopup="true" onClick={() => setOpen((o) => !o)}>
        {label} <span className="dropdown-caret" aria-hidden="true" />
      </button>
      {open && <ul className={`more-menu ${className}`}>{children}</ul>}
    </li>
  );
}
