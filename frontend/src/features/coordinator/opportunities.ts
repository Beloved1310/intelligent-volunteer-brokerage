// The opportunities a coordinator can pick from, in the order the engine gave them:
// matched first (by rank), then possible but outside the top three, then ruled out.
// Grouping only; every status and reason here comes from the server.
import type { Recommendation, Story } from "@/lib/types";

type Possible = Story["feasible_not_recommended"][number];
type RuledOut = Story["excluded"][number];

export type Opportunity =
  | { kind: "match"; title: string; badge: string; item: Recommendation }
  | { kind: "possible"; title: string; badge: string; item: Possible }
  | { kind: "ruled_out"; title: string; badge: string; item: RuledOut };

export const GROUPS: { kind: Opportunity["kind"]; title: string }[] = [
  { kind: "match", title: "Matched for this volunteer" },
  { kind: "possible", title: "Possible, not in the top three" },
  { kind: "ruled_out", title: "Ruled out" },
];

export function opportunitiesOf(story: Story): Opportunity[] {
  return [
    ...story.recommendations.map((item) => ({ kind: "match" as const, title: item.title, badge: item.status, item })),
    ...story.feasible_not_recommended.map((item) => ({ kind: "possible" as const, title: item.title, badge: item.status, item })),
    ...story.excluded.map((item) => ({ kind: "ruled_out" as const, title: item.title, badge: "Excluded", item })),
  ];
}
