# 06 · Ranking is an explicit policy, and the other answer is shown

**Status:** Accepted · **Brings together:** D-5, D-27, D-33, D-40, D-68, D-71

## Context

Should a confirmed but weaker fit rank above a stronger fit that still needs a check? There is no objective answer. A hidden weighting would make that choice without anyone seeing it.

## Decision

- Ranking is a **policy written as data** (`data/ranking_policy.json`): the order of the fit-and-feasibility bands, then the same tie-breaks for every policy. The file is validated, and it refuses criteria the code doesn't know.
- Two policies: **Confirmed first** (the default; safer for referral) and **Fit first**.
- The other policy's order is always shown next to the current one, computed from the same evaluations without re-checking anything, with the trade-off stated as "a policy choice, not an objective truth".
- A fit score is never shown without its breakdown, for example "0.67 = one to one support 1/1.5".
- At most three recommendations, and the list is never padded to reach three.

## Alternatives

- **A learned or tuned score.** There is no outcome data to learn from, and it would hide the trade-off.

## Consequences

- The default policy was chosen for safety without user research. Coordinators should choose it.

## In the code

`brokerage/ranking.py` (`order`, `rank`), `brokerage/simulation.py` (`policy_alternative`), `data/ranking_policy.json`.
