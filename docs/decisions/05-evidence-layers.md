# 05 · Keep evidence layers apart: said, inferred, recorded, derived

## Context

The data model must track each value's source to prevent unsupported claims. A listing that says “Tue daytime · 1 mile” gives a distance, but does not say “in person”.

## Decision

- The app keeps four layers separate: **what the volunteer said**, **what the system understood**, **what the listing says**, and **what the system inferred**.
- Every volunteer value records its source and supporting words. Unstated values remain UNKNOWN. There is no default.
- Listing attributes are labelled `record`, `derived`, `not_recorded` or `not_applicable`, with the supporting quote. The original listing is kept verbatim.
- The app shows one allowed inference: a travel limit means the volunteer can attend in person. It no longer assumes that “can't travel” means online work is fine.
- Explanations do not present inferences as provider facts. A listing that only says “1 mile” is described as “1 mile away”, not “in person”.
- Later statements update the profile. Case B changes Case A. It is not a new person.

## Consequences

- The coordinator sees every assumption a check relied on, and the panel can inspect all four layers side by side.

## In the code

`brokerage/domain.py` (`Requirement`, `Attribute`, `Evidence`), `brokerage/catalogue.py` (`parse_opportunity`), `brokerage/interpret.py`, `brokerage/explanation.py`.
