// Display helpers: how a server-supplied label looks, never what it is.
import type { CheckName } from "./types";

const TONES: Record<string, string> = {
  PASS: "pass", FAIL: "fail", UNKNOWN: "unknown", "NONE LISTED": "notlisted", VERIFIED: "pass",
  Confirmed: "pass", "Needs confirmation": "unknown", Excluded: "fail", "Not relevant": "nofit",
  CONFIRMED: "pass", "NEEDS CONFIRMATION": "unknown", EXCLUDED: "fail",
  "Strong fit": "strong", "Partial fit": "partial", "No preference match": "nofit", "Matches how, not what": "nofit",
  Understood: "pass", Missed: "unknown", Misread: "fail",
};

export const toneOf = (label: string) => TONES[label] ?? "";

/** Short names for the four checks, in the order every table shows them. */
export const CHECK_LABELS: Record<CheckName, string> = {
  availability: "Time", mode: "Mode", distance: "Distance", eligibility: "Eligibility",
};
export const CHECK_ORDER = Object.keys(CHECK_LABELS) as CheckName[];
export const checkLabel = (name: string) => CHECK_LABELS[name as CheckName] ?? name;

/** Standard marks for compact check results. */
export const STATUS_SYMBOL: Record<string, string> = { PASS: "✓", FAIL: "×", UNKNOWN: "?" };

/** How each credential status reads in a control. The statuses themselves come from /api/meta. */
const CREDENTIAL_WORDS: Record<string, string> = {
  unknown: "not sure", claimed: "says they hold it", verified: "Verified", not_held: "not held",
};
export const credentialWords = (status: string) => CREDENTIAL_WORDS[status] ?? status.replace(/_/g, " ");

/** A value from the volunteer profile, as words. */
export function describeValue(v: unknown): string {
  if (v === null || v === undefined) return "not stated";
  if (Array.isArray(v)) return v.length ? v.join(", ") : "none";
  if (typeof v === "boolean") return v ? "yes" : "no";
  return String(v);
}

export const capitalise = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** Text from the engine as a sentence: a full stop is added only if it doesn't end in one. */
export function asSentence(s: string): string {
  const text = s.trim();
  return [".", "!", "?"].some((end) => text.endsWith(end)) ? text : `${text}.`;
}

export const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** Fill {placeholders} in a guide sentence with figures the server computed. */
export const fillFacts = (text: string, facts: Record<string, string | number>) =>
  text.replace(/\{(\w+)\}/g, (_, k: string) => String(facts[k] ?? `{${k}}`));
