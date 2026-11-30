# Core decisions

Twelve decisions explain how the prototype works, why each choice was made, and where it appears in the code.

| # | Decision | In one line |
|---|---|---|
| [01](01-rules-not-ai.md) | Rules, not AI | Deterministic rules and a readable concept map, so every match can be traced. |
| [02](02-requirements-vs-preferences.md) | Requirements vs preferences | Hard requirements decide what's possible. Preferences only rank. |
| [03](03-missing-is-never-a-pass.md) | Missing is never a pass | PASS, FAIL or UNKNOWN, and every UNKNOWN says who must confirm it. |
| [04](04-relevance-and-feasibility.md) | Relevance and feasibility | "Is it what they want?" and "is it possible?" are kept separate. |
| [05](05-evidence-layers.md) | Evidence layers | What was said, inferred, recorded and derived are never mixed. |
| [06](06-explicit-ranking-policy.md) | Explicit ranking policy | Ranking is a policy written as data, and the other policy's answer is shown. |
| [07](07-explanations-and-human-decision.md) | Explanations and human decision | Every sentence comes from evidence. The coordinator decides. |
| [08](08-audience-payloads.md) | Audience payloads | Volunteer, coordinator and panel each get their own payload. |
| [09](09-replayable-journey.md) | Replayable journey | A journey is a list of actions, and changes between steps are computed. |
| [10](10-evaluate-designed-behaviour.md) | Evaluate designed behaviour | Tests show it behaves as designed, not that it works in the real world. |
| [11](11-one-engine-thin-interface.md) | One engine, thin interface | All logic in one Python engine. The interface only renders. |
| [12](12-data-and-deployment.md) | Data and deployment | Validated JSON data, documented API, one Vercel deployment. |

## How to read them

Read 01–05 for the matching approach, 06–10 for ranking and evaluation, and 11–12 for implementation and deployment.

Code comments and tests cite decisions by number. For example, “decision 08” links to [08-audience-payloads.md](08-audience-payloads.md).

## Adding a decision

- Update a decision when its rationale changes.
- Add a numbered file and table row for a new core decision.
- Record small changes in the commit message.
- Keep each decision to about one screen.
