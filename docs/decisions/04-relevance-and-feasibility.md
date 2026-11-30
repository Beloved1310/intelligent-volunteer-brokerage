# 04 · Relevance and feasibility are separate

## Context

“Is this role a good fit?” and “Can the volunteer take it up?” are different questions. Keeping them separate shows when a suitable role still needs a requirement checked.

## Decision

- **Retrieval suggests. It does not decide.** A role becomes a candidate when its activity matches a concept the volunteer named.
- **A recommendation must match the requested work.** Concepts describe an activity, format or audience (`kind` in `data/concepts.json`). If the volunteer names an activity, a role linked only by format or audience is not recommended. It is labelled “Matches how, not what” and shown to the coordinator as possible but not recommended. If no activity is named, format can be used. The list can contain fewer than three roles. Weak matches do not fill empty spaces. This rule removed Youth reading mentor from Case B because it matched only “one to one”. Another retriever could replace the current one, but all suggestions still go through the same checks.
- **Relevance** (strong, weak, matches how not what, or none) and **feasibility** (confirmed, needs checking or excluded) are separate objects in the domain model.
- The **match level** combines both results into one of five: strong fit and feasible, weak fit and feasible, relevant but uncertain, relevant but infeasible, or not relevant. Ranking orders the first three and does not change the level.
- A recommendation shows **fit** and **status** as two separate labels.

## Alternatives

- **One combined category.** It would hide relevant roles that are not currently possible.

## Consequences

- Case B shows the point: *Digital access buddy* is still strongly relevant, but no longer feasible once online is ruled out.

## In the code

`brokerage/domain.py` (`MatchEvaluation`), `brokerage/vocabulary.py` (`match_level_of`), `brokerage/retrieval.py`, `brokerage/pipeline.py`.
