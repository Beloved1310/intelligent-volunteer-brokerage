# 08 · Each audience gets its own payload, shaped on the server

**Status:** Accepted · **Brings together:** D-38, D-49, D-88, D-89

## Context

A volunteer shouldn't see concept names, weights or identifiers. A coordinator shouldn't see the volunteer's raw words. The panel needs to see everything to judge the design.

## Decision

- The engine shapes three payloads separately: **volunteer**, **coordinator** and **panel**.
  - *Volunteer:* plain sentences about what was understood and what is unsure, up to three suggestions and next steps.
  - *Coordinator:* the interpreted needs without the raw statement, every check, what to confirm and who to ask, and the roles ruled out.
  - *Panel:* everything, plus the decision trace and the evidence layers.
- The top bar has one heading per audience, and each screen reads only its own payload. Only the coordinator's page can record a credential as verified.

## Alternatives

- **One full payload, filtered in the browser.** The separation would then exist only in the client.

## Consequences

- **The audience is not enforced.** There is no sign-in, so a request chooses its audience, and the page asks for all three at once. That is fine for fictional data and a single demonstrator; tying audiences to signed-in roles is the first production change.
- Tests prove the coordinator payload never contains the volunteer's words, and the volunteer payload contains no internals.

## In the code

`brokerage/views.py` (`present`), `brokerage/simulation.py` (`Step.to_dict`), `tests/test_nfr.py` (`NFR12_Privacy`, `NFR13_Usability`).
