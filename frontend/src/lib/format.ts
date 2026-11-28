// Display helpers: how a server-supplied label looks, never what it is.

const TONES: Record<string, string> = {
  PASS: "pass", FAIL: "fail", UNKNOWN: "unknown", "NONE LISTED": "notlisted", VERIFIED: "pass",
  Confirmed: "pass", "Needs confirmation": "unknown", Excluded: "fail",
  CONFIRMED: "pass", "NEEDS CONFIRMATION": "unknown", EXCLUDED: "fail",
  "Strong fit": "strong", "Partial fit": "partial", "No preference match": "nofit",
};

export const toneOf = (label: string) => TONES[label] ?? "";

/** A value from the volunteer profile, as words. */
export function describeValue(v: unknown): string {
  if (v === null || v === undefined) return "not stated";
  if (Array.isArray(v)) return v.length ? v.join(", ") : "none";
  if (typeof v === "boolean") return v ? "yes" : "no";
  return String(v);
}

export const capitalise = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** Fill {placeholders} in a guide sentence with figures the server computed. */
export const fillFacts = (text: string, facts: Record<string, string | number>) =>
  text.replace(/\{(\w+)\}/g, (_, k: string) => String(facts[k] ?? `{${k}}`));
