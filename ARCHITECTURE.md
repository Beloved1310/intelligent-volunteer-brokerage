# Architecture: intelligent brokerage simulation

## What the system is

This is a brokerage engine that matches volunteers to opportunities. It is not a chatbot or a search box. A good recommendation has to be all three of these:

**RELEVANT + FEASIBLE + SUFFICIENTLY EVIDENCED**

The simulation is how a panel member experiences the engine. They act out a volunteer's journey and can switch between three levels of detail at any time:

- **Volunteer view:** plain language only. It shows what the system understood, what it's unsure of, its suggestions and the next steps.
- **Coordinator view:** decision support before a referral.
- **Panel inspection:** the full reasoning behind every result.

The interface ([app.py](app.py) and [web/](web/)) is deliberately thin. It sends the journey so far, as a list of actions, together with the audience, and displays what comes back. All of the intelligence sits in [brokerage/](brokerage/).

```
 Presentation  web/ (vanilla JS) ── POST /api/run {steps, audience} ──► app.py (stateless, stdlib)
                                                                        │ only via BrokerageService
 Service       service.py: meta · run(steps, audience) · evaluate
 Orchestration simulation.Session: describe · correct · verify_credential · set_policy
               every action -> new profile -> same pipeline -> Step + causal diff + baseline
               pipeline.broker(profile, catalogue, policy, retriever, concept map)
 Layers        interpret ─► retrieval ─► feasibility ─► relevance + ranking ─► explain
               (words ->     (PROPOSES     (DECIDES:      (fit, conflicts;        (per audience:
                needs)        candidates;   PASS/FAIL/     policy from data)       volunteer /
                              swappable)    UNKNOWN)                               coordinator / panel)
 Evaluation    evaluation.py (scenario expectations) · baseline.py (keyword search) · tests/
 Knowledge     knowledge.py: ConceptMap (from data), stem matching, CatalogueSource, record parser
 Model         model.py: plain dataclasses, evidence kinds, all serialisable to JSON
 Data          opportunities.json · concepts.json · ranking_policy.json · scenarios.json
```

Each layer depends only on the layers listed below it, and [tests/test_nfr.py](tests/test_nfr.py) enforces this by parsing every module's imports. The presentation layer imports nothing except `BrokerageService`.

*Why* each part is built this way, and which alternatives were rejected, is recorded in [docs/DECISIONS.md](docs/DECISIONS.md).

## Non-functional requirements, mapped to code

| NFR | Requirement | How it is met | Proved by (`tests/test_nfr.py`) |
|---|---|---|---|
| 1 | Explainability | Every recommendation has a headline built from quoted evidence, a list of why it matched, every check, and a rank reason. The fit score is never shown on its own: `score_breakdown` gives it as a sum of the preference weights that were supported. | `NFR1_Explainability` |
| 2 | Evidence integrity | One vocabulary on both sides: **supplied**, **derived**, **inferred** or **missing** (`model.EVIDENCE_KIND`). Every interpreted value and every listing attribute carries its kind. A derived listing fact can only appear next to the word "derived". | `NFR2_EvidenceIntegrity` |
| 3 | Uncertainty transparency | A gap gives UNKNOWN, never PASS. An invariant checks every step of every scenario: no PASS rests on a missing volunteer fact, an unverified credential or an unrecorded listing attribute. Every UNKNOWN reaches the coordinator with an action. | `NFR3_Uncertainty` |
| 4 | Deterministic feasibility | Retrieval *proposes* candidates and the checks *decide*. Even a stand-in retriever that proposes everything cannot change a check or produce a recommendation without evidence of fit ("proposed without evidence"). | `NFR4_DeterministicFeasibility` |
| 5 | Separation of concerns | There is one module per layer. Allowed imports are tested. The page script holds no matching logic, and even its editor vocabulary comes from the server. | `NFR5_SeparationOfConcerns` |
| 6 | Consistency | Replaying the same actions gives identical output, and the order of the catalogue doesn't matter. No module mentions a scenario. Case B changes exactly one field (`online`). | `NFR6_Consistency` |
| 7 | Inspectability | The trace answers what the system understood, checked and found, why roles were excluded, why one ranked higher, and what is uncertain. | `NFR7_Inspectability` |
| 8 | Maintainability | Concepts (`data/concepts.json`), the ranking policy (`data/ranking_policy.json`), opportunities and scenarios are all data. Adding an opportunity or a concept needs no code change, and the policy file is validated when it loads. | `NFR8_Maintainability` |
| 9 | Extensibility | `Retriever` and `CatalogueSource` are interfaces that can be swapped: today a `ConceptRetriever` and a `JsonCatalogue`, later an embedding retriever or a TeamKinetic or knowledge-graph source. The concept map can be injected. | `NFR9_Extensibility` |
| 10 | Safety | Eligibility that can't be established shows **"Needs confirmation"**. A volunteer's claim is not verification. Verdicts and a decision note make it clear the coordinator decides. | `NFR10_Safety` |
| 11 | Performance | Plain Python with no database, queue or framework. A run takes under 50 ms (in practice about 1 ms), and every scenario evaluates in under 2 s (in practice about 20 ms). | `NFR11_Performance` |
| 12 | Privacy | Payloads are shaped for each audience. The coordinator never receives the raw statement, only the needs taken from it. Volunteer and opportunity data are separate types and sources. Nothing is logged or stored. | `NFR12_Privacy` |
| 13 | Usability | The volunteer level shows no concept ids, weights, scores, policies or field names. The panel level shows everything. | `NFR13_Usability` |
| 14 | Evaluation readiness | Each behaviour has a scenario with stated expectations, checked by the tests, by `python evaluate.py` and by the *Demo checklist* tab. | `NFR14_EvaluationReadiness` |

## Functional requirements, mapped to code

| FR | Requirement | Where | How |
|---|---|---|---|
| 1 | Capture needs in natural language | `Session.describe`, the statement box in the interface | Plain text. The volunteer never sees TeamKinetic's terms. A later statement updates the profile rather than replacing it. |
| 2 | Interpret needs into hard requirements, preferences and unknowns | [interpret.py](brokerage/interpret.py), `explain.interpretation_view` | Every value is a `Fact` that records where it came from (stated, inferred, corrected or verified) and the quoted words behind it. Anything not said stays UNKNOWN. An inference ("a travel limit implies in person") is labelled and listed under *Unknown or uncertain*. Online or in person can be a hard constraint ("online is fine", "no longer online") or a preference ("I'd prefer online"). Sentences no rule used are shown as *not understood*. |
| 3 | Two-layer opportunity representation | `knowledge.parse_opportunity`, `model.Attribute` | Layer 1 is the provider's record, verbatim. Layer 2 is a set of attributes parsed from it, each marked `record`, `derived`, `not_recorded` or `not_applicable`. For example, "Tue daytime · 1 mile" never says "in person", so `mode=in_person` is **derived**. Explanations then say "1 mile away", not "in person", and the coordinator sees the derivation listed as an assumption. Concept tags are always marked derived. A test checks the parser against the hand transcription in the JSON. |
| 4 | Semantic or plausible retrieval | [retrieval.py](brokerage/retrieval.py), `knowledge.find_concepts` | Both sides are mapped to shared concepts using stem-based phrase matching. "Help people individually with technology" and "support adults individually to get online" meet on one to one support and digital support. Retrieval only puts forward **candidates**: no candidate is recommended until it has been checked. |
| 5 | Hard feasibility checking | [feasibility.py](brokerage/feasibility.py) | Availability, mode, distance, eligibility and anything the volunteer ruled out. Each check returns PASS, FAIL or UNKNOWN. A gap on either side is UNKNOWN, never PASS. A claimed DBS stays UNKNOWN until it is verified. |
| 6 | Preference matching | [relevance.py](brokerage/relevance.py) | Records which preferences are supported, which are not, and any conflicts (wanting one to one when the role is group work). This runs after the checks, and a FAIL always excludes the role, however strong the fit. |
| 7 | Ranking | [ranking.py](brokerage/ranking.py) | `POLICIES` sets the order of the (fit × feasibility) bands. `TIE_BREAKS`, in order: fit score, conflicts, checks still needed, assumptions relied on, supporting evidence, distance, title. At most three recommendations are returned, and the list is never padded. |
| 8 | Explanation | `explain.headline`, `explain.volunteer_view` | Built only from quoted listing phrases, check details and attributes the record states. For example: *"Strong fit because the listing says "individually" (one to one support) and "get online" (digital support), and it takes place Wednesday evening, online."* |
| 9 | Uncertainty | `FEASIBILITY_LABELS`, the headline for roles that need checking | Every candidate is CONFIRMED, NEEDS CHECKING or EXCLUDED. For example: *"Relevant match …, but the listing does not record the distance. Coordinator should confirm the venue is within the volunteer's 3-mile limit."* |
| 10 | Coordinator decision support | `explain.coordinator_view` | Shows: a verdict (ready to refer, ready after a conversation, check before referral, or do not refer); why it matched; preferences satisfied and not satisfied; every constraint checked; what is still uncertain; conflicts; assumptions; **actions before referral** (each UNKNOWN check carries its own action); and why it ranks above the next role. |
| 11 | Scenario simulation | [simulation.py](brokerage/simulation.py), the Case B button | Case A → Case B is the same `interpret` + `broker` run on an updated profile. There is no case-specific logic. `compare()` reports which fields changed, which roles entered or left the top three, which checks flipped, and the field that caused each move. |
| 12 | Traceability | `explain.trace`, the *Reasoning trace* tab | Statement → interpreted needs → candidates → hard checks → preference fit → uncertainty → ranking → recommendation → explanation, in readable sentences rather than internal data. |
| 13 | Baseline comparison | [baseline.py](brokerage/baseline.py), the *Keyword search vs brokerage* tab | A naive exact-word search runs on the same input. Its disagreements with the brokerage are explained from the brokerage's own evidence, with nothing written by hand per case. In Case B it still shows *Digital access buddy* (it reads "online" but not "no longer"). In `different_words` it misses *Digital skills facilitator* ("technology" vs "smartphone") and returns a role 5 miles away. |
| 14 | Testability | [tests/test_brokerage.py](tests/test_brokerage.py) | 42 tests grouped by FR, independent of the interface, including a check that repeated runs produce identical output. |

## Categories and statuses

| Category | Status | Rule |
|---|---|---|
| Strong fit | CONFIRMED | Candidate. Every preference supported. Every hard check PASS. |
| Weaker but viable fit | CONFIRMED | Candidate. Some preferences supported. Every hard check PASS. |
| Relevant, needs checking | NEEDS CHECKING | Candidate. At least one check UNKNOWN, and none FAIL. |
| Excluded | EXCLUDED | Candidate, but at least one check FAILED. Fit cannot rescue it. |
| Not a candidate | — | Retrieval did not put it forward: it offers none of the activities asked for. |
| Proposed, but no supporting evidence | — | A retriever proposed it, but none of the volunteer's preferences is supported. It is never recommended, because a retriever's say-so is not a reason. |

The ranking policy decides the main trade-off: does a confirmed partial fit come before a strong fit that still needs checking?
- `confirmed_first` (the default, safer for referral) puts confirmed roles first.
- `fit_first` puts stronger fits first.

Switching policy is itself a simulation step.

## Design rules

1. **Never invent a fact.** If something wasn't said or recorded, its value is None and the matching check is UNKNOWN. Inferences are labelled and surfaced, never hidden.
2. **Derived listing facts are not provider facts.** They carry `derived` provenance, appear as assumptions, and are never stated as fact in explanations.
3. **Hard before soft.** Retrieval proposes, checks decide feasibility, and only then does fit affect order.
4. **Every output sentence comes from evidence:** a check, a bridge between quoted words, or a record attribute.
5. **Everything can be inspected and corrected.** The panel can edit any interpreted field. The edit is marked `corrected`, and the rerun shows what it changed.
6. **No AI for show.** The engine uses no models, embeddings or external APIs. The concept map is a readable list that a person can extend.

## Relationship to the earlier CLI (`broker/`, `run.py`)

The earlier prototype is unchanged and still has its own 13 tests. Three things were carried into `brokerage/`:
- the concept map, now extended and matched on stems
- three-valued checks
- the tiering trade-off

## Known limits

- Days and times are interpreted separately, so "Monday mornings and Friday evenings" is read as every combination of {Mon, Fri} and {morning, evening}.
- The interpreter and concept map are small and rule-based. Wording outside them ends up in *not understood*, and the panel can correct the profile by hand.
  - With real data, an embedding model could *suggest* new concept phrases for a person to approve. It would not decide matches itself.
- The weights, the halving for hedges ("ideally" = 0.5) and the order of the bands are design choices, not learned from data.
- The seven opportunities are fictional, and the server is meant to run locally for a demonstration.
- **The viewer chooses the audience, and it is not enforced.** Anyone with the page can switch to panel inspection. In production, the audience would come from an authenticated role, and volunteer statements would be stored separately from opportunity data with tighter access (see D-38).
- The browser-side render check (a Node script run against the live server) is still run by hand, and is not yet part of the test suite.

## Running it

```
python app.py                            # the simulation, at http://127.0.0.1:8000
python -m unittest discover tests -v     # 13 CLI + 42 functional + 34 non-functional tests
python evaluate.py                       # every demonstration scenario and its stated claims
python simulate.py case_a_to_b           # the same journey in the terminal
python simulate.py case_a_to_b --json    # the JSON the interface consumes
```
