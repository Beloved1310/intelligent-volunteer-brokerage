# 03 · A missing fact is never a pass

**Status:** Accepted · **Brings together:** D-4, D-15, D-28, D-39, D-55, D-67, D-69

## Context

Real listings have gaps, such as "distance not recorded". A basic filter treats a blank as a pass, and that is how unsafe referrals happen.

## Decision

- Every hard check returns **PASS**, **FAIL** or **UNKNOWN**. UNKNOWN keeps a role visible, labelled *needs confirmation*, but it can never count as confirmed.
- "None listed" for a requirement is recorded as the record's words, not as proof that no requirement exists.
- A volunteer can *claim* a credential; only a coordinator can mark it *verified*. An unknown clearance reads "needs confirmation; it does not mean they lack valid clearance".
- Every UNKNOWN carries the action that resolves it, phrased as who must answer: **check with the organisation** (gaps in the listing) or **ask the volunteer** (their credentials or flexibility). Each item completes "Before referral, confirm…".
- Every opportunity is checked, so every exclusion shows its real failed check.

## Alternatives

- **Treat missing as pass, or hide uncertain roles.** The first is unsafe; the second hides roles a coordinator could confirm in one phone call.

## Consequences

- Some good roles arrive as "needs confirmation" rather than "confirmed". That is the honest answer, and ranking can prefer confirmed roles (see [06](06-explicit-ranking-policy.md)).

## In the code

`brokerage/feasibility.py`, `brokerage/uncertainty.py`, `brokerage/decision_support.py`.
