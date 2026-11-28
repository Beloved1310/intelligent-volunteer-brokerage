# 05 · Keep evidence layers apart: said, inferred, recorded, derived

**Status:** Accepted · **Brings together:** D-2, D-10, D-12, D-13, D-22, D-25, D-29, D-36, D-37, D-48, D-70

## Context

"Do not silently infer critical facts" can only be enforced if the data model knows where every value came from. A listing that says "Tue daytime · 1 mile" gives a distance but never says "in person"; presenting "in person" as the provider's words would be an invented fact.

## Decision

- Four layers are never mixed: **what the volunteer said**, **what the system interpreted**, **what the record says**, and **what the system derived**.
- Every volunteer value is a fact with a source (stated, inferred, corrected or verified) and the quoted words behind it. A value that is not stated is UNKNOWN; there is no default.
- Every listing attribute is labelled `record`, `derived`, `not_recorded` or `not_applicable`, and keeps its quote. The provider's record is also kept verbatim.
- One inference is allowed, and it is always shown: a travel limit implies the volunteer can attend in person. An inference that most volunteers wouldn't mean ("can't travel" → "online is fine") was removed rather than labelled.
- Explanations never state a derived fact as the provider's: a role whose record gives only "1 mile" is described as "1 mile away", not "in person".
- A later statement updates the earlier profile rather than replacing it, so Case B is a change to Case A, not a new person.

## Consequences

- The coordinator sees every assumption a check relied on, and the panel can inspect all four layers side by side.

## In the code

`brokerage/domain.py` (`Requirement`, `Attribute`, `Evidence`), `brokerage/catalogue.py` (`parse_opportunity`), `brokerage/interpret.py`, `brokerage/explanation.py`.
