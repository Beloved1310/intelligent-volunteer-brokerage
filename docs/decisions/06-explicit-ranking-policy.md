# 06 · Ranking is an explicit policy, and the other answer is shown

## Context

Should a confirmed but weaker fit rank above a stronger fit that still needs checking? There is no single right answer. Hidden weights would conceal the choice.

## Decision

- Ranking is a **policy in data** (`data/ranking_policy.json`). It orders fit and feasibility bands, then applies the same tie-breaks. The file is validated and rejects unknown criteria.
- Two policies: **Confirmed first** (the default, and safer for referral) and **Fit first**.
- The app shows the other policy's order beside the current one. Both use the same checks. The page states why Confirmed first is the default: a fully confirmed role can be referred now.
- Fit scores always include a breakdown, such as “0.67 = one-to-one support 1/1.5”.
- The app recommends up to three roles. It does not pad the list.

## Alternatives

- **A learned or tuned score.** There is no outcome data to learn from, and it would hide the trade-off.

## Consequences

- The default policy was chosen for safety without user research. Coordinators should choose it.
- **Case B shows the trade-off.** Confirmed first ranks Digital skills facilitator above Form-filling volunteer. The first is a weaker fit but has no open checks. The second is a stronger fit with distance to confirm. Fit first reverses them. Both orders are defensible, so the page shows both.

## In the code

`brokerage/ranking.py` (`order`, `rank`), `brokerage/simulation.py` (`policy_alternative`), `data/ranking_policy.json`.
