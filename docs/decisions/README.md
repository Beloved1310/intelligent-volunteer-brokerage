# Core decisions

Twelve decisions shape this prototype. Each file is short enough to read in a couple of minutes, and says what was decided, why, what was rejected, and where it lives in the code.

| # | Decision | In one line |
|---|---|---|
| [01](01-rules-not-ai.md) | Rules, not AI | Deterministic rules and a readable concept map, so every match can be traced. |
| [02](02-requirements-vs-preferences.md) | Requirements vs preferences | Hard requirements decide what's possible; preferences only rank. |
| [03](03-missing-is-never-a-pass.md) | Missing is never a pass | PASS, FAIL or UNKNOWN, and every UNKNOWN says who must confirm it. |
| [04](04-relevance-and-feasibility.md) | Relevance and feasibility | "Is it what they want?" and "is it possible?" are kept separate. |
| [05](05-evidence-layers.md) | Evidence layers | What was said, inferred, recorded and derived are never mixed. |
| [06](06-explicit-ranking-policy.md) | Explicit ranking policy | Ranking is a policy written as data, and the other policy's answer is shown. |
| [07](07-explanations-and-human-decision.md) | Explanations and human decision | Every sentence comes from evidence; the coordinator decides. |
| [08](08-audience-payloads.md) | Audience payloads | Volunteer, coordinator and panel each get their own payload. |
| [09](09-replayable-journey.md) | Replayable journey | A journey is a list of actions, and changes between steps are computed. |
| [10](10-evaluate-designed-behaviour.md) | Evaluate designed behaviour | Tests show it behaves as designed, not that it works in the real world. |
| [11](11-one-engine-thin-interface.md) | One engine, thin interface | All logic in one Python engine; the interface only renders. |
| [12](12-data-and-deployment.md) | Data and deployment | Validated JSON data, documented API, one Vercel deployment. |

## How to read them

Start with 01 to 05: they are the brokerage idea itself. 06 to 10 are how it is ranked, explained, shown and tested. 11 and 12 are how it is built and delivered.

Each file lists the earlier entry numbers it brings together (D-1 to D-92). Code comments and tests still cite those numbers, so a "D-89" in the code leads to the core file that lists it. The original, entry-by-entry log was retired to keep this folder to the decisions that matter. It is in git history as `docs/DECISIONS.md` (last in commit `cd56024`).

## Adding a decision

- A change that refines a core decision: update that file.
- A genuinely new core decision: add `13-…md` and a row above.
- Smaller choices (styling, tooling, one-off fixes) don't need a file; the commit message is enough.
- Keep each file to about one screen.
