# 03 · A missing fact is never a pass

## Context

Listings often omit details, such as distance. Treating a blank as a pass could lead to an unsafe referral.

## Decision

- Every hard check returns **PASS**, **FAIL** or **UNKNOWN**. UNKNOWN keeps the role visible as *needs confirmation*, but never counts as confirmed.
- “None listed” records what the listing says. It does not prove that no requirement exists.
- A volunteer can *claim* a credential, but only a coordinator can mark it *verified*. Unknown clearance means it needs checking, not that the volunteer lacks it.
- Every UNKNOWN says who can resolve it: **check with the organisation** for listing gaps, or **ask the volunteer** about credentials or flexibility.
- Every role is checked, so exclusions show the failed check.
- **Saying both is unknown, not a guess.** When one statement says a thing and its opposite ("Online is fine. I can't volunteer online."), neither wins. The fact stays UNKNOWN, both quotes are kept, and the volunteer is asked which is right. This covers days and times, online and in person, and clearance. An exception is not a conflict ("weekdays, but not Wednesday"). A change word ("no longer", "now", "actually") makes it an update, so the later words win, as they do between steps of the journey (Case B).
- **A travel time is not converted to miles.** "A 10 minute drive" is heard as a travel limit, but the limit stays UNKNOWN and becomes a check for each in-person role.
- **A listing that contradicts itself is unknown too.** A record that says "online" and also "in person", or "online" and a distance, gets no mode: both quotes are kept and the organisation is asked. "Online or in person" is a choice, not a contradiction, so either mode the volunteer can do passes. A record with several days keeps them all: free on every day passes, on none fails, on some asks the organisation whether that is enough.

## Alternatives

- **Treat missing as pass, or hide uncertain roles.** The first is unsafe. The second hides roles a coordinator could confirm in one phone call.
- **Let the last words win when a volunteer says both.** Simple, but it silently drops a role the volunteer may well be able to do, with nothing to show why.

## Consequences

- Some good roles arrive as "needs confirmation" rather than "confirmed". That is the honest answer, and ranking can prefer confirmed roles (see [06](06-explicit-ranking-policy.md)).

## In the code

`brokerage/feasibility.py`, `brokerage/uncertainty.py`, `brokerage/decision_support.py`. Saying both: `Requirement.conflict` in `brokerage/domain.py`, `_said_both` in `brokerage/interpret.py`, and the `said_both` scenario in `data/scenarios.json`. Listings: `Attribute.conflict` and `_when_attributes` in `brokerage/catalogue.py`, tested in `tests/test_listing_data.py`.
