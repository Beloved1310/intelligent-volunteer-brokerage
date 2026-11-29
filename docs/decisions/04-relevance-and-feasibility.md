# 04 · Relevance and feasibility are separate

## Context

"This role is what they want" and "this role is possible for them" are different questions. Mixing them hides the most useful case for a coordinator: a role that would be a great fit but can't be taken up as things stand.

## Decision

- **Retrieval proposes, it never decides.** A role is a candidate only if it shares an activity concept with what the volunteer asked for.
- **A minimum bar: a recommendation must match the work the volunteer asked for.** Each concept is an activity, a format (one to one, group work) or an audience (adults, young people) (`kind` in `data/concepts.json`). If the volunteer named an activity, a role whose only links are format or audience is not put forward and gets the fit "Matches how, not what". It is never ranked or recommended, and the coordinator sees it under "possible, not recommended" with that reason. A volunteer who names no activity is still matched on format, since there is nothing better to go on. "Up to three" means up to three: a weak option never fills a slot. In Case B, Youth reading mentor (which matched only "one to one", with an unconfirmed safeguarding clearance) used to be third; now two roles are recommended. The retriever is an interface, so an embedding retriever could replace it, but its proposals still go through the same checks.
- **Relevance** (strong, weak, matches how not what, or none) and **feasibility** (confirmed, needs checking or excluded) are separate objects in the domain model.
- The **match level** is a pure function of the two: strongly relevant and feasible; feasible but weakly relevant; relevant but uncertain; relevant but infeasible; not relevant. Ranking orders the first three and never changes a level.
- A recommendation shows **fit** and **status** as two separate labels.

## Alternatives

- **One combined category.** Every layer would branch on it, and "relevant but not possible" would disappear.

## Consequences

- Case B shows the point: *Digital access buddy* is still strongly relevant, but no longer feasible once online is ruled out.

## In the code

`brokerage/domain.py` (`MatchEvaluation`, `match_level_of`), `brokerage/retrieval.py`, `brokerage/pipeline.py`.
