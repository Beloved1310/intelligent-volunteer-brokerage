# An intelligent volunteer broker (TeamKinetic × NTU KTP exercise)

A small, inspectable prototype of a broker that sits between what a volunteer wants and can realistically do, and what an organisation actually needs. It doesn't just recommend opportunities that sound relevant. It recommends ones with enough supporting evidence to be worth pursuing, and says clearly what remains uncertain.

The engine, the command line and the tests need Python 3.9 or later and the standard library only. There's no account, API key or AI service. The interface is a Next.js app in [frontend/](frontend/), which needs Node 18.18 or later to build once.

## Run it

```
cd frontend && npm install && npm run build && cd ..   # once: build the interface
python app.py                 # the interactive demonstration, at http://127.0.0.1:8000
python run.py --both          # Case A, Case B, and what changed between them (command line)
python -m unittest discover tests -v
python evaluate.py -v         # eight designed-behaviour tests and every scenario's stated outcomes
```

## The interactive demonstration

One page per step of the story, in the order of the brief. A top navigation bar, "Step n of 8", Previous/Next buttons and a slim journey strip (**Undo**, **Start over**) appear on every page, and the journey carries across pages. A short footer gives a one-line summary, **Journey** and **Behind the scenes** dropdowns, and the small print. Detail opens on request, so each page leads with the answer:

1. **Where the idea comes from:** my own experience of trying to volunteer after moving to the UK. It's framed as the starting point, not a claim about every volunteer.
2. **What the volunteer wants to contribute:** the supplied Case A statement, which you can edit.
3. **What the broker understood:**
   - hard requirements, preferences and uncertain information
   - for each value, whether it came from the volunteer's words, was *assumed* from them, or was set with a control
   - controls to correct days and times, online and in person, travel distance, safeguarding status and preferences, after which the broker reruns
   - a comparison with the supplied case file, showing the one difference: how "ideally" is weighted
4. **How it found and checked opportunities:** roles found from what they involve, in both sides' words, and availability, mode, distance and eligibility checked for all seven records.
5. **Recommendations:** up to three, each with its fit, feasibility, evidence phrases, practical details, a reason, and anything still open. Switch between the **volunteer's view** and the **coordinator's view**. The ranking policy can be changed, the other policy's order is shown, and so are all the excluded and "feasible but not recommended" roles.
6. **What the coordinator needs to verify:** split into checks with the organisation and questions for the volunteer.
7. **When the volunteer can no longer volunteer online:** the supplied Case B, applied as a change. It shows before and after, which check flipped, what is still possible, what is incomplete, and what to do next.
8. **Limitations, and what to research before a pilot.**

A "Behind the scenes" menu holds a comparison with simple keyword search and the inspection tools (decision trace, evidence layers, design decisions and the designed-behaviour tests). [docs/DEMO.md](docs/DEMO.md) is the presenter's runbook.

### Working on the interface

```
python app.py                       # the API, on :8000
cd frontend && npm run dev          # the pages, on http://localhost:3000, with /api/* forwarded to :8000
npm run typecheck                   # strict: unused code is an error
npm run build && npm run check:browser   # with python app.py running: drives Chrome through the key flows
```

How `frontend/src` is laid out (enforced by `tests/test_nfr.py`):

| Folder | Holds | Rule |
|---|---|---|
| `lib/` | `api.ts` (the only network calls, with a timeout), `types.ts`, `actions.ts`, `format.ts` (display labels), `routes.ts` (the navigation model), `pageArt.ts` and `scenes.ts` (illustration content) | No React state, no components |
| `state/` | `BrokerProvider`: the journey, replayed on the server after each action. Actions queue on the latest intended journey; a failed run reports it and can be retried. | |
| `components/` | The shell (top navigation with `DropdownMenu`, journey strip, page header, previous/next, footer) and shared UI | Never imports a feature |
| `features/<section>/` | One folder per section | Renders server data; no matching logic, no domain lists, never keys on display wording |
| `app/**/page.tsx` | One thin page per route | Holds no state |

## The command line

`run.py` runs the supplied case files through **the same engine** as the interface (`brokerage/`). It uses each case file's structured fields as given, and cross-checks them against the interpreter's reading of the statement.

```
python run.py data/case_a.json
python run.py --both --compare --trace
python run.py data/case_a.json --set credentials.safeguarding_clearance=verified
python run.py data/case_a.json --set requirements.max_distance_miles=5
python run.py data/case_a.json --set 'requirements.modes=["in_person"]'   # this is Case B
python run.py data/case_b.json --policy fit_first                        # the main trade-off
python run.py --both --json
```

[sample_output/both_cases.txt](sample_output/both_cases.txt) is the output of `python run.py --both --compare --trace`. A test checks that it matches the current engine.

## How it works

The matching engine is in `brokerage/`, with one module per stage: interpret → retrieve → check feasibility → measure fit → assess uncertainty → rank → explain → coordinator decision support. The vocabulary (`data/concepts.json`), the ranking policy (`data/ranking_policy.json`), the seven records and both cases are all data. See [ARCHITECTURE.md](ARCHITECTURE.md) for the design, and [docs/DECISIONS.md](docs/DECISIONS.md) for every decision and the alternatives that were rejected.

`broker/` is the original prototype engine. Nothing uses it any more apart from its own tests (`tests/test_broker.py`). It is kept for reference and can be removed.

## Known limits

- **Fictional data:** seven fictional records and two supplied cases. The results show the logic behaves as designed, not that it matches well in the real world.
- **Small vocabulary:** the concept map is small and hand-written, and wording outside it is shown as "not used" rather than guessed.
- **Hand-set ranking:** the ranking policy and weights are design choices, not learned from data.
- **Incomplete records:** opportunity records are incomplete, and missing facts become checks.
- **No real integration:** there's no TeamKinetic integration, no authentication and no storage.
