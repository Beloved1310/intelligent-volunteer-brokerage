# 04 · Relevance and feasibility are separate

**Status:** Accepted · **Brings together:** D-21, D-34, D-45, D-46, D-54, D-67

## Context

"This role is what they want" and "this role is possible for them" are different questions. Mixing them hides the most useful case for a coordinator: a role that would be a great fit but can't be taken up as things stand.

## Decision

- **Retrieval proposes, it never decides.** A role is a candidate only if it shares an activity concept with what the volunteer asked for. The retriever is an interface, so an embedding retriever could replace it, but its proposals still go through the same checks.
- **Relevance** (strong, weak or none) and **feasibility** (confirmed, needs checking or excluded) are separate objects in the domain model.
- The **match level** is a pure function of the two: strongly relevant and feasible; feasible but weakly relevant; relevant but uncertain; relevant but infeasible; not relevant. Ranking orders the first three and never changes a level.
- A recommendation shows **fit** and **status** as two separate labels.

## Alternatives

- **One combined category.** Every layer would branch on it, and "relevant but not possible" would disappear.

## Consequences

- Case B shows the point: *Digital access buddy* is still strongly relevant, but no longer feasible once online is ruled out.

## In the code

`brokerage/domain.py` (`MatchEvaluation`, `match_level_of`), `brokerage/retrieval.py`, `brokerage/pipeline.py`.
