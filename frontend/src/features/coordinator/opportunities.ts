// The opportunities a coordinator can pick from, in the order the engine gave them:
// matched first (by rank), then possible but not recommended (each says why), then ruled out.
// Grouping only. Every status and reason comes from the coordinator payload.
import type { CoordinatorRec, CoordinatorStep } from "@/lib/types";

type Output = CoordinatorStep["output"];
type Possible = Output["feasible_not_recommended"][number];
type RuledOut = Output["infeasible"][number];

export type Opportunity =
  | { kind: "match"; title: string; badge: string; item: CoordinatorRec }
  | { kind: "possible"; title: string; badge: string; item: Possible }
  | { kind: "ruled_out"; title: string; badge: string; item: RuledOut };

export const GROUPS: { kind: Opportunity["kind"]; title: string }[] = [
  { kind: "match", title: "Matched for this volunteer" },
  { kind: "possible", title: "Possible, but not recommended" },
  { kind: "ruled_out", title: "Ruled out" },
];

export function opportunitiesOf(output: Output): Opportunity[] {
  return [
    ...output.recommendations.map((item) => ({ kind: "match" as const, title: item.title, badge: item.status, item })),
    ...output.feasible_not_recommended.map((item) => (
      { kind: "possible" as const, title: item.title, badge: item.status, item })),
    ...output.infeasible.map((item) => ({ kind: "ruled_out" as const, title: item.title, badge: item.status, item })),
  ];
}
