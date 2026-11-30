interface ToggleLinkProps {
  on: boolean;
  onToggle: () => void;
  /** Text while off, and while on. */
  labels: [string, string];
  /** "expanded" when it opens something below it; "pressed" when it switches a view. */
  role?: "expanded" | "pressed";
}

/** A link-style button that switches something on and off. */
export function ToggleLink({ on, onToggle, labels, role = "pressed" }: ToggleLinkProps) {
  const state = role === "expanded" ? { "aria-expanded": on } : { "aria-pressed": on };
  return (
    <button type="button" className="link" {...state} onClick={onToggle}>
      {on ? labels[1] : labels[0]}
    </button>
  );
}
