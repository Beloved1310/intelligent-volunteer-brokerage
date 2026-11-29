# 03 · A missing fact is never a pass

## Context

Listings often omit details, such as distance. Treating a blank as a pass could lead to an unsafe referral.

## Decision

- Every hard check returns **PASS**, **FAIL** or **UNKNOWN**. UNKNOWN keeps the role visible as *needs confirmation*, but never counts as confirmed.
- “None listed” records what the listing says; it does not prove that no requirement exists.
- A volunteer can *claim* a credential; only a coordinator can mark it *verified*. Unknown clearance means it needs checking, not that the volunteer lacks it.
- Every UNKNOWN says who can resolve it: **check with the organisation** for listing gaps, or **ask the volunteer** about credentials or flexibility.
- Every role is checked, so exclusions show the failed check.

## Alternatives

- **Treat missing as pass, or hide uncertain roles.** The first is unsafe; the second hides roles a coordinator could confirm in one phone call.

## Consequences

- Some good roles arrive as "needs confirmation" rather than "confirmed". That is the honest answer, and ranking can prefer confirmed roles (see [06](06-explicit-ranking-policy.md)).

## In the code

`brokerage/feasibility.py`, `brokerage/uncertainty.py`, `brokerage/decision_support.py`.
