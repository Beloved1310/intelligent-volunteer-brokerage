# Architecture: intelligent brokerage simulation

## What the system is

This is a brokerage engine that matches volunteers to opportunities. It is not a chatbot or a search box. A good recommendation has to be all three of these:

**RELEVANT + FEASIBLE + SUFFICIENTLY EVIDENCED**

The simulation is how a panel member experiences the engine. They act out a volunteer's journey, and at every step they can see how the system reached its answer. The interface (not built yet) is a thin layer on top of `brokerage.Session`, and all of the intelligence sits underneath it.

## Layers

```
 ┌──────────────────────────────────────────────────────────────────────┐
 │ Interface (next)       panel drives a journey; shows each stage       │
 ├──────────────────────────────────────────────────────────────────────┤
 │ simulation.py  Session: describe / correct / verify / set_policy      │
 │                every action -> new profile -> rerun -> Step + diff    │
 ├──────────────────────────────────────────────────────────────────────┤
 │ interpret.py   statement (+ earlier profile) -> VolunteerProfile      │  stages 1-3, 5
 │ pipeline.py    profile x catalogue -> BrokerageResult                 │
 │   ├ knowledge.py    concept map; opportunity concepts                 │  stage 4
 │   ├ relevance.py    preference ↔ concept bridges, fit, conflicts      │  stage 4
 │   ├ feasibility.py  hard checks: PASS / FAIL / UNKNOWN                │  stages 6-7
 │   └ ranking.py      category = relevance x feasibility; policy bands  │  stages 8-9
 │ explain.py     volunteer view, coordinator view, rank reasons, JSON   │  stages 10-11
 ├──────────────────────────────────────────────────────────────────────┤
 │ model.py       plain dataclasses shared by every layer                │
 │ data/          opportunities.json, scenarios.json                     │
 └──────────────────────────────────────────────────────────────────────┘
```

Each module depends only on the modules below it. None of them does any input or output except the catalogue loader, and every output can be serialised to JSON. That means an interface, a test or a script can drive the same engine without changing it.

## The twelve stages, mapped to code

| # | Stage | Where | How |
|---|---|---|---|
| 1 | Volunteer describes what they want | `Session.describe(statement)` | Plain text. A later statement updates the profile rather than replacing it. |
| 2 | Interpret into a structured representation | `interpret.interpret` | Rules applied at sentence, segment and clause level. Each value is a `Fact`: a value, its source (stated, inferred, corrected or verified) and the quoted words behind it. |
| 3 | Make the interpretation visible | `VolunteerProfile`, `present()["interpretation"]` | Every fact shows its evidence. Sentences that no rule used are listed in `unused` instead of being dropped quietly. |
| 4 | Find plausible roles despite different wording | `knowledge.CONCEPTS`, `relevance.assess_relevance` | Both sides map to shared concepts. A `Bridge` records the volunteer's words ("one to one") next to the listing's words ("individually"). |
| 5 | Separate hard requirements from preferences | `VolunteerProfile.facts` / `credentials` / `avoid` vs `preferences` | Availability, mode, distance, credentials and ruled-out activities are hard. Activity wishes are soft and weighted, and a hedge such as "ideally" halves the weight. |
| 6 | Check feasibility before ranking by fit | `feasibility.run_checks`, `pipeline.assess` | Any FAIL excludes the role, however relevant it is. |
| 7 | Mark missing facts as UNKNOWN | `feasibility.*` | A gap on either side (the listing or the volunteer) gives UNKNOWN, never a pass. A claimed DBS is UNKNOWN until a coordinator verifies it. |
| 8 | Rank | `ranking` | The category is decided by rules. The policy sets the order of the bands, and the sort key orders roles within a band. |
| 9 | Return up to three | `MAX_RECOMMENDATIONS` | The rest are listed as also viable, not relevant, or excluded, each with a reason. |
| 10 | Explain each recommendation with evidence | `explain.volunteer_view` | Built only from bridges and checks. |
| 11 | Coordinator view | `explain.coordinator_view` | Shows what is confirmed, what still needs checking, conflicts, assumptions (checks that rest on inferred or edited facts) and why each role ranks above the next. |
| 12 | Changed circumstances rerun the same logic | `Session` + `simulation.compare` | Each step records which fields changed, which roles entered or left, which checks flipped, and the field that caused each move. |

## Categories

| Category | Relevance | Feasibility |
|---|---|---|
| Strong fit | every preference met | every hard check PASS |
| Weaker but viable fit | some preferences met | every hard check PASS |
| Relevant but unconfirmed | some or all preferences met | at least one UNKNOWN, no FAIL |
| Feasible but not relevant | none met | no FAIL (listed, never recommended) |
| Excluded | any | at least one FAIL |

The ranking policy decides the main trade-off: does a confirmed partial fit come before an unconfirmed strong fit?
- `confirmed_first` (the default) puts confirmed roles first.
- `fit_first` puts stronger fits first.

Changing the policy is itself a simulation step, so the panel can see the effect.

## Design rules

1. **Never invent a fact.** If something wasn't said, its value is None and its check is UNKNOWN. An inference such as "a travel limit implies in person is possible" is labelled as inferred and shown to the coordinator as an assumption.
2. **Every output sentence comes from evidence:** a check's detail, a bridge, or a profile fact's quote.
3. **Hard before soft.** Feasibility is checked before relevance can affect the ranking.
4. **Everything can be inspected and corrected.** The panel can edit any interpreted field (`Session.correct`). The edit is marked `corrected`, and the rerun shows what it changed.
5. **No AI for show.** The engine uses no models, embeddings or external APIs. The concept map is a readable list that a person can extend.

## Relationship to the earlier CLI (`broker/`, `run.py`)

`broker/` is the earlier prototype, and it stays as it was for comparison, together with `baseline.py`. Three things were carried into `brokerage/`:
- the concept map, extended for volunteer-side wording
- three-valued checks
- the tiering trade-off

These parts are new:
- free-text interpretation with evidence and provenance
- the profile/fact model
- ruled-out activities and claimed-versus-verified credentials
- period containment (daytime covers morning)
- coordinator assumptions and rank reasons
- the session with causal diffs
- JSON output for an interface

## Known limits

- Days and times are interpreted separately, so "Monday mornings and Friday evenings" is read as every combination of {Mon, Fri} and {morning, evening}.
- The interpreter is rules-based and small. Wording outside its patterns ends up in `unused`, and the panel can correct the profile by hand.
- The weights, the halving for hedges and the order of the bands are design choices, not learned from data.
- The seven opportunities are fictional.

## Running it

```
python -m unittest discover tests -v     # 13 CLI tests + 24 brokerage tests
python simulate.py                       # list scripted journeys
python simulate.py case_a_to_b           # replay one, stage by stage
python simulate.py case_a_to_b --json    # the JSON an interface consumes
```

## Next: the interface

The interface should be a small local web app: a Python standard-library HTTP server that exposes `Session` as JSON, plus one static page. The page needs these panels:
- the volunteer's statement and any changes to it
- the interpretation, with an editable fact table
- the recommendations, with the volunteer view and the coordinator view side by side
- the excluded and not-relevant roles
- "what changed" after each step

The interface adds no logic of its own. It only calls `describe`, `correct`, `verify_credential` and `set_policy`, and renders `Step.to_dict()`.
