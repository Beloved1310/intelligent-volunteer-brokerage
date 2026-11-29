# 09 · A journey is a replayable list of actions; changes are computed

## Context

Reviewers need to know why results change. A scripted “after” screen would not show how the new result was produced.

## Decision

- A journey is an ordered list of actions: describe, correct, set availability, verify a credential or choose a ranking policy. Each action creates a profile and reruns the same pipeline. The same actions always give the same result.
- Each check records the fields it used. Comparing steps shows which field changed and which checks flipped.
- Case B uses ordinary words (“I can no longer volunteer online”). The app calculates the before-and-after results. Scenario controls add actions to the same journey. The change box comes filled with Case B: apply it as it is, or write a different change, which is read the same way.
- Results appear only after the volunteer sends a request. Empty result pages link back to it.
- After the request, the journey is one page. Each button reveals the next step underneath (heard, checked, matches, change), so cause and effect stay in view. Every step reads the same run.

## Alternatives

- **Run Case A on load.** Results would appear before anyone asked for them.
- **One page per step.** Each result was a page away from what caused it.
- **Keep the journey in browser storage.** It would store the volunteer's statement in the browser, so a reload starts again instead.

## In the code

`brokerage/simulation.py` (`Session`, `compare`), `brokerage/story.py` (transition), `frontend/src/state/BrokerProvider.tsx`, `frontend/src/features/journey/MatchJourney.tsx`.
