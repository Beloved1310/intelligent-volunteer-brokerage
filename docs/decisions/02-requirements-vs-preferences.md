# 02 · Hard requirements and soft preferences are different things

## Context

“I can only do weekday evenings” is a requirement. “Ideally, something digital” is a preference. Requirements decide whether a role is possible. Preferences affect its rank. A single score could let a preference outweigh a requirement.

## Decision

- **Requirements are hard checks:** availability, delivery mode, distance, eligibility and excluded activities. A role that fails one is excluded, whatever its fit.
- **Preferences affect rank only:** activity interests and preferred mode. Words such as “ideally” or “if possible” halve a preference's weight and remain as evidence.
- **The same topic can be either.** “I can't do online” sets a requirement, but “I'd prefer online” sets a preference.
- **Distance is a hard check.** Online roles do not rank higher just because they have no distance.
- **Times nest:** "daytime" covers morning and afternoon.
- **A "no" applies to the phrase it governs, not the whole sentence.** A refusal just before an activity ("I can't do group work", "no group work", "not in a group") or just after it ("group work isn't for me") rules it out, as "I don't want" always did. A contrast ("one to one rather than in a group") only stops the phrase counting as a wish: it is a preference, not a refusal. Phrases that only look negative ("I don't mind group work", "not only one to one") stay wishes. Listings are read the same way, so "a small group rather than individual participants" is not one to one support.

## Alternatives

- **One combined score.** Simpler, but it hides the trade-off and can rank an impossible role first.
- **A negation word anywhere in the clause rules out everything in it.** This was the old behaviour for phrases like "don't want". It lost because "I want digital support and don't want group work" ruled out both.

## Consequences

- Negation is still matched by listed phrasings within a few words of the phrase. An unusual "no", such as "groups drain me", is read as a mention of group work and still needs a person to read what was heard.
- “I can't travel” rules out in-person roles but says nothing about online work. The system no longer assumes otherwise (see [05](05-evidence-layers.md)).

## In the code

`brokerage/interpret.py` (reading each kind), `brokerage/concepts.py` (`phrase_polarity`, `find_affirmed`), `brokerage/feasibility.py` (hard checks), `brokerage/relevance.py` (fit).
