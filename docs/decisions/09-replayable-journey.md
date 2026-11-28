# 09 · A journey is a replayable list of actions; changes are computed

**Status:** Accepted · **Brings together:** D-18, D-19, D-50, D-56, D-91, D-92

## Context

The panel needs to see *why* a result changed between steps, not only that it changed. A scripted "after" screen would show a result without producing one.

## Decision

- A journey is an ordered list of actions: describe, correct, set availability, verify a credential, set the policy. Each action produces a new profile and reruns the same pipeline. Nothing is changed in place, and the same actions always give the same result.
- Every check records the fields it relied on, so the difference between two steps names its cause: which checks flipped, and which changed field made them flip.
- Case B is applied as ordinary words ("I can no longer volunteer online"), and the before-and-after is computed, never scripted. The scenario controls add ordinary actions to the same journey.
- Nothing runs until the volunteer sends a request. Results pages show "Nothing to show yet" with a link back to the request, so every result traces to an input.

## Alternatives

- **Run Case A on load.** Results would appear before anyone asked for them.
- **Keep the journey in browser storage.** It would store the volunteer's statement in the browser, so a reload starts again instead.

## In the code

`brokerage/simulation.py` (`Session`, `compare`), `brokerage/story.py` (transition), `frontend/src/state/BrokerProvider.tsx`.
