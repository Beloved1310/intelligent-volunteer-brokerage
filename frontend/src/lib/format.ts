// Display helpers: how a server-supplied label looks, never what it is.
// Labels, check names and badge tones come from /api/meta (labels); none are defined here.

/** Standard marks for compact check results, keyed by check status. */
export const STATUS_SYMBOL: Record<string, string> = { pass: "✓", fail: "×", unknown: "?" };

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
