# 09 · A journey is a replayable list of actions, and changes are computed

## Context

Reviewers need to know why results change. A scripted “after” screen would not show how the new result was produced.

## Decision

- A journey is an ordered list of actions: describe, correct, set availability, verify a credential or choose a ranking policy. Each action creates a profile and reruns the same pipeline. The same actions always give the same result.
- Each check records the fields it used. Comparing steps shows which field changed and which checks flipped.
- Case B uses ordinary words (“I can no longer volunteer online”). The app calculates the before-and-after results. Scenario controls add actions to the same journey. The change box comes filled with Case B: apply it as it is, or write a different change, which is read the same way.
- Results appear only after the volunteer sends a request. Empty result pages link back to it.
- After the request, the journey is one page that shows one step at a time (heard, checked, matches, change), with Back and Next. After each run, a short checklist ticks through what the engine did, with this run's counts: what it found, how many roles it checked and on what, how many matched. The engine takes milliseconds, so the checklist is held for about a second so a person can see it. Nothing is computed during the pause. The first step then gives the result in one line: roles checked and matches found. Every step reads the same run.

## Alternatives

- **Run Case A on load.** Results would appear before anyone asked for them.
- **One page per step.** Each result was a page away from what caused it.
- **Every step stacked on one page.** Tried first: a newcomer saw too much at once and could not tell where one step ended and the next began.
- **Keep the journey in browser storage.** It would store the volunteer's statement in the browser, so a reload starts again instead.

## In the code

`brokerage/simulation.py` (`Session`, `compare`), `brokerage/changes.py` (`transition_view`), `frontend/src/state/BrokerProvider.tsx`, `frontend/src/features/journey/MatchJourney.tsx`.
