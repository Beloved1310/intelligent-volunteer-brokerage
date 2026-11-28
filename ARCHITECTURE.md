# Architecture: intelligent brokerage simulation

## What the system is

This is a brokerage engine that matches volunteers to opportunities. It is not a chatbot, a search box or a general assistant. A good recommendation has to be all three of these:

**RELEVANT + FEASIBLE + SUFFICIENTLY EVIDENCED**

The interface is a simulation. A panel member acts out a volunteer's journey, changes their circumstances, and inspects how each answer was reached. All of the intelligence sits in [brokerage/](brokerage/). The interface ([app.py](app.py) and the Next.js app in [frontend/](frontend/)) only renders what the engine returns.

*Why* each part is built this way, and which alternatives were rejected, is recorded in [docs/DECISIONS.md](docs/DECISIONS.md).

## The pipeline

Each stage is one module with one job, and each produces one domain object. [pipeline.py](brokerage/pipeline.py) composes them.

```
 VOLUNTEER INPUT            Session.describe(statement)                 simulation.py
   ↓
 NEED INTERPRETATION        interpret(statement, earlier needs)         interpret.py
   ↓
 VOLUNTEER REPRESENTATION   VolunteerNeeds  (Requirement, Preference, Evidence)   domain.py
   ↓
 OPPORTUNITY RETRIEVAL      Retriever.retrieve  -> Retrieval            retrieval.py      proposes
   ↓
 FEASIBILITY CHECK          check_feasibility   -> Feasibility          feasibility.py    decides
   ↓                                              (ConstraintCheck: PASS / FAIL / UNKNOWN)
 PREFERENCE FIT             assess_relevance    -> Relevance            relevance.py
   ↓
 UNCERTAINTY ASSESSMENT     assess_uncertainty  -> [Uncertainty]        uncertainty.py
   ↓                        match_level_of(relevance, feasibility)      domain.py
 RANKING                    rank                -> RankingDecision      ranking.py        orders
   ↓
 EXPLANATION                explain             -> Explanation          explanation.py
   ↓
 COORDINATOR DECISION       brief               -> CoordinatorBrief     decision_support.py
 SUPPORT
                            Recommendation = MatchEvaluation + Explanation + CoordinatorBrief
```

Around the pipeline:

| Module | Job |
|---|---|
| [concepts.py](brokerage/concepts.py) | The concept map from `data/concepts.json`: stems both sides' wording and finds the shared concepts, quoting the words found. |
| [catalogue.py](brokerage/catalogue.py) | The catalogue source (`CatalogueSource`, `JsonCatalogue`), and parsing each record into its two layers, with provenance on every attribute. |
| [paths.py](brokerage/paths.py) | Where `data/` is, so no module imports another just to find it. |
| [corrections.py](brokerage/corrections.py) | Applies one correction made in the controls. Kept apart from `interpret.py`, because a correction is nobody's words; invalid values are refused (D-78). |
| [schema.py](brokerage/schema.py) | Checks the case files and the catalogue against the JSON Schemas in `data/schemas/` when they are loaded, and names every problem it finds. Standard library only (D-80). |
| [simulation.py](brokerage/simulation.py) | A journey is a replayable list of actions. Every action produces new `VolunteerNeeds`, reruns the same pipeline, and records a diff that names its cause. |
| [views.py](brokerage/views.py) | Shapes a result for one audience (volunteer, coordinator or panel) and builds the decision trace and the four-layer evidence view. Formatting only. |
| [story.py](brokerage/story.py) | The panel's narrative: what the broker heard, how each role was checked, the recommendations, the A → B transition and live design examples. Formatting only. |
| [wording.py](brokerage/wording.py) | Plain-language text for volunteer values and their sources, shared by `views` and `story`. |
| [baseline.py](brokerage/baseline.py) | A naive keyword search on the same input, for comparison. |
| [claims.py](brokerage/claims.py) | Replays `data/scenarios.json` and checks each step's stated expectations, one registered checker per key. |
| [evaluation.py](brokerage/evaluation.py) | The evaluation panel: runs `data/evaluation_tests.json` and writes each test's *actual* behaviour from the system's output. |
| [service.py](brokerage/service.py) | The only entry point the presentation layer uses. |

The allowed dependencies are tested ([tests/test_nfr.py](tests/test_nfr.py), `NFR5_SeparationOfConcerns`):
- Relevance, feasibility and ranking cannot import one another. Only the pipeline composes them.
- `app.py` imports only `BrokerageService`.
- Every module must be assigned to a layer.

## Domain model ([domain.py](brokerage/domain.py))

| Model | What it is |
|---|---|
| `Evidence` | A piece of source text, plus where it came from: `volunteer_said`, `record_says`, or `scenario_control` (set by the panel, so it has no quote). |
| `VolunteerNeeds` | The volunteer representation: requirements, credentials, preferences, ruled-out activities, the verbatim statements, and any words no rule used. |
| `Requirement` | An interpreted hard requirement (availability, mode, travel limit) or a credential. It holds the value, how it was reached (stated, inferred, corrected or verified) and the volunteer's words. `None` means UNKNOWN. |
| `Preference` | An interpreted soft preference with a weight. It affects ranking, never feasibility. |
| `Opportunity` | The provider's `record`, verbatim, plus an `Attribute` for each structured field, with provenance (`record`, `derived`, `not_recorded` or `not_applicable`). |
| `Retrieval` | A proposal: whether to check this role, and why. |
| `ConstraintCheck` | One deterministic hard check: PASS, FAIL or UNKNOWN, with the needs and attributes it relied on, and the coordinator's action if it is UNKNOWN. |
| `Feasibility` | `confirmed`, `needs_checking` or `excluded`, plus the checks behind it. |
| `Relevance` | `strong`, `weak` or `none`: the preferences supported and not supported, conflicts, and the fit score. |
| `Uncertainty` | A missing fact (blocks referral) or an assumption (an inferred need or a derived attribute that a passing check relied on). |
| `MatchEvaluation` | Everything concluded about one opportunity, kept in separate parts: retrieval, relevance, feasibility, uncertainties, match level and (if viable) a `RankingDecision`. |
| `RankingDecision` | The policy, band and rank, and the reason this role sits above the next one. |
| `Explanation` | The grounded headline, match label, confirmation status, why it matches (in both sides' words), when and where, and the next step. |
| `CoordinatorBrief` | The verdict, eligibility, checks, outstanding facts, conflicts, assumptions, actions before referral, score breakdown, rank reason, and record-says versus system-derived evidence. |
| `Recommendation` | A ranked `MatchEvaluation` with its `Explanation` and `CoordinatorBrief`. |

### Principle 1: relevance, feasibility and ranking are separate

`Relevance` and `Feasibility` are computed independently. The match level is a pure function of the two (`match_level_of`), and ranking only orders roles. It never changes either dimension.

| Relevance \ Feasibility | confirmed | needs checking | excluded |
|---|---|---|---|
| **strong** | Strong match (strongly relevant and feasible) | Relevant, needs confirmation | Relevant, but not possible |
| **weak** | Feasible, weaker match | Relevant, needs confirmation | Relevant, but not possible |
| **none** | Not relevant | Not relevant | Not relevant |

- Only the first two columns are ranked.
- The ranking policy (`data/ranking_policy.json`) decides the main trade-off: whether a weak but confirmed match comes before a strong match that still needs checking. `confirmed_first` (the default) puts it first; `fit_first` puts it second.
- At most three roles are recommended, and the list is never padded.
- Every opportunity's feasibility is computed and shown, so every exclusion has its real reason. Feasibility can never make a role that isn't relevant into a recommendation.

### Principle 2: four layers of information are never mixed

| Layer | In the model | Example |
|---|---|---|
| What the volunteer said | `VolunteerNeeds.statements`, `Evidence(origin=volunteer_said)` | "I can't travel more than three miles" |
| What the system interpreted | `Requirement` / `Preference` values, each citing that evidence | travel limit = 3 miles (stated); in person = yes (**inferred**) |
| What the opportunity record says | `Opportunity.record`, `Attribute(provenance=record)` | "Tue daytime · 1 mile" → distance = 1 mile |
| What the system derived | `Attribute(provenance=derived)`, derived activity concepts | mode = in person (**derived** from "1 mile"); "Welcome visitors" → hospitality |

Explanations state only what the volunteer said or the record says. Anything inferred or derived is labelled as such, and is shown to the coordinator as an assumption. A value set with a scenario control carries `scenario_control` evidence with no quote, so nobody's words are invented. A test checks all of this (`test_four_layers_are_never_mixed`).

## The interactive demonstration

A Next.js app ([frontend/](frontend/)) with one route per section, in the order of the brief (D-72). Its static export is served by [app.py](app.py), which falls back to the original single page in [web/](web/) if the app hasn't been built. The words come from [data/demo_guide.json](data/demo_guide.json), and every result comes from the live run.

| # | Section | What it shows | Built by |
|---|---|---|---|
| 1 | Where the idea comes from | The personal motivation, framed as a starting point rather than a general claim. The product principle. The two sides the broker represents. | guide |
| 2 | What the volunteer wants to contribute | The supplied Case A statement (from `data/case_a.json`), which can be edited | `meta.cases` |
| 3 | What the broker understood | Hard requirements, preferences and uncertain information. Each value shows its **source** (the volunteer's words, *assumed* from them, set with a control, from the case file, or not stated) and the quote behind it, with a control to correct it. There's a note on the limits of phrase-matching, and a **cross-check with the supplied case file**. | `story.heard_view`, `cases.check_against_case` |
| 4 | How it found and checked | The roles considered, in both sides' words, and availability, mode, distance and eligibility for **all seven** records ("None listed" is shown as NONE LISTED, not PASS) | `story.story_view` |
| 5 | Recommendations | Up to three, each with fit, feasibility, evidence phrases, practical details, a reason and anything still open. There's a **volunteer / coordinator** switch, the ranking policy with the other policy's order, the trade-off in words, and all the excluded and "feasible but not recommended" roles. | `story.story_view`, `simulation.policy_alternative` |
| 6 | What the coordinator needs to verify | A table per recommendation: **check with the organisation** and **ask the volunteer** | `decision_support.who_to_ask` |
| 7 | Case B | The supplied Case B statement applied as a change. It shows before and after, the flipped check, what's still possible, what's incomplete, and next steps. | `story.transition_view` |
| 8 | Limitations and research | Seven limitations, each with a figure calculated from the data, and the research questions to answer before a pilot | guide, `service.catalogue_facts` |

Routes: `/` (1), `/input` (2), `/understood` (3), `/checked` (4), `/recommendations` (5), `/coordinator` (6), `/change` (7) and `/limits` (8). A "Behind the scenes" menu adds `/compare` (keyword search) and `/inspect/trace`, `/inspect/layers`, `/inspect/decisions` and `/inspect/tests`. The journey lives in one client-side provider, so it carries across routes. It isn't stored, so a reload starts again from Case A.

Inside `frontend/src`, only `lib/api.ts` calls the network. `lib/` holds types, action builders and the navigation model, with no React state. Each section is a folder in `features/`, and the route pages only compose them. Tests in `NFR5_SeparationOfConcerns` enforce these rules.

The page sends the journey (a list of actions) to `POST /api/run`. Each correction is just another action (`correct`, `set_availability`, `verify_credential`, `set_policy`), so correcting a value and saying it in words go through the same engine. The page makes no matching decision.

## Evaluation: does the logic behave as designed?

Two kinds of evaluation run, both from data: [brokerage/evaluation.py](brokerage/evaluation.py) runs the panel and [brokerage/claims.py](brokerage/claims.py) checks the scenario claims.

| | Purpose | Source |
|---|---|---|
| **Evaluation panel** | Eight tests of designed behaviour. For each: input, *expected* behaviour (written by a person), *actual* behaviour (written from the system's output), pass/fail, reason, and the test's known limitation, potential false positive, potential false negative and next research question. | `data/evaluation_tests.json` |
| **Scenario claims** | 71 claims across 11 demonstration scenarios, so that each demonstration does what it says. | `data/scenarios.json` |

The eight tests:

| # | Test | Designed behaviour that must hold |
|---|---|---|
| 1 | Semantic wording | "help people individually with technology" is linked to "individually … get online" (digital support), as a potential match |
| 2 | Hard constraint | "Online is not possible." → mode FAIL for Digital access buddy, which is still relevant but recommended at no rank |
| 3 | Missing information | Form-filling volunteer: distance UNKNOWN, never described as within the limit; coordinator asked to confirm |
| 4 | Eligibility uncertainty | Youth reading mentor: relevant but unconfirmed, "Needs confirmation"; confirm safeguarding clearance |
| 5 | Preference conflict | Digital skills facilitator: digital support supported, group-work conflict recorded, *not* excluded |
| 6 | Scenario change | Case A → B: the recommendation set changes, and the trace shows mode PASS → FAIL caused by `online` |
| 7 | No viable result | Sunday mornings only: "No suitable confirmed opportunity found.", with a reason for each role, and nothing forced |
| 8 | Evidence integrity | A listing added for this test only, with no day, mode or distance: every gap reported as unknown, and no day, mode or distance stated anywhere |

Three rules keep the panel honest:
- **Actual behaviour is never written by hand.** It comes from the run.
- **The panel can fail.** The tests change an expectation on purpose and check that the result is FAIL with a usable reason, and unknown claim keys are refused.
- **It claims no more than it shows.** The disclaimer states that these tests show behaviour *according to the designed model*, on fictional data, and not real-world accuracy or effectiveness.

`python evaluate.py` runs both evaluations and exits non-zero if any test or claim fails.

## Functional requirements, mapped to code

| FR | Where | How |
|---|---|---|
| 1 Capture needs | `Session.describe`; the volunteer view's input | Plain text. A later statement updates the needs rather than replacing them. |
| 2 Interpret needs | [interpret.py](brokerage/interpret.py) → `VolunteerNeeds` | Hard requirements, preferences and unknowns are kept separate. Inferences are labelled. Unused sentences are shown. |
| 3 Two-layer opportunities | `catalogue.parse_opportunity`, `Attribute` | The record is kept verbatim. Each attribute has provenance. A test checks the parser against the hand transcription. |
| 4 Plausible retrieval | [retrieval.py](brokerage/retrieval.py) | Concept matching on word stems, so "individually with technology" reaches "individually to get online". It proposes and never decides. |
| 5 Hard feasibility | [feasibility.py](brokerage/feasibility.py) | Availability, mode, distance, eligibility and ruled-out activities. A gap is UNKNOWN, never PASS. |
| 6 Preference fit | [relevance.py](brokerage/relevance.py) | Supported, not supported, conflicts. It never overrides a failed check. |
| 7 Ranking | [ranking.py](brokerage/ranking.py) | The policy and tie-breaks come from data. At most three, never padded. Each `RankingDecision` carries its reason. |
| 8 Explanation | [explanation.py](brokerage/explanation.py) | Built only from quoted evidence. For example: *"Strong fit because the listing says "individually" (one to one support) and "get online" (digital support), and it takes place Wednesday evening, online."* |
| 9 Uncertainty | [uncertainty.py](brokerage/uncertainty.py) | Every role is CONFIRMED, NEEDS CHECKING or EXCLUDED. Each missing fact comes with the action that resolves it. |
| 10 Coordinator support | [decision_support.py](brokerage/decision_support.py) | A `CoordinatorBrief` answering "what must I know before acting?". The coordinator decides. |
| 11 Scenario simulation | [simulation.py](brokerage/simulation.py), scenario controls | Case A → Case B is an input change. `compare()` names each change's cause and which dimension moved (relevance or feasibility). |
| 12 Traceability | `views.trace`, decision trace area | Every stage, in readable sentences. |
| 13 Baseline | [baseline.py](brokerage/baseline.py) | Keyword search on the same input. Its disagreements are explained from the brokerage's evidence. |
| 14 Testability | [tests/test_brokerage.py](tests/test_brokerage.py) | 44 tests by requirement, with no interface involved. |

## Non-functional requirements, mapped to code

| NFR | How it is met | Proved by (`tests/test_nfr.py`) |
|---|---|---|
| 1 Explainability | A grounded headline, why it matched, every check, a rank reason, and a score that is always shown with its breakdown. | `NFR1_Explainability` |
| 2 Evidence integrity | The four layers and one evidence vocabulary (supplied, derived, inferred, missing). A derived listing fact is never presented as the provider's. | `NFR2_EvidenceIntegrity` |
| 3 Uncertainty transparency | An invariant over every scenario step: no PASS rests on missing evidence, and every UNKNOWN reaches the coordinator with an action. | `NFR3_Uncertainty` |
| 4 Deterministic feasibility | A stand-in retriever that proposes everything changes no check and produces no recommendation without evidence of fit. | `NFR4_DeterministicFeasibility` |
| 5 Separation of concerns | One module per stage. The dependency table is tested. No logic in the page. | `NFR5_SeparationOfConcerns` |
| 6 Consistency | Identical replays. Catalogue order doesn't matter. No scenario-specific code. | `NFR6_Consistency` |
| 7 Inspectability | The trace answers what the system understood, checked and found, why roles were excluded or ranked higher, and what is uncertain. | `NFR7_Inspectability` |
| 8 Maintainability | Concepts, policy, opportunities and scenarios are data. New concepts and opportunities need no code change. | `NFR8_Maintainability` |
| 9 Extensibility | `Retriever` and `CatalogueSource` are interfaces that can be swapped. The concept map can be injected. | `NFR9_Extensibility` |
| 10 Safety | Eligibility that can't be established reads "Needs confirmation". A claim is not verification. The coordinator decides. | `NFR10_Safety` |
| 11 Performance | No infrastructure. About 1 ms per run, and about 20 ms for every scenario. | `NFR11_Performance` |
| 12 Privacy | Payloads are shaped per audience. The coordinator never receives the raw statement. Nothing is logged. | `NFR12_Privacy` |
| 13 Usability | The volunteer level is plain language. The panel level has everything. | `NFR13_Usability` |
| 14 Evaluation readiness | Eleven scenarios with 71 stated claims, checked by the tests, `evaluate.py` and the demo checklist. | `NFR14_EvaluationReadiness` |

## Design rules

1. **Never invent a fact.** If something wasn't said or recorded, the value is None and the check is UNKNOWN. Inferences are labelled and shown.
2. **Keep the four layers apart.** Said, interpreted, record says and derived are each marked in the model and in every view.
3. **Separate relevance, feasibility and ranking.** Retrieval proposes, checks decide, fit measures relevance, and ranking only orders.
4. **Every output sentence comes from evidence:** a check, a bridge between quoted words, or a record attribute.
5. **Support the coordinator; don't replace them.** Uncertainty always comes with an action, and verdicts leave the decision to a person.
6. **No AI for show, and no infrastructure for show.** The engine uses no models, embeddings, external APIs, authentication, database or cloud services.

## Not built, on purpose

The prototype deliberately leaves out: a chatbot or conversational agent, a generic AI assistant, authentication, payments, a TeamKinetic API integration, production infrastructure, a knowledge graph, an admin system and cloud deployment. The `Retriever` and `CatalogueSource` interfaces mark where an embedding retriever or real TeamKinetic data would plug in later (D-34, D-35).

## The supplied cases

This is a web application only; there is no command line (D-82). The interface opens on Case A's statement and applies Case B as a change, both read by the interpreter. [brokerage/cases.py](brokerage/cases.py) loads the case files (checked against their schema, D-80), and compares the interpreter's reading with each file's structured fields, field by field. The page shows the comparison under "Compared with the case file". The only difference is the weight of "ideally": 0.5 from the interpreter, 1.0 in the file.

## Known limits

- Days and times are interpreted separately, so "Monday mornings and Friday evenings" is read as every combination of those days and times.
- The interpreter and concept map are small and rule-based. Wording outside them is listed as *not understood*.
- The weights, the hedge halving and the order of the bands are design choices, not learned from data.
- The seven opportunities are fictional. The server is meant to run locally for a demonstration.
- All three audiences are shown on one page for the panel. In production, each would be tied to an authenticated role, and volunteer statements would be stored apart from opportunity data (D-38).
- The browser-side render check is a Node script run by hand. It isn't part of the test suite.

## Running it

```
(cd frontend && npm install && npm run build)   # once: build the interface
python app.py                            # the demonstration, at http://127.0.0.1:8000
python -m unittest discover tests -v     # the test suite
python evaluate.py -v                    # the evaluation panel and every scenario claim
```
