# 02 · Hard requirements and soft preferences are different things

**Status:** Accepted · **Brings together:** D-5, D-14, D-16, D-17, D-24, D-25, D-68

## Context

"I can only do weekday evenings" and "ideally something digital" are not the same kind of statement. One decides whether a role is possible; the other decides how well it fits. A single weighted score would let a strong preference outweigh a requirement the volunteer cannot meet.

## Decision

- **Requirements are hard checks:** availability, delivery mode, travel distance, eligibility, and activities the volunteer rules out ("I don't want to work with children"). A role that fails one is excluded, whatever its fit.
- **Preferences only rank:** the kind of activity, and a preferred mode ("I'd prefer online"). Hedges such as "ideally" or "if possible" halve a preference's weight, and the hedge word is shown as evidence.
- **The same topic can be either.** "Online is fine" or "I can't do online" sets the hard mode requirement; "I'd prefer online" is a preference.
- **Distance is a hard check, not a tie-break.** An online role gets no ranking advantage from having no distance.
- **Times nest:** "daytime" covers morning and afternoon.

## Alternatives

- **One combined score.** Simpler, but it hides the trade-off and can rank an impossible role first.

## Consequences

- "I can't travel" rules out in person but says nothing about online. An earlier rule inferred "online is fine" from it; that was removed because the volunteer never said it (see [05](05-evidence-layers.md)).

## In the code

`brokerage/interpret.py` (reading each kind), `brokerage/feasibility.py` (hard checks), `brokerage/relevance.py` (fit).
