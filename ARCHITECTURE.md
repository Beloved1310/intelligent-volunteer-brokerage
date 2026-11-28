# Architecture: intelligent brokerage simulation

## What the system is

This is a brokerage engine that matches volunteers to opportunities. It is not a chatbot, a search box or a general assistant. A good recommendation has to be all three of these:

**RELEVANT + FEASIBLE + SUFFICIENTLY EVIDENCED**

The interface is a simulation. A panel member acts out a volunteer's journey, changes their circumstances, and inspects how each answer was reached. All of the intelligence sits in [brokerage/](brokerage/). The interface ([app.py](app.py), [web/](web/)) only renders what the engine returns.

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
| [knowledge.py](brokerage/knowledge.py) | Loads the concept map from `data/concepts.json`, provides the catalogue source (`CatalogueSource`, `JsonCatalogue`) and parses each record into its two layers. |
| [simulation.py](brokerage/simulation.py) | A journey is a replayable list of actions. Every action produces new `VolunteerNeeds`, reruns the same pipeline, and records a diff that names its cause. |
| [views.py](brokerage/views.py) | Shapes a result for one audience (volunteer, coordinator or panel) and builds the decision trace and the four-layer evidence view. Formatting only. |
| [baseline.py](brokerage/baseline.py) | A naive keyword search on the same input, for comparison. |
| [evaluation.py](brokerage/evaluation.py) | Replays `data/scenarios.json` and checks each step's stated expectations. |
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
- The feasibility of a role that isn't relevant is still computed and shown, but it can never make that role a recommendation.

### Principle 2: four layers of information are never mixed

| Layer | In the model | Example |
|---|---|---|
| What the volunteer said | `VolunteerNeeds.statements`, `Evidence(origin=volunteer_said)` | "I can't travel more than three miles" |
| What the system interpreted | `Requirement` / `Preference` values, each citing that evidence | travel limit = 3 miles (stated); in person = yes (**inferred**) |
| What the opportunity record says | `Opportunity.record`, `Attribute(provenance=record)` | "Tue daytime · 1 mile" → distance = 1 mile |
| What the system derived | `Attribute(provenance=derived)`, derived activity concepts | mode = in person (**derived** from "1 mile"); "Welcome visitors" → hospitality |

Explanations state only what the volunteer said or the record says. Anything inferred or derived is labelled as such, and is shown to the coordinator as an assumption. A value set with a scenario control carries `scenario_control` evidence with no quote, so nobody's words are invented. A test checks all of this (`test_four_layers_are_never_mixed`).

## The interface: a simulation that tells a story

The page opens with the brief's volunteer already run through the pipeline (scenario `volunteer_story`):

> "I want to help people one to one, ideally using the digital support skills I already have. I can only volunteer on weekday evenings. Online is fine, but I cannot travel more than three miles. I do not know if my safeguarding clearance is valid for a new role."

**Volunteer journey:** six steps, each built on the server.

| Step | Shows | Built by |
|---|---|---|
| 1. What we heard | **Requirements**: Availability *weekday evenings*; Mode *online or in person* (in person marked as assumed); Maximum travel *3 miles*; Eligibility *safeguarding status unknown*. **Preferences**: Activity *one to one support*; Interest *digital support*. Each comes with the words it was taken from. | `views.heard_view` |
| 2. Opportunities considered | Each role found from what it *involves*, with both sides' words ("you said *one to one*, the role says *individually*"), and the roles not considered | `views.story_view` |
| 3. Feasibility | Availability, mode, distance and eligibility for every candidate: PASS, FAIL or UNKNOWN, each with its reason | `views.story_view` |
| 4. Match reasoning | Preference match (✓ / ✗), evidence (quoted), conflicts and unknowns | `views.story_view` |
| 5. Recommendation | Up to three, each with **Match** (Strong fit / Partial fit), **Evidence** (one quoted sentence) and **Status** (Confirmed / Needs checking), shown separately | `explanation.py` |
| 6. Coordinator action | "Before referral, confirm…" for every unresolved check or conflict | `decision_support.confirm_list` |

**Change circumstance:** the prominent button sends *"I can no longer volunteer online."* (or *"…online again."*) through the same pipeline. The page then shows **"Your circumstances changed."**, the previous and new recommendations side by side, and *why the recommendation changed* (`views.transition_view`), all computed from the two results. Under *More circumstances* are the other controls (travel distance, availability, clearance and ranking policy) and every demonstration scenario.

**The other modes:**

| Mode | What it adds | Payload |
|---|---|---|
| Coordinator view | For each recommendation: why it was considered, why it ranked here, the evidence that supports the match (record says versus derived), what remains uncertain, and what must be confirmed, plus every check and a one-click "record as verified". It doesn't repeat the volunteer's explanation. | `coordinator` (no raw statement) |
| Compare with simple search | Keyword search against the brokerage on the same statement and the same records, argued as two lessons: **relevance ≠ feasibility** and **keyword matching ≠ intelligent brokerage** | `panel` baseline |
| Full decision trace | INPUT → INTERPRETATION → RETRIEVAL → FEASIBILITY → FIT → UNCERTAINTY → RANKING → EXPLANATION → DECISION SUPPORT, the four evidence layers, and the demo checklist | `panel` |
| Evaluation | The eight designed-behaviour tests, each with input, expected behaviour, actual behaviour, pass/fail and reason, plus its limits. Each test opens in the simulation. | `GET /api/evaluation` |

The page sends the journey (a list of actions) to `POST /api/run`. The server replays it once and returns the coordinator and panel payloads, each shaped separately. The page makes no matching decision: every sentence, status and reason comes from the server. [tests/test_story.py](tests/test_story.py) tests the story payloads, including that no engine module or page script contains an opportunity title.

## Evaluation: does the logic behave as designed?

[brokerage/evaluation.py](brokerage/evaluation.py) runs two kinds of evaluation, both from data:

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
| 3 Two-layer opportunities | `knowledge.parse_opportunity`, `Attribute` | The record is kept verbatim. Each attribute has provenance. A test checks the parser against the hand transcription. |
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

## Relationship to the earlier CLI (`broker/`, `run.py`)

The earlier prototype is unchanged, with its own 13 tests, and its presentation layer is not used. Three domain ideas were reused because they support the new architecture:
- the concept map, now data-driven and matched on stems
- three-valued checks
- the confirmed-first versus fit-first trade-off

The new design does not reuse:
- its single combined tier, which is now separate relevance and feasibility
- its dictionary records, which are now typed models with provenance
- its baseline module, which is now computed live per step

## Known limits

- Days and times are interpreted separately, so "Monday mornings and Friday evenings" is read as every combination of those days and times.
- The interpreter and concept map are small and rule-based. Wording outside them is listed as *not understood*.
- The weights, the hedge halving and the order of the bands are design choices, not learned from data.
- The seven opportunities are fictional. The server is meant to run locally for a demonstration.
- All three audiences are shown on one page for the panel. In production, each would be tied to an authenticated role, and volunteer statements would be stored apart from opportunity data (D-38).
- The browser-side render check is a Node script run by hand. It isn't part of the test suite.

## Running it

```
python app.py                            # the simulation, at http://127.0.0.1:8000
python -m unittest discover tests -v     # 13 CLI + 44 functional + 37 non-functional + 13 story + 12 evaluation tests
python evaluate.py -v                    # the evaluation panel and every scenario claim
python simulate.py volunteer_story       # the story, stage by stage, in the terminal
```
