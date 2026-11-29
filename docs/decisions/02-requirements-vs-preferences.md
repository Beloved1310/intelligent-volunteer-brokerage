# 02 · Hard requirements and soft preferences are different things

## Context

“I can only do weekday evenings” is a requirement. “Ideally, something digital” is a preference. Requirements decide whether a role is possible; preferences affect its rank. A single score could let a preference outweigh a requirement.

## Decision

- **Requirements are hard checks:** availability, delivery mode, distance, eligibility and excluded activities. A role that fails one is excluded, whatever its fit.
- **Preferences affect rank only:** activity interests and preferred mode. Words such as “ideally” or “if possible” halve a preference's weight and remain as evidence.
- **The same topic can be either.** “I can't do online” sets a requirement; “I'd prefer online” sets a preference.
- **Distance is a hard check.** Online roles do not rank higher just because they have no distance.
- **Times nest:** "daytime" covers morning and afternoon.

## Alternatives

- **One combined score.** Simpler, but it hides the trade-off and can rank an impossible role first.

## Consequences

- “I can't travel” rules out in-person roles but says nothing about online work. The system no longer assumes otherwise (see [05](05-evidence-layers.md)).

## In the code

`brokerage/interpret.py` (reading each kind), `brokerage/feasibility.py` (hard checks), `brokerage/relevance.py` (fit).
