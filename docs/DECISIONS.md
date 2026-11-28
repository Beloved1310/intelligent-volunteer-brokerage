# Engineering decision log

This log records why the project was designed and changed as it was. Each entry describes the problem, the decision, other options considered, and the impact. Some entries also say when the decision should be reviewed.

The entries are historical and appear in the order they were made. The [architecture guide](../ARCHITECTURE.md) describes how the current system works; this log explains why.

## How to read this log

- **Accepted:** the decision still stands.
- **Amended:** a later decision refined it.
- **Superseded:** a later decision replaced it.

The index below links each decision to its status and project phase. Later entries may amend or replace earlier ones; follow those links to see how the design changed.

When adding an entry, record a change that affects the architecture, data model, design rules or user-visible behaviour. Keep the earlier entry and mark it as amended or superseded. Keep each new entry short enough to read in about a minute.

---

## Index

| # | Decision | Status | Phase |
|---|---|---|---|
| D-1 | Rules-based, standard library only, no AI or external services | Accepted | CLI prototype |
| D-2 | Keep each record's wording verbatim alongside a structured transcription | Amended by D-22 | CLI prototype |
| D-3 | A readable concept map, not keywords or embeddings | Amended by D-23, D-33 | CLI prototype |
| D-4 | Three-valued checks: a missing fact is never a pass | Accepted | CLI prototype |
| D-5 | Rules decide the tier; a score only orders roles within a tier | Amended by D-27, D-45 | CLI prototype |
| D-6 | Separate explanations for the volunteer and the coordinator, built only from evidence | Accepted | CLI prototype |
| D-7 | Ship the naive baselines inside the product | Amended by D-30 | CLI prototype |
| D-8 | Name each test after the rule it protects | Accepted | CLI prototype |
| D-9 | Build the new application next to the CLI, not on top of it | Amended by D-66; superseded by D-82 | Brokerage core |
| D-10 | Every volunteer fact carries where it came from and the words behind it | Amended by D-45, D-48 | Brokerage core |
| D-11 | Interpret at three levels: sentence, segment and clause; report anything unused | Amended by D-61 | Brokerage core |
| D-12 | A later statement updates the profile instead of replacing it | Accepted | Brokerage core |
| D-13 | Inferences are allowed only when labelled and shown | Amended by D-25 | Brokerage core |
| D-14 | Hedging words such as "ideally" halve a preference's weight | Accepted | Brokerage core |
| D-15 | A volunteer can claim a credential; only a coordinator can verify it | Accepted | Brokerage core |
| D-16 | Activities the volunteer rules out are hard exclusions | Accepted | Brokerage core |
| D-17 | Times of day nest: daytime covers morning and afternoon | Accepted | Brokerage core |
| D-18 | Each check records the fields it relied on, so diffs can name causes | Accepted | Brokerage core |
| D-19 | A journey is a replayable list of actions | Accepted | Brokerage core |
| D-20 | Scenarios are data, not code | Amended by D-41 | Brokerage core |
| D-21 | Retrieval is its own stage and decides which roles are checked | Amended by D-34, D-67 | FR rework |
| D-22 | Listings have two layers, with provenance on every attribute | Amended by D-61 | FR rework |
| D-23 | Match concepts on word stems with a tiny in-house stemmer | Accepted | FR rework |
| D-24 | Online or in person can be a hard constraint or a soft preference | Accepted | FR rework |
| D-25 | "I can't travel" no longer implies "online is fine" | Accepted (reversal) | FR rework |
| D-26 | Use the panel's terms: CONFIRMED, NEEDS CHECKING, EXCLUDED | Amended by D-45, D-69 | FR rework |
| D-27 | The ranking policy and its tie-breaks are written down as data | Amended by D-33, D-45, D-68 | FR rework |
| D-28 | Every UNKNOWN check carries the coordinator's next action | Amended by D-39, D-47, D-55, D-69 | FR rework |
| D-29 | Explanations never state a derived listing fact as a provider fact | Amended by D-37 | FR rework |
| D-30 | The baseline comparison is computed live, never hand-written | Amended by D-57 | FR rework |
| D-31 | A stateless standard-library server and plain JavaScript, with no build step | Amended by D-38, D-42 | FR rework |
| D-32 | Tests grouped by requirement, including a determinism check | Amended by D-41, D-43 | FR rework |
| D-33 | Concepts and the ranking policy live in validated data files | Amended by D-80 | NFR work |
| D-34 | Retrievers propose and never decide; a proposal without evidence is not a recommendation | Amended by D-46 | NFR work |
| D-35 | The catalogue comes from a swappable `CatalogueSource` | Accepted | NFR work |
| D-36 | One evidence vocabulary on both sides: supplied, derived, inferred, missing | Amended by D-48 | NFR work |
| D-37 | The rule against presenting derived facts as provider facts also covers check text (a bug fix) | Accepted | NFR work |
| D-38 | Three audiences, with the server shaping each payload | Amended by D-49 | NFR work |
| D-39 | Eligibility that can't be established says "Needs confirmation", and the coordinator decides | Amended by D-69 | NFR work |
| D-40 | A fit score is never shown without its breakdown | Accepted | NFR work |
| D-41 | Scenarios state their expected outcomes, and one evaluator checks them everywhere | Amended by D-51, D-58 | NFR work |
| D-42 | The presentation layer reaches the engine only through a service, and layering is tested | Amended by D-78 | NFR work |
| D-43 | Invariant tests over every scenario step, not just examples | Accepted | NFR work |
| D-44 | Performance budgets, not infrastructure | Accepted | NFR work |
| D-45 | The domain model is named after the brokerage problem, with relevance, feasibility and ranking as separate objects | Accepted | Architecture redesign |
| D-46 | The match level is a pure function of relevance × feasibility | Amended by D-67 | Architecture redesign |
| D-47 | Uncertainty assessment and coordinator decision support are stages of their own | Accepted | Architecture redesign |
| D-48 | Four information layers in the model: said, interpreted, record says, derived | Amended by D-70 | Architecture redesign |
| D-49 | One page, four areas; one replay returns three separately shaped payloads | Amended by D-53, D-65 | Architecture redesign |
| D-50 | Scenario controls are ordinary actions through the same pipeline | Accepted | Architecture redesign |
| D-51 | The evaluator rejects expectation keys it doesn't know | Amended by D-77 | Architecture redesign |
| D-52 | Scope: what is deliberately not built | Amended by D-86 | Architecture redesign |
| D-53 | The interface tells a story; the server writes it | Amended by D-62, D-65, D-77 | Simulation story |
| D-54 | A recommendation shows fit and status as two separate labels | Accepted | Simulation story |
| D-55 | Every unresolved check completes "Before referral, confirm…" | Amended by D-69 | Simulation story |
| D-56 | The circumstance changes in words, and the transition is computed, never scripted | Accepted | Simulation story |
| D-57 | The comparison argues two lessons from the run's own data | Accepted | Simulation story |
| D-58 | An evaluation panel: people write the expectation, the system writes the actual | Accepted | Evaluation |
| D-59 | Claims that can catch an invented fact, and proof the panel can fail | Accepted | Evaluation |
| D-60 | A test can add an opportunity for its own run, never for the catalogue | Accepted | Evaluation |
| D-61 | Writing the tests found three gaps, and they were fixed in the product, not the tests | Accepted | Evaluation |
| D-62 | The demonstration is a guided script over the live run | Superseded by D-65 | Interview demonstration |
| D-63 | Design decisions and limitations are shown with evidence from the run and the data | Amended by D-65 | Interview demonstration |
| D-64 | Restrained visual design: a reasoning tool, not an AI dashboard | Amended by D-65, D-73 | Interview demonstration |
| D-65 | One coherent page in the brief's order, instead of modes and a guided script | Amended by D-72, D-88 | Product brief |
| D-66 | One engine: the CLI runs the supplied case files through `brokerage/` | Superseded by D-82 | Product brief |
| D-67 | Every opportunity is checked, so every exclusion has its real reason | Accepted | Product brief |
| D-68 | Distance is a hard check, not a tie-break | Accepted | Product brief |
| D-69 | Uncertainty is phrased as who must resolve it, and "unknown" never reads as "not held" | Accepted | Product brief |
| D-70 | Every understood value states its source, and nobody's words are invented | Accepted | Product brief |
| D-71 | The other ranking policy's answer is always shown | Accepted | Product brief |
| D-72 | A Next.js interface: one route per section, the Python service stays the only engine | Amended by D-73, D-79 | Next.js interface |
| D-73 | Plain words, a top navigation bar, and a warmer look | Accepted | Next.js interface |
| D-74 | A footer that summarises the app and links to every page | Amended by D-75 | Next.js interface |
| D-75 | A compact footer: two dropdown menus instead of link columns | Accepted | Next.js interface |
| D-76 | The dev server and the build use separate folders | Accepted | Next.js interface |
| D-77 | Split the views, register the evaluator's checks, and keep ranking pure | Accepted | Clean-code pass |
| D-78 | Reject bad input at the boundary; never drop or coerce it silently | Accepted | Clean-code pass |
| D-79 | The interface never guesses: stable ids from the server, a queued journey, and a browser check | Accepted | Clean-code pass |
| D-80 | Data stays in JSON files, and the cases and catalogue are checked against JSON Schemas | Accepted | Data files |
| D-81 | Husky git hooks enforce the pre-commit rule | Amended by D-83 | Repository tooling |
| D-82 | A web application only: remove the command line and the original engine | Accepted | Web application |
| D-83 | A pre-push hook runs the frontend build and the browser check | Accepted | Repository tooling |
| D-84 | Split modules by job, not by length | Accepted | Code structure |
| D-85 | Document the API with OpenAPI and a local Swagger UI, tested against the server | Accepted | API documentation |
| D-86 | Deploy as one Vercel project: static pages plus one Python function per API route | Accepted | Deployment |
| D-87 | The honest framing is required wording, and its test proves it catches weaker versions | Accepted | Demonstration |
| D-88 | The coordinator gets their own heading: empty until the volunteer acts, then pick an opportunity | Amended by D-89, D-91 | Coordinator workflow |
| D-89 | One heading per audience, each screen reading its own payload; only coordinators verify | Accepted | Coordinator workflow |
| D-90 | The page refuses a server whose payload version differs | Accepted | Reliability |
| D-91 | Nothing runs until the volunteer sends a request; results pages wait | Amended by D-92 | Journey |
| D-92 | The waiting page explains itself; the menu is not marked | Accepted | Journey |

---

## Phase 1: CLI prototype (`broker/`, `run.py`)

### D-1 · Rules-based, standard library only, no AI or external services
`Accepted` · [c25d4d8](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/c25d4d8) onwards

- **Context.** The panel needs to run this on any laptop, see exactly why each match happened, and change an input to watch the result move. Trust in a referral depends on being able to trace it.
- **Decision.** Use Python 3.9+ and the standard library only. No models, embeddings, LLM calls, API keys or install step.
- **Alternatives.**
  - *An LLM to interpret and match.* Fluent, but not deterministic, hard to audit, and it can make up facts. That is the opposite of the core requirement.
  - *Embeddings.* Better recall, but opaque, and it needs a dependency.
- **Consequences.** The vocabulary is small and written by hand, and recall is limited to what it lists. In exchange, every output can be traced to a rule and a quote.
- **Revisit when** there is enough real listing text to learn from. Even then, a model should only *suggest* concept phrases for a person to approve. It should not decide matches (see the Known limits section of ARCHITECTURE.md).

### D-2 · Keep each record's wording verbatim alongside a structured transcription
`Amended by D-22` · [c25d4d8](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/c25d4d8)

- **Context.** Matching needs fields it can check. Explanations need the provider's own words.
- **Decision.** Each opportunity holds a `record` (copied verbatim from the pack) and a `structured` block (the same facts as fields). Concept tags are *not* stored; they are worked out at runtime.
- **Alternatives.** Structured fields only, which loses the evidence explanations quote. Text only, which means re-parsing it on every check.
- **Consequences.** There are two copies of the same facts that could drift apart. D-22 later makes the parser the source of truth and keeps `structured` as a test oracle.

### D-3 · A readable concept map, not keywords or embeddings
`Amended by D-23, D-33` · [0e661c8](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/0e661c8)

- **Context.** The exercise is about "similar interests described in different words". For example, "individually" and "one to one" should match.
- **Decision.** A hand-written `CONCEPTS` dictionary maps phrases to shared concepts. Each match keeps the phrase that triggered it.
  - Only the title and the "involves" text are scanned, never the "when and where" text.
  - The bare word "online" is deliberately *not* a digital-support phrase.
- **Alternatives.** Keyword search, which misses different wording (shown by D-7). Embeddings (see D-1).
- **Consequences.** A panel member can add one phrase and watch a ranking change. The scanning rule stops the delivery mode ("online") from being read as an activity, a subtle bug that is easy to introduce.

### D-4 · Three-valued checks: a missing fact is never a pass
`Accepted` · [ec8240a](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/ec8240a)

- **Context.** Real listings have gaps, such as "distance not recorded". A naive filter treats a blank as a pass. That's how unsafe referrals happen.
- **Decision.** Every hard check returns PASS, FAIL or UNKNOWN. UNKNOWN keeps a role visible but marks it "needs a check".
- **Alternatives.** Two-valued checks with a blank treated as a pass (kept on purpose in the baseline, D-7). Two-valued checks with a blank treated as a fail, which would hide roles that could be viable.
- **Consequences.** This is the single most important rule in the project, and every later decision builds on it.

### D-5 · Rules decide the tier; a score only orders roles within a tier
`Amended by D-27, D-45` · [ec8240a](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/ec8240a)

- **Context.** One weighted score would let a strong preference match outweigh an unconfirmed safeguarding requirement.
- **Decision.** Fit is strong, partial or none. Feasibility is confirmed, unconfirmed or excluded.
  - Each fit-and-feasibility pair maps to one of four ranked tiers.
  - A weighted fit score breaks ties only within a tier.
  - A role that meets no preference is listed but never recommended.
  - There are two policies: `confirmed_first` (the default) and `fit_first`. They make the main trade-off something a person chooses, rather than a hidden weight.
- **Alternatives.** A single weighted sum. It's simpler, but its trade-offs can't be explained, and a large enough weight can override a safety concern.
- **Consequences.** The ranking can be explained in one sentence ("confirmed beats unconfirmed under this policy"), and changing policy is a visible decision.

### D-6 · Separate explanations for the volunteer and the coordinator, built only from evidence
`Accepted` · [6b03f37](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/6b03f37)

- **Context.** A volunteer needs to know *why this role suits them*. A coordinator needs to know *what they must check before acting*. One explanation serves neither well.
- **Decision.** There are two outputs. Both are assembled only from check details and matched phrases, never from free-form text the system writes itself.
- **Consequences.** No explanation can contain a fact that isn't in the record or the input. D-28 and D-29 tighten this further.

### D-7 · Ship the naive baselines inside the product
`Amended by D-30` · [39bf737](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/39bf737)

- **Context.** "Why not just search?" is the first question a reviewer will ask.
- **Decision.** Include a keyword search and a filter-only search that treats a blank distance as a pass, and show them side by side with the prototype.
- **Consequences.** The value of the approach is shown on the same input, not claimed.

### D-8 · Name each test after the rule it protects
`Accepted` · [63de9d6](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/63de9d6)

- **Decision.** Tests are behaviour checks with names like `test_missing_distance_is_not_assumed` and `test_unknown_clearance_is_never_confirmed`.
- **Consequences.** The list of test names reads as the system's specification, and a failure names the rule that broke.

---

## Phase 2: Brokerage core (`brokerage/`)

### D-9 · Build the new application next to the CLI, not on top of it
`Amended by D-66; superseded by D-82` · [7768e23](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/7768e23)

- **Context.** The brief asked for a *new* application, and said the CLI should be a source of logic to reuse selectively rather than something to wrap.
- **Decision.** Create a separate `brokerage/` package. The CLI stays unchanged, keeps its own 13 tests, and acts as the earlier baseline. The concept map was *copied* and adapted, not imported.
- **Alternatives.**
  - *Refactor `broker/` in place.* This would break a reviewed piece of work and blur the before-and-after comparison.
  - *Import `broker.concepts`.* This would tie the new model to the old dictionary-based schema.
- **Consequences.** For a while there are two concept maps, and they're expected to diverge. That's accepted, because the CLI is frozen.

### D-10 · Every volunteer fact carries where it came from and the words behind it
`Amended by D-45, D-48` · [7768e23](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/7768e23)

- **Context.** "Do not silently infer critical facts" can only be enforced if the data model can say where a value came from.
- **Decision.** Volunteer values are stored as `Fact(value, source, evidence, note, carried)`.
  - The source is stated, inferred, corrected or verified.
  - The evidence is the quoted words.
  - A value of `None` *is* UNKNOWN; there's no separate flag.
- **Alternatives.** Plain fields in a dictionary. That's simpler, but every downstream rule would have to guess whether a value can be trusted.
- **Consequences.** The interface can show the quote behind every value, the coordinator view can list assumptions, and diffs can compare values.

### D-11 · Interpret at three levels: sentence, segment and clause; report anything unused
`Amended by D-61` · [dde7178](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/dde7178)

- **Context.** Meaning depends on scope:
  - In "Online is fine, but I can't travel…", each half means something different.
  - In "I have a DBS but I'm not sure it's valid", the sentence has to be read whole.
  - In "ideally using my digital skills", the hedge applies to only one activity.
- **Decision.**
  - Credentials are read per sentence.
  - Availability, mode and distance are read per segment: a sentence split on "but" or "however".
  - Preferences are read per clause: a segment split on commas.
  - Any sentence that no rule used goes into `unused` and is shown as *not understood*.
- **Alternatives.** One pass of regular expressions over the whole text, which gets negation and hedging wrong. A parser library, which breaks D-1.
- **Consequences.** The interpreter drops nothing without saying so. Its known weakness is that days and times are read separately (see ARCHITECTURE.md).

### D-12 · A later statement updates the profile instead of replacing it
`Accepted` · [dde7178](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/dde7178)

- **Context.** Case B is "the same volunteer can no longer volunteer online; everything else stays the same". The input is a *change*, not a new person.
- **Decision.** `interpret(statement, prior)` copies the earlier profile, marks each copied value `carried`, and overrides only the fields the new statement mentions. "Too" or "as well" adds to the earlier availability, and a negation removes from it.
- **Consequences.** A change of circumstances is a natural step in the journey, and the interface can show which values were carried from earlier statements.

### D-13 · Inferences are allowed only when labelled and shown
`Amended by D-25` · [dde7178](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/dde7178)

- **Context.** "I can't travel more than three miles" strongly implies the volunteer can attend in person, but it doesn't say so.
- **Decision.** One inference is allowed: a travel limit sets in-person = yes with source `inferred`. It appears under *Unknown or uncertain* and as a coordinator assumption whenever a check relies on it.
- **Alternatives.**
  - *Leave in-person unknown.* Strictly honest, but every in-person role in Case A would then need checking, which hides the realistic answer.
  - *Infer silently.* Breaks the brief.
- **Consequences.** The rule is "inference must be visible", not "no inference at all". D-25 later removes an inference that failed that test.

### D-14 · Hedging words such as "ideally" halve a preference's weight
`Accepted` · [dde7178](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/dde7178)

- **Decision.** "Ideally", "if possible", "maybe" and similar words give the preference in that clause a weight of 0.5 instead of 1.0, and the hedge word is shown as evidence.
- **Consequences.** In Case A, one-to-one (1.0) counts for more than digital support (0.5), which matches how people talk. This is a design choice, not something learned from data, and it is listed under Known limits.
- **Revisit when** real volunteer feedback shows hedged preferences matter as much as plain ones.

### D-15 · A volunteer can claim a credential; only a coordinator can verify it
`Accepted` · [dde7178](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/dde7178)

- **Context.** "I have a DBS" is a claim. A role that requires *verified* safeguarding clearance needs more than that.
- **Decision.** A credential is one of verified, claimed, not held or unknown. Only a coordinator action (`verify_credential`) can produce verified, and claimed counts as UNKNOWN.
- **Consequences.** The system can't be talked into a safeguarding pass. The interface offers a coordinator button that resolves the check and shows what moves as a result.

### D-16 · Activities the volunteer rules out are hard exclusions
`Accepted` · [dde7178](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/dde7178)

- **Decision.** "I don't want to work with children" adds the concept to `avoid`. Any role that involves it fails an `exclusions` check.
- **Alternatives.** A negative weight. But a volunteer's explicit "no" is a constraint, not a taste, and a score can outweigh it.

### D-17 · Times of day nest: daytime covers morning and afternoon
`Accepted` · [10903ee](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/10903ee)

- **Decision.** If the volunteer is free in the "daytime", a morning role passes. If the volunteer is free only in the "morning", a role listed as "daytime" is UNKNOWN ("confirm the session time"), not FAIL.
- **Consequences.** Vague wording in a listing produces a coordinator action rather than a wrong exclusion.

### D-18 · Each check records the fields it relied on, so diffs can name causes
`Accepted` · [10903ee](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/10903ee), [1046ca3](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/1046ca3)

- **Context.** The panel needs to see *why* the result changed between steps, not only *that* it changed.
- **Decision.** Every `Check` lists the volunteer fields (`uses`) and, from D-22 onwards, the listing attributes (`opp_uses`) it read. `compare()` matches the checks that flipped to the fields that changed.
- **Consequences.** The diff can say "Digital access buddy: strong fit → excluded, because `online` (mode pass→fail)". This is provenance from the data model, not a guess.

### D-19 · A journey is a replayable list of actions
`Accepted` · [1046ca3](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/1046ca3)

- **Decision.** A `Session` is an ordered list of actions (describe, correct, verify_credential, set_policy). Each action produces a new profile, reruns the *same* pipeline, and stores a step with its diff. Nothing is changed in place.
- **Consequences.**
  - There is no case-specific logic: Case A → B is just two describe actions.
  - Replaying the same list gives identical output, which D-32 tests.
  - The server can stay stateless (D-31).

### D-20 · Scenarios are data, not code
`Amended by D-41` · [dd3e6c2](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/dd3e6c2)

- **Decision.** Scripted journeys live in `data/scenarios.json` as lists of actions. The tests, the terminal harness and the interface all replay the same files.
- **Consequences.** Adding a demonstration case means editing JSON. It can't fall out of step with what the tests check.

---

## Phase 3: Requirements rework (FR1–FR14) and interface

### D-21 · Retrieval is its own stage and decides which roles are checked
`Amended by D-34, D-67` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae)

- **Context.** FR4 says retrieval produces *candidates, not recommendations*. Until now, every role was checked and categorised.
- **Decision.** `retrieve()` puts a role forward only if it shares at least one *activity* concept with the volunteer. Only candidates go through the hard checks. Every other role is "not a candidate", with the reason (what the role is about).
- **Alternatives.** Keep checking everything. That fills the trace with checks on roles nobody asked about, and blurs "irrelevant" with "infeasible".
- **Consequences.** Community café host and Food parcel packer are now *not candidates* rather than excluded or "feasible but not relevant". This is a visible behaviour change, and it was called out when it was delivered. A mode preference never makes a role a candidate on its own (see D-24).

### D-22 · Listings have two layers, with provenance on every attribute
`Amended by D-61` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae) · amends D-2

- **Context.** FR3 says derived concepts must not "masquerade" as facts from the provider. For example, "Tue daytime · 1 mile" gives a distance but never says "in person".
- **Decision.** `parse_opportunity()` derives every attribute *from the record text*. Each one is labelled `record`, `derived`, `not_recorded` or `not_applicable` and keeps its quote. The hand-written `structured` block in the JSON is kept only as a **test oracle**: a test checks that the parser agrees with it.
- **Alternatives.** Trust the `structured` block. But then provenance can't be shown, because the transcription has already lost the difference between stated and derived.
- **Consequences.** Mode is *derived* for five of the seven listings. Those derivations now appear as coordinator assumptions and in the ranking tie-breaks (D-27).

### D-23 · Match concepts on word stems with a tiny in-house stemmer
`Accepted` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae) · amends D-3

- **Context.** FR4 says "do not rely solely on exact keyword matching". The phrase list missed "computers", "computing" and "technologies".
- **Decision.** Strip a short, fixed list of suffixes from words longer than four letters, on both the phrase and the text side. Match sequences of stems, and quote the *actual* words found.
- **Alternatives.** A Porter or Snowball stemmer, which needs a dependency (D-1). Embeddings (D-1).
- **Consequences.** Recall improves predictably, and every rule fits on one screen. One known false-positive risk: "read" now reaches *reading support*. That's accepted because it's visible and can be corrected.

### D-24 · Online or in person can be a hard constraint or a soft preference
`Accepted` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae), [b0b2da5](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b0b2da5)

- **Context.** FR2 lists "preference for online volunteering" as a *preference*, but "Online is fine" and "I can no longer volunteer online" are constraints.
- **Decision.**
  - "Online is fine" and "can't do online" set the hard `online` fact.
  - "I'd prefer online" adds a soft `prefers_online` preference, matched against the listing's `mode` attribute, and also marks online as acceptable.
  - "I'd rather not" and "prefer not to" are read as ruling out, not as a preference.
- **Consequences.** The same words give different behaviour depending on strength, which is what the brief asked for. There's a test showing that a mode preference changes the order.

### D-25 · "I can't travel" no longer implies "online is fine"
`Accepted (reversal)` · [b0b2da5](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b0b2da5) · amends D-13

- **Context.** The original rule treated "can't travel at all" as *online only*, which set online = yes. Testing showed this produces a confident "online: yes" the volunteer never said. That is exactly the silent inference D-13 forbids.
- **Decision.** Split the rule in two. Explicit "online only" sets online = yes and in person = no. "Can't travel" or "can't leave the house" sets *in person = no only*, and online stays UNKNOWN.
- **Lesson.** An inference is acceptable only if it is labelled *and* it's what most volunteers would mean. This one wasn't, so it was removed rather than labelled.

### D-26 · Use the panel's terms: CONFIRMED, NEEDS CHECKING, EXCLUDED
`Amended by D-45, D-69` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae)

- **Decision.** The internal `unconfirmed` became `needs_checking`, and the category names follow FR9 ("Relevant, needs checking").
- **Consequences.** The code, the tests, the interface and the panel use the same vocabulary, so nothing needs translating in a demo.

### D-27 · The ranking policy and its tie-breaks are written down as data
`Amended by D-33, D-45, D-68` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae) · amends D-5

- **Context.** FR7 asks the ranking to consider feasibility, fit, confirmation, conflicts and supporting evidence, under an *explicit* policy.
- **Decision.** `POLICIES` holds each policy's label, its description and its band order. `TIE_BREAKS` is an ordered list, applied in the same order for every policy:
  1. fit score
  2. conflicts
  3. checks still needed
  4. assumptions relied on (new)
  5. supporting evidence (new)
  6. distance
  7. title
- **Consequences.** The interface shows the policy and its tie-breaks word for word, and `rank_reason` names the exact criterion that separated two roles. Ending on the title makes the order fully deterministic.

### D-28 · Every UNKNOWN check carries the coordinator's next action
`Amended by D-39, D-47, D-55, D-69` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae)

- **Context.** FR10 asks the coordinator view to answer "what do I need to know before I can safely act?"
- **Decision.** The code that sets a check to UNKNOWN also writes its `action`, for example "Confirm the venue is within the volunteer's 3-mile limit". A conflict adds "Discuss with the volunteer…". The verdict is one of: ready to refer, ready after a conversation, check before referral, or do not refer.
- **Alternatives.** Generate actions afterwards from the check names. That separates the action from the reason and risks the two drifting apart.

### D-29 · Explanations never state a derived listing fact as a provider fact
`Amended by D-37` · [b1da1ae](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/b1da1ae)

- **Decision.** `when_where()` writes "Friday evening, 1 mile away" when the mode is derived, and "in person" only when the record says it. Headlines quote the listing's own phrases.
- **Consequences.** A test checks that the facilitator's headline does not contain "in person". FR3 and FR8 are enforced where the text is produced, not just by convention.

### D-30 · The baseline comparison is computed live, never hand-written
`Amended by D-57` · [91b39d3](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/91b39d3) · amends D-7

- **Decision.** Every step reruns a naive search for exact words in the volunteer's statement, with no concepts, constraints or negation. Each disagreement with the brokerage is explained from the brokerage's own evidence: an excluded role names the failed check, and a missed role shows the different wording.
- **Consequences.** In Case B, keyword search still shows *Digital access buddy*, because it reads "online" but not "no longer". In `different_words`, it misses "smartphone" for "technology". When the two agree, the comparison says so honestly rather than inventing a contrast.

### D-31 · A stateless standard-library server and plain JavaScript, with no build step
`Amended by D-38, D-42` · [baf02dc](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/baf02dc)

- **Context.** The interface is how the panel experiences the system. It must not hold matching logic, and it must run with `python app.py`.
- **Decision.**
  - The server is `http.server`, with two endpoints: `/api/meta` and `/api/run`.
  - The page sends the *whole list of actions* on every change, and the server replays it (D-19).
  - The page is plain JavaScript with no framework, no CDN and no build step.
  - Static files are served only from `web/`, so paths that try to escape it return 404, and request bodies are capped in size.
- **Alternatives.** Flask or FastAPI (a dependency). Server-side sessions (state to manage and expire). React (a build step for a single page).
- **Consequences.** Replaying costs time proportional to the number of steps. That's trivial at demo scale and buys determinism and the ability to view any earlier step for free. It's not intended for production.
- **Revisit when** journeys get long, or several users share one server.

### D-32 · Tests grouped by requirement, including a determinism check
`Amended by D-41, D-43` · [94f35f0](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/94f35f0)

- **Decision.** `tests/test_brokerage.py` has one class per functional requirement group (FR1–FR13), and none of the tests touch the interface (FR14). A determinism test replays a scenario twice and compares the JSON byte for byte.
- **Consequences.** A reviewer can go from a requirement to the test that proves it. The interface has its own check: a Node script that renders every scenario and tab against the live server. It is run manually and isn't part of the suite yet.

---

## Phase 4: Non-functional requirements (NFR1–NFR14)

*All Phase 4 entries were introduced in [a949a99](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/a949a99).*

### D-33 · Concepts and the ranking policy live in validated data files
`Amended by D-80` · amends D-3 and D-27

- **Context.** NFR8 says matching rules, concepts, opportunity data and ranking policy should be separable, and that adding a concept shouldn't need a UI change. Until now, `CONCEPTS` and `POLICIES` were Python dictionaries.
- **Decision.**
  - The vocabulary moves to `data/concepts.json` and is loaded into a `ConceptMap` object. The *rules* (stemming, phrase matching, scanning only the activity text) stay in code.
  - The policy moves to `data/ranking_policy.json`: band order, tie-break order and the maximum number of recommendations. The code only knows how to compute each named criterion.
  - `load_policy` refuses a file that names an unknown criterion or a default that doesn't exist.
- **Alternatives.**
  - *Keep them in Python.* Every vocabulary change would be a code change, and a reviewer would have to read code to see the policy.
  - *Move the interpretation patterns to data as well.* Regular expressions in JSON are harder to read and test than in code, and they are rules, not vocabulary.
- **Consequences.** Tests add a concept (gardening) and an opportunity (a tablet tutor) using data alone. A bad policy file fails when the app starts, not halfway through a demo.

### D-34 · Retrievers propose and never decide; a proposal without evidence is not a recommendation
`Amended by D-46` · amends D-21

- **Context.** NFR4 allows AI or semantic retrieval to *discover* candidates, but it must not override the feasibility rules. NFR9 names embedding retrieval as a likely future replacement.
- **Decision.**
  - `Retriever` is an interface: `retrieve(catalogue, profile) -> [Retrieval]`, where each result has an explicit `candidate` flag and a `reason`. `ConceptRetriever` is today's implementation.
  - Every proposed candidate goes through the same hard checks.
  - Fit is still measured from concept evidence. A proposed role that supports no preference becomes **"Proposed, but no supporting evidence"** and is never recommended.
- **Alternatives.**
  - *Let the retriever's similarity score feed the ranking.* That would be an opaque score able to outrank evidence, which breaks NFR1.
  - *Trust the retriever to filter infeasible roles.* That would put hard constraints in a component meant to be replaced.
- **Consequences.** A test plugs in a stand-in "semantic" retriever that proposes everything. Out-of-range roles stay excluded, no check changes, and Food parcel packer is proposed but not recommended.

### D-35 · The catalogue comes from a swappable `CatalogueSource`
`Accepted`

- **Decision.** Anything with `load() -> [Opportunity]` can supply opportunities. `JsonCatalogue` reads the fictional records. A TeamKinetic API or knowledge-graph source would implement the same method and reuse `parse_opportunity`, or produce `Opportunity` objects with provenance directly.
- **Consequences.** `BrokerageService(source)` accepts any source. Each source has to state the provenance of its attributes, which makes it part of the source's job, not an afterthought.

### D-36 · One evidence vocabulary on both sides: supplied, derived, inferred, missing
`Amended by D-48`

- **Context.** NFR2 asks the system to distinguish *supplied fact*, *derived concept*, *inferred interpretation* and *missing information*. There were already provenance labels on each side (stated or inferred for volunteers; record or derived for listings), but they used different words.
- **Decision.** `model.EVIDENCE_KIND` maps every source label onto those four kinds (plus *not applicable*), and every view row and attribute carries a `kind`.
  - A volunteer's preference concept counts as **derived**: the volunteer said "technology"; the system derived *digital support*.
  - A coordinator's verification or a panel correction counts as supplied, because a person said so.
- **Consequences.** The interface shows the same four badges on the volunteer's needs, the listing attributes and the derived concepts, so a reviewer can apply one test everywhere.

### D-37 · The rule against presenting derived facts as provider facts also covers check text (a bug fix)
`Accepted` · amends D-29

- **Context.** The new NFR2 test looks at every check detail for every role whose mode is derived. It found that the mode check said *"In person; the volunteer has not said…"*, and that this text reached the Youth reading mentor headline. D-29 had only protected `when_where()`.
- **Decision.** When the mode is derived, the check now says *"In person (derived from "2 miles"; the listing does not say so)"*. The test now covers every check detail and headline for every scenario step, not one example.
- **Lesson.** A rule enforced in one function is a convention. A rule checked against every output is a guarantee. This is the second time a rule written for one case leaked in another (see D-25).

### D-38 · Three audiences, with the server shaping each payload
`Amended by D-49` · amends D-31

- **Context.**
  - NFR13: the volunteer shouldn't see concepts, weights, ranking or identifiers, but the panel needs a full inspection view.
  - NFR12: don't expose unnecessary personal information, and keep the design ready for protecting volunteer data separately.
- **Decision.** `present(result, audience)` and `Session.to_dict(audience)` produce three different payloads:
  - **volunteer:** ordinary sentences about what was understood and what is unsure, plus suggestions and next steps.
  - **coordinator:** the structured needs and every check, *without the raw statement*, the interpretation trace or the keyword comparison.
  - **panel:** everything.
  The page requests the payload for its current view, so a lower level never even receives the higher level's data. The server writes nothing to logs.
- **Alternatives.** *Send everything and hide parts in the browser.* That's easier, but the data still reaches the client, so it is a usability feature, not a privacy one.
- **Consequences.** A test feeds in "My name is Sam and I live at 4 Elm Road". The coordinator payload doesn't contain it, while the panel payload does. A test checks the volunteer payload against a list of internal terms.
- **Limit (honest).** The *viewer* chooses the audience, and nothing enforces it. Production needs audiences tied to authenticated roles, and volunteer statements stored apart from opportunity data with their own access rules. The payload shapes are designed so that change is local.
- **Revisit when** there are real users or real personal data.

### D-39 · Eligibility that can't be established says "Needs confirmation", and the coordinator decides
`Amended by D-69` · amends D-28

- **Context.** NFR10 says the system must not make unsupported eligibility decisions, and should support the coordinator rather than replace them.
- **Decision.**
  - Every coordinator view has an `eligibility` line: *Needs confirmation*, *Not eligible*, *Confirmed by a coordinator*, or *No requirement listed (not proof that none exists)*.
  - UNKNOWN checks are shown as **Needs confirmation**.
  - Verdicts were reworded to put the decision with the coordinator. For example, *"No checks outstanding: ready for the coordinator to refer"* and *"Needs confirmation before referral"*.
  - A decision note states that the coordinator decides whether to refer.
  - The interface offers the "verify" action only for credentials the engine lists as resolvable. It no longer matches the word "safeguarding" in check text (see D-42).
- **Consequences.** A volunteer who says "I have a DBS check" still gets *Needs confirmation*.

### D-40 · A fit score is never shown without its breakdown
`Accepted`

- **Decision.** `score_breakdown` gives each preference's weight, whether the role supports it, and what it contributes, plus a sentence such as *"0.67 = one to one support 1/1.5"*. The coordinator card and the trace show this sentence wherever the score appears.
- **Alternatives.** Remove the score. But it is genuinely how roles are ordered within a band, so hiding it would make the ranking *less* explainable.
- **Consequences.** A test checks that the parts add up to the score for every recommendation in every scenario.

### D-41 · Scenarios state their expected outcomes, and one evaluator checks them everywhere
`Amended by D-51, D-58` · amends D-20 and D-32

- **Context.** NFR14 asks for repeatable demonstrations of seven behaviours that are easy to show in an interview.
- **Decision.**
  - Each scenario in `data/scenarios.json` names what it `demonstrates`, and each step can carry an `expect` block (top result, category, check status, entered or left, cause, and the keyword-search contrast).
  - `brokerage/evaluation.py` checks those claims.
  - The same claims run in the tests, in `python evaluate.py` (which exits non-zero on failure, so it is ready for CI) and in the interface's *Demo checklist* tab, which can load any scenario.
- **Lesson from building it.** One expectation was wrong. In `unknown_fact`, I expected Form-filling volunteer to rank first, but under *confirmed first*, a confirmed partial fit correctly outranks it. I changed the expectation, not the code. Expectations are claims about the policy, and they have to be right about it.
- **Consequences.** There are now 43 stated claims, and the demonstration can't drift from what is verified.

### D-42 · The presentation layer reaches the engine only through a service, and layering is tested
`Amended by D-78` · amends D-31

- **Context.** NFR5 says matching logic must not sit inside UI components. An audit found two places where it did:
  - The page decided whether to offer "verify clearance" by matching `/safeguarding/` against check text.
  - `app.py` imported ranking and knowledge internals directly.
- **Decision.**
  - `BrokerageService` (`meta`, `run`, `evaluate`) is the only thing `app.py` imports.
  - Everything the page needs, including the days, times and credential statuses used by its editors, arrives from `meta`.
  - An architecture test parses every module's imports against an allowed-dependency table. It also checks that the page script contains no regular-expression matching and no ranking terms.
- **Alternatives.** Rely on code review. But layering erodes one convenient import at a time, and a test stops that.
- **Consequences.** Changing the vocabulary or a rule can't leave the page out of step.

### D-43 · Invariant tests over every scenario step, not just examples
`Accepted` · amends D-32

- **Decision.** The NFR tests check properties across *every step of every scenario*:
  - no PASS rests on missing evidence
  - every UNKNOWN reaches the coordinator with an action
  - derived facts are always marked
  - the score adds up
  - shuffling the catalogue doesn't change the ranking
- **Consequences.** Each new scenario automatically widens the safety checks. This is the approach that caught D-37.

### D-44 · Performance budgets, not infrastructure
`Accepted`

- **Decision.** No database, cache, queue or framework. A test sets budgets: under 50 ms for a brokerage run, and under 2 s to evaluate every scenario. Measured, a run takes about 1 ms, and a full four-step journey through the HTTP server takes about 17 ms.
- **Revisit when** the catalogue grows to thousands of records. The first change would be indexing opportunities by concept for retrieval. Feasibility and ranking are linear in the number of candidates and would not need to change.

---

## Phase 5: Architecture redesign around the brokerage pipeline

*Engine changes (D-45 to D-48, D-50, D-51) were introduced in [8244a95](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/8244a95). The one-page interface (D-49) was introduced in [6537d71](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/6537d71). D-52 is documentation only.*

### D-45 · The domain model is named after the brokerage problem, with relevance, feasibility and ranking as separate objects
`Accepted` · amends D-5, D-10, D-26 and D-27

- **Context.** The brief asked for clear domain models (VolunteerNeeds, Requirement, Preference, ConstraintCheck, MatchEvaluation, Recommendation, Explanation, Uncertainty). It also asked for relevance, feasibility and ranking to be separate *in the domain model*. Until now, one `Assessment` held fit, feasibility, a combined `category` and a `band` side by side, and recommendations and explanations were loose dictionaries built in `explain.py`.
- **Decision.**
  - `model.py` became `domain.py`, and the classes were renamed: `VolunteerProfile` → `VolunteerNeeds`, `Fact` → `Requirement`, `Check` → `ConstraintCheck`.
  - A `MatchEvaluation` holds separate parts: `Retrieval`, `Relevance` (`strong`, `weak` or `none`), `Feasibility` (`confirmed`, `needs_checking` or `excluded`, with its checks), `[Uncertainty]`, and an optional `RankingDecision`.
  - `Explanation`, `CoordinatorBrief` and `Recommendation` are typed.
  - The renames were done by a script, not by hand, and the tests were moved onto the new names rather than given aliases.
- **Alternatives.**
  - *Keep `Assessment` and add fields.* That's cheaper, but the combined `category` would remain the thing every layer branched on, which is exactly the coupling the brief rules out.
  - *Keep the old names as aliases.* That leaves two vocabularies in the code a reviewer reads.
- **Consequences.** Relevance, feasibility and ranking cannot import one another, and a test enforces that. The policy file's bands are now keyed by relevance level (`"weak"` replaced `"partial"`).

### D-46 · The match level is a pure function of relevance × feasibility
`Amended by D-67` · amends D-34

- **Decision.** `match_level_of(candidate, relevance, feasibility)` in `domain.py` gives one of five levels:
  - strongly relevant and feasible
  - feasible but weakly relevant
  - relevant but uncertain
  - relevant but infeasible
  - not relevant

  Ranking only orders the first three. It never changes a level.
- **Behaviour change.** Under D-34, a role a retriever proposed without evidence of fit had its own category, and a role failing a check counted as "excluded" even if nothing about it was relevant. Now relevance comes first: a role that offers nothing asked for is **not relevant**, and its feasibility is still computed and shown alongside. Community café host, for example, reads "not relevant; feasibility excluded". "Relevant but not possible" is kept for roles that would match but can't be taken up, which is the useful case for a coordinator.
- **Consequences.** The five-row table in ARCHITECTURE.md *is* the function, and a test covers every combination.

### D-47 · Uncertainty assessment and coordinator decision support are stages of their own
`Accepted` · amends D-28

- **Context.** Both were spread through `explain.py`, alongside formatting for three audiences.
- **Decision.**
  - `uncertainty.py` produces `Uncertainty` objects. A *missing fact* (an UNKNOWN check) blocks referral and has an action. An *assumption* (a passing check that relied on an inferred need or a derived attribute) doesn't block referral.
  - `decision_support.py` turns a `MatchEvaluation` into a `CoordinatorBrief`.
  - `explanation.py` produces the `Explanation`.
  - `views.py` only shapes payloads.
  - `explain.py` was removed. Its committed version stays in history.
- **Consequences.** The pipeline module reads as the stage list in the brief, and the coordinator's outstanding checks come straight from the uncertainty stage rather than being worked out again during formatting.

### D-48 · Four information layers in the model: said, interpreted, record says, derived
`Amended by D-70` · amends D-10 and D-36

- **Context.** The brief makes the separation of "what the volunteer said", "what the system interpreted", "what the record says" and "what the system derived" essential. The evidence kinds from D-36 labelled *how much to trust* a value, but evidence didn't record *whose words* it was.
- **Decision.**
  - `Evidence.origin` is `volunteer_said`, `record_says` or `scenario_control`.
  - A `Requirement` or `Preference` value is the interpretation, citing the volunteer's evidence.
  - An `Attribute` with `record` provenance transcribes the record. One with `derived` provenance is the system's conclusion.
  - `views.layers_view` shows the four layers side by side, and the trace has an *Evidence layers* section.
- **Bug found and fixed.** Values set with a scenario control used to store `str(value)` as their evidence quote, so the coordinator view showed *"False"* as though the volunteer had said it. Control-set values now carry `scenario_control` evidence with **no quote**, and their note says "Set in the scenario controls, not said by the volunteer." A test covers this.

### D-49 · One page, four areas; one replay returns three separately shaped payloads
`Amended by D-53, D-65` · amends D-38

- **Context.** The brief describes one interface with four areas: volunteer view, scenario controls, coordinator view and an expandable decision trace. D-38 had a switch that showed one audience at a time.
- **Decision.**
  - All four areas are on one page.
  - `POST /api/run` with `audiences` replays the journey once, and `BrokerageService.run_views` returns each audience's payload, *shaped on its own*.
  - The volunteer area renders only the volunteer payload, and the coordinator area only the coordinator payload, so the privacy design from D-38 is kept.
  - The per-field editors in the old panel view were removed in favour of the scenario controls.
- **Alternatives.** *Send the panel payload and render everything from it.* That's one less concept, but each area would then depend on data its audience shouldn't see, and the separation would exist only in the client.
- **Consequences.** In a demonstration, one action visibly updates all four areas at once.

### D-50 · Scenario controls are ordinary actions through the same pipeline
`Accepted`

- **Decision.**
  - The online toggle, travel distance, availability presets, safeguarding clearance and ranking policy each add one action to the journey (`correct`, `set_availability`, `verify_credential` or `set_policy`). No control has its own logic.
  - `set_availability` is one step, not two, so the diff names one change.
  - The control presets and the "where is each control now" state are presentation vocabulary in `views.py`, read from the needs on the server. The page holds no domain lists (D-42).
- **Consequences.** The `scenario_controls` scenario proves the point. Switching online off after Case A gives exactly the Case B result, with `online` named as the cause, just as when the volunteer says it in words.

### D-51 · The evaluator rejects expectation keys it doesn't know
`Amended by D-77` · amends D-41

- **Context.** After the renames, `evaluate.py` reported "32/32 claims hold". It should have been 43. The `category` expectations were being **silently skipped**, because the evaluator ignored keys it didn't recognise. A passing evaluation that checks less than it claims is worse than a failing one.
- **Decision.** `check_step` refuses any key not in `KNOWN_KEYS`. The scenarios were moved to `match_level`, and gained separate `relevance` and `feasibility` claims, so the separation is itself demonstrated (for example, in Case B *Digital access buddy* is still strongly relevant but no longer feasible).
- **Consequences.** There are now 57 claims across ten scenarios.
- **Lesson.** Anything that checks behaviour must fail loudly when it can't check, not pass quietly.

### D-52 · Scope: what is deliberately not built
`Amended by D-86`

- **Decision.** No chatbot, conversational agent or generic AI assistant. No authentication, payments, TeamKinetic API integration, production infrastructure, knowledge graph, admin system or cloud deployment.
- **Why.** Each would add surface area without making the brokerage approach easier to see, and some (a chatbot, an LLM) would make it harder to inspect.
- **Where the extension points are.** The `Retriever` and `CatalogueSource` interfaces (D-34, D-35) mark where an embedding retriever or real TeamKinetic data would go, and audiences would be tied to authenticated roles first (D-38). The architecture leaves room for these without building them.

---

## Phase 6: The simulation story

*D-54 and D-55 were introduced in [2d062d6](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/2d062d6), D-57 in [d0d4fdc](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/d0d4fdc), D-56 and the server side of D-53 in [aebca75](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/aebca75), and the page for D-53 in [f9005ec](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/f9005ec).*

### D-53 · The interface tells a story; the server writes it
`Amended by D-62, D-65, D-77` · amends D-49

- **Context.** The brief asks for a clear story: open on a volunteer, then walk through *what we heard → opportunities considered → feasibility → match reasoning → recommendation → coordinator action*. Then a circumstance changes, and the panel can switch to a coordinator view or compare with simple search. D-49's four areas showed everything at once, which suits an expert but doesn't tell a story.
- **Decision.**
  - The page opens with the brief's volunteer already run through the pipeline (the `volunteer_story` scenario).
  - The main column shows six numbered steps.
  - A side column holds the volunteer's words, a prominent **Change circumstance** card, the remaining scenario controls (collapsed) and the journey.
  - Four modes switch the main column: *Volunteer journey*, *Coordinator view*, *Compare with simple search* and *Full decision trace*.
  - Every step's content is built on the server (`views.heard_view`, `views.story_view`). The page only lays it out, and it uses plain labels with no concept ids, stems or retriever names. A test checks this.
- **Alternatives.** *Build the story in the browser from the panel payload.* That's quicker, but it would put interpretation logic (what counts as "weekday evenings", or which preference is an "activity") back into the UI, which D-42 removed.
- **Consequences.** The scenario id `story` collided with the `story` payload key. The NFR6 test, which forbids scenario ids in engine code, caught it, so the scenario was renamed rather than the test weakened.

### D-54 · A recommendation shows fit and status as two separate labels
`Accepted`

- **Decision.**
  - Step 5 shows **Match:** *Strong fit* or *Partial fit* (relevance only) and **Status:** *Confirmed* or *Needs checking* (feasibility only), as two separate labels, with one quoted evidence sentence. Both labels are domain vocabulary (`FIT_LABELS`, `STATUS_LABELS`).
  - In Step 1, a preference at full weight is listed as the *Activity*, and a hedged one ("ideally …") as an *Interest*. This is a display choice built on D-14's weights.
- **Why.** The separation from D-45 is only convincing if a viewer can see it. Form-filling volunteer reads *Strong fit · Needs checking*, and that pairing is the point: relevant, but not yet confirmed.

### D-55 · Every unresolved check completes "Before referral, confirm…"
`Amended by D-69` · amends D-28

- **Decision.** Each UNKNOWN check now carries a `confirm` phrase, written where the check is decided, next to its `action`. For example: "the venue is within the volunteer's 3-mile limit", or "the volunteer's safeguarding clearance is valid for this role". The phrase flows through `Uncertainty` into `CoordinatorBrief.confirm_before_referral`. A conflict adds "with the volunteer that group or team work is acceptable, …".
- **Alternatives.** *Rewrite the existing action sentences into "confirm" form when displaying them.* That's brittle string surgery, and it separates the wording from the rule that produced it.
- **Consequences.** Step 6 and the coordinator view phrase the same uncertainty as a single next step.

### D-56 · The circumstance changes in words, and the transition is computed, never scripted
`Accepted`

- **Decision.**
  - **Change circumstance** sends the volunteer's words, *"I can no longer volunteer online."* (or *"I can volunteer online again."*), through interpretation like any statement. The same pipeline reruns.
  - `views.transition_view(before, after, changes)` compares the two results. It gives *what changed* in plain words, the previous and new recommendations (fit and status), and *why*. For example: a role "dropped out: still relevant (strong fit), but no longer possible: Online, which the volunteer cannot do", or "moved into the top three because a role above it dropped out. Nothing about it changed".
- **Alternatives.** *A toggle that edits the `online` field directly.* That's still available under *More circumstances*. But for the headline moment, going through interpretation shows the whole pipeline responding, not just the feasibility check.
- **Guard against hard-coding.** A test asserts that no engine module and no page script contains any opportunity title. A second test shows that a different change ("I can travel up to 5 miles") produces a different, equally evidenced transition.

### D-57 · The comparison argues two lessons from the run's own data
`Accepted` · amends D-30

- **Decision.** `baseline.lessons` sorts the comparison into **Relevance ≠ feasibility** (keyword results the brokerage finds relevant but impossible or unconfirmed) and **Keyword matching ≠ intelligent brokerage** (roles keyword search misses because the wording differs, roles it returns only for shared words, and the reason the two top results differ). Every sentence names the role and quotes the words or the failed check.
- **Honesty rule.** When a run offers no contrast for a lesson, the lesson says so, and says why the difference is still real (for example, "keyword search never looked at availability, mode, distance or eligibility"). It never invents a contrast.
- **Consequences.** At the opening state, the main contrast is uncertainty: Form-filling volunteer is shown "with no warning". After the change, keyword search still ranks Digital access buddy first, the clearest example of relevance without feasibility.

---

## Phase 7: Evaluation

*D-58 to D-60 were introduced in [86b4261](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/86b4261), with the page tab in [689e4fc](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/689e4fc). The fixes in D-61 were introduced in [332984f](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/332984f) and [924d162](https://github.com/Beloved1310/intelligent-volunteer-brokerage/commit/924d162).*

### D-58 · An evaluation panel: people write the expectation, the system writes the actual
`Accepted` · amends D-41

- **Context.** The brief asks for eight named tests, each recording *input, expected behaviour, actual behaviour, pass/fail and reason*, plus a known limitation, a potential false positive, a potential false negative and a next research question. It also asks the panel not to claim real-world effectiveness.
- **Decision.**
  - The eight tests live in `data/evaluation_tests.json`, with a disclaimer at the top.
  - A person writes the input, the *expected behaviour* in plain words, the observable claims that stand behind it, and the four research notes.
  - `evaluation.run_test` replays the steps and checks every claim. It writes the **actual behaviour** from the system's own output (`actual_behaviour`): what was linked to what, every check, the feasibility, the match level, the placement, conflicts, confirm items, and the causal trace. It never reads the expected text.
  - The **reason** lists the claims that held, or each failed claim with what was observed instead.
  - The same panel is available from `python evaluate.py` (which exits non-zero on failure), from `GET /api/evaluation`, and from the page's *Evaluation* mode, where each test opens in the simulation.
- **Alternatives.**
  - *Write the actual behaviour by hand next to the expected.* That turns the panel into a claim rather than a measurement.
  - *Fold the eight tests into the demonstration scenarios.* They serve a different purpose. Scenarios demonstrate; the panel tests a designed behaviour and records its limits.
- **Disclaimer, enforced.** A test checks that the disclaimer says these tests "do not show" effectiveness "in the real world".
- **Minor.** The loader was first called `load_tests`, which is the name of unittest's own loading hook, so importing it broke test discovery. It is now `load_evaluation_tests`.

### D-59 · Claims that can catch an invented fact, and proof the panel can fail
`Accepted`

- **Decision.** New claim types:
  - `candidate`, `bridge` (these exact words were linked), `conflict`, `eligibility`, `confirm_contains`, `flipped` (this check changed from X to Y at this step), `not_recommended` (at any rank), `no_result` and `all_candidates_excluded`.
  - `text_contains` and `text_excludes`, which search every sentence the system produced about a role: check details, uncertainties, the explanation and the coordinator brief.

  `text_excludes` is what makes Test 8 meaningful. It fails if the system says "Monday", "in person," or "miles away" about a role whose record says none of those things.
- **Proof it can fail.** The evaluation tests make the panel fail on purpose and check that it does:
  - Expecting a mode PASS in Test 2 produces FAIL, with "got fail" in the reason.
  - Forbidding "Thursday evening" for Form-filling volunteer (which its record really states) produces FAIL.
  - An unknown claim key is refused (D-51).

  A panel that can only pass shows nothing.

### D-60 · A test can add an opportunity for its own run, never for the catalogue
`Accepted`

- **Context.** Test 8 needs a listing with missing information, but adding one to `data/opportunities.json` would change every other result and demonstration.
- **Decision.** A test can carry `extra_opportunities`, parsed by the normal record parser and added to the catalogue *for that run only*. `BrokerageService.run_views` accepts the same field, so "Open in the simulation" shows the test's listing too.
- **Consequences.** A test checks that the shared catalogue still has seven records after Test 8 runs. The extra listing goes through exactly the same parsing and provenance rules as a real one.

### D-61 · Writing the tests found three gaps, and they were fixed in the product, not the tests
`Accepted` · amends D-11 and D-22

- **"Online is not possible." wasn't understood.** The interpreter correctly reported it as unused rather than guessing, but it is an ordinary way to rule out online. `ONLINE_NO` now includes "online is not / isn't / is no longer / won't be possible, an option, available, ok".
- **The record parser missed plural times of day.** "Evenings" didn't match `evening`, so a listing that says "Evenings" was recorded as having no time of day. That's an evidence-integrity bug in the conservative direction (a fact lost, not invented), but a bug all the same. Periods now accept a plural.
- **No explicit "no result" message.** When nothing could be recommended, the volunteer saw a softer sentence and the coordinator and panel saw nothing specific. `views.no_result_view` now says **"No suitable confirmed opportunity found."** to every audience, with one reason per role ("would match …, but it is not possible: …") and a next step for the coordinator.
- **Lesson.** Each gap was a place the tests asked for behaviour the brief described but the code didn't yet do. The fix went into the product, and the tests stayed as written.

---

## Phase 8: Interview demonstration

*This phase was not committed separately. Its guided mode (D-62) was replaced in Phase 9 before being committed.*

### D-62 · The demonstration is a guided script over the live run
`Superseded by D-65` · amends D-53

- **Context.** The panel has a few minutes, and should come away with ten specific points: relevance isn't feasibility, wording differs, hard checks come before ranking, missing stays uncertain, recommendations need evidence, coordinators need reasons not scores, circumstances change results, the logic is the same across scenarios, and people decide.
- **Decision.**
  - A new default mode, **Demonstration**, walks through twelve beats in the brief's order: start → describe → understood → find → check → rank → explain → coordinator → change → rerun → changes → why.
  - Each beat names the points it makes, carries a short caption, and renders the *live* content for that stage, using the same functions as the volunteer journey.
  - The change beat applies "I can no longer volunteer online." through the ordinary pipeline. Beats after it show step 2 of the journey, and beats before it show step 1, so *Back* really shows the state before the change.
  - The script lives in `data/demo_guide.json`.
- **Rule that keeps it honest.** The captions are general. A test checks that no caption, stage summary or decision rule names an opportunity, so every specific result on screen comes from the run, never from the script.
- **Alternatives.** *A slide deck or a recorded walkthrough.* Either is easier to rehearse, but it would show a result instead of producing one, and the brief's point is that the logic responds.
- **Consequences.** "What this demonstrates" lists the ten points, each linked to the first beat that makes it, and a test checks that every point is made by at least one beat.

### D-63 · Design decisions and limitations are shown with evidence from the run and the data
`Amended by D-65`

- **Decision.**
  - **How this works** has five expandable stages (Understand, Find, Check, Rank, Explain). Each gives what it does, what it *never* does, its modules, and its live output for the run on screen.
  - **Design decisions** covers five items: hard constraints vs preferences, PASS / FAIL / UNKNOWN, relevance vs feasibility, evidence vs inference, and human confirmation. Each states its rule, shows live instances from `views.design_examples` (for example, "Conversation partner: relevant (partial fit), but not possible (5 miles, beyond the 3-mile limit)"), and links to its decision-log entries. A test checks that those entries exist.
  - **Known limitations** covers seven items, including all six from the brief, plus rule-based interpretation. Each gives what is limited, a figure calculated from the data in use (`BrokerageService.catalogue_facts`: 7 records, 9 concepts and 45 phrases, and 1 of 35 attributes not recorded with 5 derived), and what would address it.
- **Why.** A limitation stated as a measured fact ("9 concepts, 45 phrases") is more useful to a panel than a general admission, and it can't go out of date. If the data changes, the figure changes. A test proves this with a two-record catalogue.
- **Limitations are part of the demonstration.** They sit on the main demonstration page, not in a separate document.

### D-64 · Restrained visual design: a reasoning tool, not an AI dashboard
`Amended by D-65, D-73`

- **Decision.**
  - One neutral palette, with colour used only for meaning: PASS/confirmed, FAIL/excluded, UNKNOWN/needs checking, and derived.
  - The current beat is marked in ink, not accent colour. Text-first panels, tables and quoted evidence carry the content.
  - No chat bubbles, avatars, gauges, sparkline "AI scores" or animated charts. Scores appear only next to their breakdown (D-40).
- **Why.** The brief prioritises clarity, traceability, evidence, uncertainty and decision reasoning, and warns against looking like a chatbot or a generic AI dashboard. Visual weight should go to the evidence and the uncertainty, not to the interface.

---

## Phase 9: Product brief (an intelligent volunteer broker)

*Commit links for this phase will be added once the work is committed.*

### D-65 · One coherent page in the brief's order, instead of modes and a guided script
`Amended by D-72, D-88` · supersedes D-62 · amends D-49, D-53, D-63 and D-64

- **Context.** The product brief asks for *one simple, coherent interactive experience rather than a collection of dashboard widgets or unrelated pages*. It also sets out the order the panel should follow: the idea, what the volunteer wants, what was understood, how roles are found and checked, the ranking, what the coordinator verifies, Case B, and the limits. The page had grown six modes plus a twelve-beat guided script.
- **Decision.**
  - One scrolling page with those eight numbered sections.
  - The volunteer/coordinator switch sits inside the recommendations section, because that's where the two perspectives differ.
  - The decision trace, evidence layers, design decisions and designed-behaviour tests move into a single "For the panel" area at the bottom, still available but out of the story's way.
  - The words come from `data/demo_guide.json`, now organised by section. The beat-by-beat script was removed.
  - Section 1 tells my own reason for the idea (looking for volunteering after moving to the UK), with a caveat that it's a starting point, not a claim about all volunteers, and that the requirements come from the KTP brief.
- **Alternatives.** *Keep the modes and add a "product" mode.* That would add a seventh page to the collection the brief warns against.
- **Consequences.** D-62's guided demonstration is gone; the page order now does its job. The rule from D-62 that captions never name an opportunity is kept and still tested.

### D-66 · One engine: the CLI runs the supplied case files through `brokerage/`
`Superseded by D-82` · amends D-9

- **Context.** `run.py` and `sample_output/` still used the original `broker/` engine, while the interface used `brokerage/`. The rules existed twice, and the CLI didn't inspect the source of truth. The brief says the engine must be the source of truth, that rules must not be duplicated, and that the CLI should stay usable for inspecting the engine.
- **Decision.**
  - `run.py` was rewritten on top of `brokerage/`, keeping its flags (`--both`, `--set`, `--policy`, `--trace`, `--compare`, `--json`).
  - `brokerage/cases.py` builds `VolunteerNeeds` from a case file's structured fields, with every value marked `case_file`, so nothing pretends to come from the statement.
  - The CLI also interprets the statement (Case B on top of Case A, because it describes a change) and prints the field-by-field differences. The only one is "ideally" (interpreter 0.5, file 1.0), and the top three are identical either way.
  - `--both` ends with what changed from A to B.
  - The sample output was regenerated, and a test now fails if it drifts from the engine.
- **Alternatives.**
  - *Delete `broker/`.* That's cleaner, but irreversible from the user's point of view, so it was left unused with its own tests and flagged for removal.
  - *Have the CLI read the statement only.* That would ignore the supplied structured case, which the brief says to use.
- **Consequences.** The interface, the CLI and the tests now share a single set of matching rules.

### D-67 · Every opportunity is checked, so every exclusion has its real reason
`Accepted` · amends D-21 and D-46

- **Context.** Since D-21, roles that retrieval didn't propose were never checked. Community café host and Food parcel packer therefore showed only as "not a candidate", with no real reason. The original CLI had shown both: one excluded by availability, the other feasible but with no match. The brief asks to show *all* excluded opportunities and the actual reason, and to make feasible but weakly matched roles inspectable.
- **Decision.** Feasibility is computed for every opportunity. Retrieval still decides relevance, and a role it doesn't propose is never ranked. Section 4's table covers all seven records, and section 5 lists every excluded role with its failed check and every "feasible but not recommended" role with its reason.
- **Why this doesn't weaken D-21.** D-21 separated relevance from feasibility so that checking a role couldn't make it a recommendation. That still holds: the match level is `not_relevant` whatever the checks say. Checking costs nothing for seven records, and for a real catalogue the same view could be computed on demand.

### D-68 · Distance is a hard check, not a tie-break
`Accepted` · amends D-27

- **Context.** The `distance` tie-break counted an online role as 0 miles, which quietly favoured online roles. The brief says explicitly not to do this: distance is a feasibility question unless the volunteer has expressed a preference for proximity.
- **Decision.** `distance` was removed from the tie-breaks and from the ranking code. A test builds two otherwise identical roles, one online and one in person, and checks that they're ordered alphabetically, not online-first.
- **Revisit when** a volunteer can state a preference for proximity. It would then be a preference, measured as fit, not a hidden tie-break.
- **Consequences.** None of the supplied results change. The rule is now correct rather than accidentally harmless.

### D-69 · Uncertainty is phrased as who must resolve it, and "unknown" never reads as "not held"
`Accepted` · amends D-26, D-28, D-39 and D-55

- **Decision.**
  - Every `CoordinatorBrief` splits what must happen before referral into **Check with the organisation** (gaps in the listing, such as an unrecorded distance) and **Ask the volunteer** (their credentials, their availability, and their flexibility about a conflicting preference). Each item is a complete instruction.
  - The unknown-clearance check now says that it *"needs confirmation; it does not mean they lack valid clearance"*.
  - The labels follow the brief: *Confirmed / Needs confirmation / Excluded* for feasibility, and *Strong fit / Partial fit / No preference match* for fit.
  - A requirement listed as "None listed" carries `basis="not_listed"` and is shown as **NONE LISTED**, "not proof that the organisation has no other checks". A coordinator-verified credential carries `basis="verified"`.
- **Why.** A coordinator can only act on an uncertainty if they know who to ask. "Unknown" and "not held" lead to very different conversations.

### D-70 · Every understood value states its source, and nobody's words are invented
`Accepted` · amends D-48

- **Decision.**
  - Each hard requirement and preference in section 3 states where it came from: "from the volunteer's words", "assumed from the volunteer's words", "set in the controls", "from the supplied case file", or "not stated".
  - The controls now cover everything the brief lists: individual days and times, online and in person separately, travel distance, safeguarding status, and adding, removing or reweighting preferences.
  - A `Bridge` (a link between the volunteer's words and the listing's) records whether its volunteer side came from words (`said_by`), and `Bridge.volunteer_side()` phrases it truthfully.
  - A preference from a case file or a control now reads "You asked for digital support; the listing says…".
- **Bug found and fixed.** Case-file preferences were being described as *You said "(one to one support, set in the scenario controls)"*. That put words in the volunteer's mouth, and named the wrong source.

### D-71 · The other ranking policy's answer is always shown
`Accepted`

- **Decision.** `simulation.policy_alternative` reranks the *same* evaluations under every other policy, without re-checking anything. It returns the order and whether it differs. Section 5 and the CLI show it next to the current ranking, with the trade-off stated: under *Confirmed first*, a confirmed but weaker fit ranks above a stronger fit with an unresolved check, and this is "a policy choice, not an objective truth".
- **Example.** In Case B, *Confirmed first* puts Digital skills facilitator first and *Fit first* puts Form-filling volunteer first. Both are shown, and neither is presented as the right answer.

## Phase 10: Next.js interface

*Commit links for this phase will be added once the work is committed.*

### D-72 · A Next.js interface: one route per section, the Python service stays the only engine
`Amended by D-73, D-79` · amends D-65

- **Context.** The single page (D-65) had grown to eight long sections, plus a panel area, in one 317-line script that built HTML strings. It was hard to find your place in it, hard to link to a section, and hard to change one part without reading the rest. The request was for a Next.js frontend, with clear separation of concerns and real navigation.
- **Decision.**
  - A Next.js (App Router, TypeScript) app in `frontend/`. Each of the eight sections is its own route, in the brief's order (`/`, `/input`, `/understood`, `/checked`, `/recommendations`, `/coordinator`, `/change`, `/limits`). The panel tools have their own group of routes (`/compare` and `/inspect/trace|layers|decisions|tests`).
  - A sidebar, previous/next links and a journey bar on every page keep the story's order. The journey bar shows the latest step, the current top three, **Undo last step** and **Back to Case A**.
  - The layers are separate, and tests enforce it:
    - `lib/` holds `api.ts` (the only module that calls the network), `types.ts`, `actions.ts` (builders for journey actions), `format.ts` (display only) and `routes.ts` (the navigation model).
    - `state/BrokerProvider.tsx` holds the journey and replays it on the server.
    - `components/` holds the shell and shared UI, and never imports features.
    - `features/<section>/` holds one folder per section.
    - `app/**/page.tsx` contains thin pages that hold no state.
  - The engine is unchanged. The interface still sends the journey to `POST /api/run`, and every status, reason and order comes from `BrokerageService`.
  - **Delivery.** `npm run build` writes a static export to `frontend/out`, and `app.py` serves it by clean URL alongside the API. After one build, the demonstration still needs only `python app.py`. During UI work, `npm run dev` serves the pages on :3000 and forwards `/api/*` to `app.py`.
  - The journey is kept in memory only. It survives navigation between pages but not a reload, so nothing is written to browser storage (NFR12).
- **Alternatives.**
  - *Keep one page and add in-page anchors.* That's cheaper, but it doesn't separate the code, which was the main complaint.
  - *A Next.js server (API routes or server actions) in front of Python.* That would add a second server and a second place where logic could leak. The static export keeps the Python service the only backend.
  - *Move the engine to TypeScript.* That would duplicate the rules, which D-66 removed.
- **Consequences.**
  - The interface now needs Node 18.18 or later to build. Running the engine, the CLI and the tests still needs only Python.
  - D-65's order is kept as the route order, but the story is no longer a single scroll. "One coherent experience" now rests on the shared journey bar and previous/next links.
  - If there's no build, `app.py` falls back to the original `web/` page, which is kept for now (see Open questions).
- **Tests.** `NFR5_SeparationOfConcerns` gains three tests: no matching logic in `frontend/src`, the network only through `lib/api.ts` and only to `/api/meta|run|evaluation`, and the layer rules above. `StaticServing` checks clean URLs and that nothing outside the export is served. The story test also checks that no opportunity title is hard-coded in the frontend.

### D-73 · Plain words, a top navigation bar, and a warmer look
`Accepted` · amends D-64 and D-72

- **Context.** Feedback on the Next.js interface was that it didn't feel human. It had too many words, a sidebar instead of familiar navigation, and a grey palette that didn't suit a volunteering product.
- **Decision.**
  - **Words.** `data/demo_guide.json` was rewritten in short, plain sentences. The section titles now tell a story ("Why this exists", "What does the volunteer want?", "What the broker heard", "Best matches", "Before referral", "When life changes", "What it can't do yet"), and the design rules and limitations are one or two lines each. The navigation labels are short ("Tell us", "Heard", "Checked", "Matches", "Next steps", "Life changes"). The engine's own explanations are unchanged, because they are the evidence.
  - **Less on screen by default.** Secondary detail now opens on request. This covers:
    - the reason for each check (Show reasons)
    - the ranking rule and the other rule's order
    - the "possible but not in the top three" and "ruled out" lists
    - why a role is ranked where it is
    - the comparison with the case file
    - Case B's flipped checks and next steps

    On a volunteer's match card, the three checks are chips (✓ Time, ✓ Mode, ? Distance), with the full sentence on hover and for screen readers. Each understood value has an **Edit** button, so the controls appear only when needed.
  - **Navigation.** A standard top bar lists the eight story steps, and a "Behind the scenes" menu holds the panel tools. On narrow screens it becomes a Menu button. Each page shows "Step n of 8" with a progress bar, and ends with Previous/Next buttons. The journey bar is a slim strip with **Undo** and **Start over**.
  - **Look.** The font is Plus Jakarta Sans, self-hosted by `next/font` at build time, so nothing is fetched at runtime. The palette is a teal brand colour on a warm sand background, with a warm accent for the volunteer's words and for change. There are light and dark themes. The pass, fail and unknown colours stay distinct from the brand colour, so a status is never confused with decoration.
- **What D-64 keeps.** It's still a reasoning tool, not a dashboard. There are no charts, scores or animations, and every status shown comes from the engine.
- **Alternatives.** *Shorten the engine's explanation sentences too.* That would change `brokerage/` output, the sample output and the scenario claims for a presentation reason. It's better done as its own decision if the explanations prove too long for volunteers.
- **Consequences.** The four evidence layers, PASS / FAIL / UNKNOWN, and fit vs feasibility are all still visible, but some are one click away. `npm run build` now clears `.next` first, because incremental builds failed with a stale cache.

### D-74 · A footer that summarises the app and links to every page
`Amended by D-75`

- **Context.** The footer was one line of small print. A reader who reaches the end of a page had no summary of what the app does and no way to jump elsewhere without scrolling back up.
- **Decision.** The footer has four columns, which stack on narrow screens:
  - the app's name, a one-sentence summary and a **Try it with your own words** link;
  - **The story**, with all eight numbered steps;
  - **Behind the scenes**, with all five panel pages;
  - **About this prototype**, with honest facts.

  Below them sit the provenance line and **Back to top**.
  - The summary is in `data/demo_guide.json` (`summary`) with the other words, and the test that captions never name an opportunity covers it.
  - The links come from the same `lib/routes.ts` list as the top bar, so the two can't drift apart.
  - The counts (roles, tests) come from `/api/meta` facts, not written into the page.
- **Alternatives.** *A minimal footer with only the credit line.* It's quieter, but it would leave the summary and the honest limits ("fictional roles", "nothing is saved") off every page except the last.
- **Consequences.** Every page now states, in the footer, that the data is fictional and nothing is saved.

### D-75 · A compact footer: two dropdown menus instead of link columns
`Accepted` · amends D-74

- **Context.** D-74's four-column footer repeated the whole site map and a list of facts on every page. Feedback was that it did too much for a footer.
- **Decision.** The footer is two short rows:
  - **Top row:** the logo, a one-sentence summary, and two dropdowns that open upward, **Journey** (the eight numbered steps) and **Behind the scenes** (the five panel pages).
  - **Bottom row:** one line of small print ("TeamKinetic × NTU KTP prototype · 7 fictional roles · nothing is saved") and **Back to top**.
  - The dropdowns close on an outside click, on Escape and after navigating.
  - The summary in `data/demo_guide.json` is now one sentence.
  - The links still come from `lib/routes.ts`, and the role count from `/api/meta`.
- **Alternatives.** *No links in the footer at all.* It's the simplest option, but a reader at the bottom of a long page would have to scroll back up to move on.
- **Consequences.** On desktop the footer is about 130px tall, down from about 450px. The honest limits ("fictional", "nothing is saved") are still on every page.

### D-76 · The dev server and the build use separate folders
`Accepted` · amends D-73

- **Context.** With `npm run dev` open, running `npm run build` broke the dev server ("Cannot find module './897.js'" from `.next/server/webpack-runtime.js`). The build had also been failing on and off ("Cannot find module for page: /_document", "no direct app page entry found for /icon.svg"). D-73 put this down to a stale cache. The real cause was that both commands wrote to the same `.next` folder, so each one deleted or replaced files the other was using.
- **Decision.** `next.config.mjs` chooses the output folder by Next's `phase`: `.next-dev` for the dev server and `.next` for builds. The `prebuild` clean only touches `.next`, so it can't affect a running dev server.
- **Verified** by running a dev server and a production build at the same time. The build exports, and the dev server keeps serving every route, before and after.
- **Consequences.** A dev server that was started before this change still uses `.next` and must be restarted once.

### D-77 · Split the views, register the evaluator's checks, and keep ranking pure
`Accepted` · amends D-51 and D-53 · commit: (to be added)

- **Context.** A clean-code review of the engine found three places that would get harder to change as the project grows:
  - `views.py` had reached 648 lines and eleven unrelated jobs: the audience payloads, the story, the transition, the design examples and shared wording.
  - `check_step` was a 95-line `if` chain, and the list of known expectation keys was kept by hand beside it. A key could be listed without a check, or the reverse.
  - `rank()` writes each role's `RankingDecision` onto the evaluation. To show the other policy's order (D-71), `ranking_under` had to deep-copy every evaluation first.

  Separately, the same idea was spelled out as a string literal in several places: `"excluded"`, `"pass"`, `"claimed"`, `"credential."`, `"relevant_but_uncertain"`. The "excluded" and "feasible but not recommended" lists were computed twice, once in the story and once in `run.py`, and in different orders.
- **Decision.**
  - **Three presentation modules, each with one job.** `wording.py` holds the plain-language text for values and sources. `views.py` holds the per-audience payloads. `story.py` holds the panel's narrative: what was heard, the story steps, the transition and the design examples. `NFR5_SeparationOfConcerns` assigns both new modules a layer: `wording` depends only on `domain`, and `story` never imports `views`.
  - **A registry for the evaluator.** Each expectation key is a small function registered with `@expectation("key")`. `KNOWN_KEYS` is derived from the registry, so a key can't be accepted without a check. Claims are reported in registration order, which is the order they were reported in before. D-51's rule still holds: an unknown key fails loudly. A test checks that every registered key is documented in the module docstring.
  - **Pure ordering.** `ranking.order()` returns the order without changing anything. `rank()` uses it and then records the decisions. `ranking_under` uses `order()`, so there is no deep copy, and a test checks that the evaluations are unchanged afterwards.
  - **One name per idea.** The domain now names credential statuses, uncertainty kinds and sides, check bases, field prefixes and the unrecognised-requirement marker, and the stages use those names. `BrokerageResult.infeasible` and `BrokerageResult.feasible_not_recommended` define the two lists once; the story and the CLI both use them. A test checks that the recommended, feasible-but-not-recommended and excluded lists cover every opportunity exactly once.
  - Smaller fixes in the same pass:
    - each check function in `feasibility.py` builds its results through one local helper, which removes repeated arguments and misaligned lines;
    - `who_to_ask` is computed once per brief, not three times;
    - the case files are read from disk once;
    - the unused `BrokerageResult.profile` alias is removed.
- **Alternatives.**
  - *Make `views` a package.* This would allow finer splits, but the layering test treats each module file as a layer. Three flat modules keep that test simple.
  - *Stop `rank()` writing to evaluations at all.* This is cleaner, but every view reads `e.rank` and `e.ranking`, so it would touch every consumer for little gain. A pure `order()` beside it removes the one place the side effect caused harm.
- **Consequences.**
  - No output changed: `sample_output/both_cases.txt` is byte-identical, and all 71 claims still hold.
  - Code that imported `transition_view` or `availability_phrase` from `brokerage.views` now imports them from `brokerage.story` and `brokerage.wording`. `run.py` and `simulation.py` were updated.

### D-78 · Reject bad input at the boundary; never drop or coerce it silently
`Accepted` · amends D-42 · commit: (to be added)

- **Context.** The same review found inputs that were accepted when they should have been refused:
  - `apply_correction` quietly dropped day or period names it didn't recognise (`["Monday"]` became no days at all). It also accepted any credential status, a negative or NaN distance, a zero weight and an unknown concept, and turned any value for `online` into a boolean (`"no"` became true).
  - `/api/run` crashed with an unhandled `AttributeError` on a JSON body that wasn't an object. A query string sent `/api/meta` to the static files. A bad `Content-Length` was not checked.
  - An unknown policy or audience failed only after the whole journey had been replayed, with a bare `KeyError`.

  This is the same failure as D-51, and D-4's rule applies: a value the system can't use must be visible, never silently turned into something else.
- **Decision.**
  - **Corrections.** Invalid values raise `ValueError`, and the message names the valid choices. `null` still clears a value.
  - **Journeys.** `simulation.ACTIONS` lists each action with the fields it needs. A malformed step (not an object, an unknown action or a missing field) fails with a message that names the problem.
  - **The service.** `BrokerageService.handle_run` validates the whole request before doing any work: the body shape, the steps, the policy, the audiences and any extra records. `app.py` keeps only the transport:
    - a table of GET routes
    - routing on the path alone, ignoring query strings
    - a checked `Content-Length` (413 if too large)
    - one place where errors become a 400 with a message and no traceback

    A test starts the real handler on a spare port and checks those responses, along with the existing rule that nothing outside the static root is served.
  - `run.py` reports a missing or unreadable case file in one line instead of a traceback.
- **Alternatives.**
  - *Validate in `app.py`.* That would put rules in the presentation layer (D-42), and they couldn't be tested without a socket.
  - *A schema library.* That would break D-1 (standard library only). The checks are short enough to write by hand.
- **Consequences.** A request that used to half-work, such as an unknown day name, now returns a 400 that says why. The interface sends only values taken from `/api/meta`, so it is not affected. There are 24 new tests in `tests/test_reliability.py`.

### D-79 · The interface never guesses: stable ids from the server, a queued journey, and a browser check
`Accepted` · amends D-72 · commit: (to be added)

- **Context.** A clean-code review of `frontend/src` found the page doing work D-42 and D-72 say belongs to the engine. Some of it was simply wrong:
  - **Keyed on wording.** The Edit controls were found by each row's English label (`"Maximum travel"`), so rewording a label would silently remove its control. The "Still unknown" list was found by matching the display text `"Needs confirmation"`.
  - **Domain values in the page.** The page hard-coded the list of clearance statuses and the "if possible" weight of 0.5. The keyword comparison mapped match levels to labels itself, and fell back to **"Confirmed"** for any level it didn't know. That invented a status.
  - **An unverified claim.** The case-file note always said "The top three are the same either way". That's true for the supplied cases, but not after an edit.
  - **Bugs.**
    - The next steps after Case B read "ask the organisation Confirm the venue…", because each item is already a full instruction.
    - The statement form moved on to the next page even when the run had failed.
    - `push` built on the steps from the last render, so a second action sent before the first returned replaced it.
    - Requests had no timeout.
    - Once the error was dismissed after a failed first load, the page was blank, with no way to retry.
    - The mode and clearance selects stayed active while a run was in progress.
  - **Duplication.** The two navigation dropdowns had a copy each of the same state and outside-click code. The logo SVG appeared twice, and the check labels were defined twice. The footer fell back to a hard-coded "7" roles.
- **Decision.**
  - **The server sends what the page needs, so the page never infers it.**
    - Each requirement row has a stable `id` (`availability`, `mode`, `distance`, `eligibility`, `avoid.<x>`).
    - `meta.vocabulary.hedged_weight` comes from `domain.HEDGED_WEIGHT`, which the interpreter now uses too.
    - Each keyword-search row carries a `brokerage_label`.
    - "Still unknown" comes from `story.reasoning[].unknowns`.

    `FrontendContract` in `tests/test_reliability.py` checks that each of these fields exists, so a change on either side fails a test instead of silently breaking the page.
  - **A queued, honest journey.** `BrokerProvider` tracks two journeys. *Confirmed* is what the page shows; *intended* adds any action still in flight. A new action builds on the intended journey, and a failure falls back to the confirmed one. `run`, `push`, `undo` and `startCaseA` resolve to whether the engine answered, so callers can act on it (the form only moves on after a success). `retry()` reloads `/api/meta` or reruns the journey, and `<Ready>` offers **Try again**. The evaluation is fetched at most once, however often it is requested.
  - **The API client.** Every call has a 20-second timeout, and failures become an `ApiError` with a message a person can act on ("Could not reach the broker. Is `python app.py` running?").
  - **One component per idea.**
    - `DropdownMenu`: closes on navigation, on an outside click, and on Escape, which returns focus to the toggle.
    - `LogoMark`.
    - `CHECK_LABELS` and `STATUS_SYMBOL`.
    - The page artwork, moved to `lib/pageArt.ts` as data.
  - **Clearer code.** `tsconfig.json` turns on `noUnusedLocals` and `noUnusedParameters`. The distance box rejects anything that isn't a number zero or above, and says why. Every control is disabled while a run is in progress.
  - **A browser check.** `npm run check:browser` starts headless Chrome against a running `python app.py` and drives it through the DevTools protocol, with no new dependency. It checks the three flows most likely to break: applying Case B (with the wording of the next steps), a failed run (the form must stay put and show the reason), and an unreachable broker (**Try again** must recover). It needs Node 20+ and a local Chrome, so it isn't part of `unittest`.
- **Alternatives.**
  - *Playwright.* It's the standard tool, but it would add a large dev dependency and a browser download for ten checks. The DevTools protocol does the job with what is already installed.
  - *Keep the label keys and add a test that the labels exist.* That still ties behaviour to wording that D-73 deliberately keeps rewriting.
- **Consequences.**
  - The engine's output is unchanged: the sample output is byte-identical and all 71 claims hold. The new fields are additions.
  - The interface is unchanged in the supplied cases, except for two things that were wrong before: the next steps now read correctly, and the case-file note no longer makes a claim it can't check.
  - This moves the "interface check in CI" open question forward: the check exists, but nothing runs it automatically yet.

### D-80 · Data stays in JSON files, and the cases and catalogue are checked against JSON Schemas
`Accepted` · amends D-33 · commit: (to be added)

- **Context.** A reviewer is likely to ask why the data in `data/` is plain JSON files rather than YAML, CSV or a database. Separately, the case files and the catalogue had no shape check. A misspelt field (`max_distance` for `max_distance_miles`, `when_were` for `when_where`) was read as *not stated*. By D-4 that comes out as UNKNOWN, so the result looks honest when it is really caused by a typo. D-33 checked only the concepts and the ranking policy, and D-78 checked only requests.
- **Decision.**
  - **Keep JSON.** The data is already separate from the rules (D-20, D-33), so changing the format wouldn't make the build more data-driven. It would only change the notation.
  - **Schemas.** `data/schemas/case.schema.json` and `data/schemas/opportunities.schema.json` are standard JSON Schema (draft 2020-12). Each data file names its schema in a `$schema` key, so an editor checks it as it is typed.
    - Unknown fields are refused. Keys starting with `_` are notes and must be text.
    - Days, periods, modes and credential statuses are enums. A weight must be above zero, because a zero weight used to be dropped silently. A distance must be zero or more, or `null` for "not stated". NaN is refused.
    - Only the fields the engine needs are required: `case` and `statement` for a case, and `id`, `title` and `record.involves` for a record. A missing optional field still means *not stated*, as D-4 requires. It isn't turned into an error.
  - **Validator.** `brokerage/schema.py` is a standard-library validator for just the keywords the schemas use. A schema that uses any other keyword is refused when it is loaded, because an ignored keyword would be a check that always passes. It reports every problem at once, with a path such as `requirements.days[0]`. `SchemaError` is a `ValueError`, so the service's existing 400 handling (D-78) covers it.
  - **Where the checks run.** `load_case` and `JsonCatalogue.raw` check whole files, and the catalogue check also refuses repeated ids. `parse_opportunity` checks each record, which also covers `extra_opportunities` sent to the service and those in the evaluation tests. `run.py` checks a case again after `--set`, and reports a bad value in one line.
  - **No drift.** `tests/test_schema.py` checks that the schema enums equal `WEEK`, `PERIODS` and `CREDENTIAL_STATUSES` in `domain.py`.
- **Alternatives.**
  - *YAML.* It allows comments, which is the one thing JSON lacks here (hence the `_note` keys). But it needs a third-party parser (D-1), and its implicit typing can turn `no` into `false`. The determinism test (D-32) and the sample-output check rely on exact round-trips.
  - *CSV.* Records, scenarios and cases are nested. Flattening them would lose the verbatim/structured split (D-22).
  - *SQLite or another database.* There are seven records and two cases, and D-44 measured no need. `CatalogueSource` (D-35) is already where a real store would plug in.
  - *The `jsonschema` package.* It's the standard validator, but it would break D-1, as D-78 noted. The keywords used here take about 150 lines to support.
  - *Write the checks in Python, as D-33 does.* An editor can't use them, and the expected shape would only be visible in code.
- **Consequences.**
  - Engine output is unchanged: `sample_output/both_cases.txt` is byte-identical and all 71 claims hold.
  - A misspelt or out-of-range field now fails at load time and names the field, instead of reading as UNKNOWN.
  - When the vocabulary grows (a new day or credential status), both the schema and `domain.py` must change. The drift test fails until they match.
  - Preference names are checked for shape only, not against `concepts.json`. `check_against_case` still shows an unknown concept as a difference from the case file.
- **Revisit when** real TeamKinetic catalogue data arrives: the catalogue then moves behind `CatalogueSource` (D-35) and the schema becomes the contract for that adapter. Also revisit if non-developers start editing cases or scenarios by hand. YAML's comments may then be worth the dependency.

## Phase 11: Repository tooling

### D-81 · Husky git hooks enforce the pre-commit rule
`Amended by D-83` · commit: (to be added)

- **Context.** The rule that tests and `evaluate.py` must pass before a commit was written down but not enforced. A docstring trim then broke `EvaluationRegistry` (D-77), and that went unnoticed until the next review.
- **Decision.**
  - A root `package.json` exists only for tooling. It pins `husky` 9.1.7, and its `prepare` script installs the hooks on `npm install`.
  - `.husky/pre-commit` runs `unittest discover tests` and `evaluate.py`. When `frontend/` files are staged, it also runs the frontend typecheck. The whole hook takes about 2 seconds.
  - `.husky/commit-msg` requires a non-empty subject of 72 characters or fewer, with no full stop at the end.
- **Alternatives.**
  - *The `pre-commit` Python framework.* It would keep the tooling in Python, but it adds a dependency and its own configuration format. Node is already required for the interface (D-72).
  - *Husky inside `frontend/`.* Hooks are repo-wide, and most commits touch only Python, so the root is the honest place for them.
  - *Running `npm run build` or `check:browser` in the hook.* Both are too slow for every commit, and the browser check needs a running server. They belong in CI.
- **Consequences.**
  - The engine still needs only Python (D-1). The hooks need Node, but only for people who commit.
  - The hook tests the working tree, not just what is staged, so unstaged edits can make it pass or fail. `git commit --no-verify` skips it in an emergency.

### D-82 · A web application only: remove the command line and the original engine
`Accepted` · supersedes D-9 and D-66 · commit: (to be added)

- **Context.** The project kept a command line beside the interface. D-9 built the new application next to the original CLI, and D-66 moved `run.py` onto `brokerage/` because the product brief asked for the CLI to keep working. With the Next.js interface in place (D-72), the owner decided the product is the web application, and asked for the CLI to go. Keeping it had a cost: every engine change also meant regenerating `sample_output/both_cases.txt`; `run.py` had its own copies of display logic (D-77 removed two); and the unused `broker/` engine still sat in the repo with 13 tests.
- **Decision.** Remove the CLI and everything that existed only for it:
  - `run.py`
  - `simulate.py` (a terminal printout of the scenarios)
  - `sample_output/` and the test that kept it current
  - the original `broker/` engine and `tests/test_broker.py`
  - `cases.needs_from_case`, which built needs from a case file's structured fields for the CLI
  - the tests that ran `run.py`

  The brief's behaviour tests in `tests/test_product.py` now run the supplied cases as the web application does: Case A is described, then Case B is applied as a change, both read by the interpreter.
- **What stays.**
  - The case files and their schema checks (D-80). The interface loads both cases, and the page still compares the interpreter's reading with each file's structured fields (`check_against_case`).
  - `evaluate.py`. It is the developer check that the pre-commit hook runs (D-81), not a product feature. The web app shows the same tests under *Behind the scenes → Tests*.
- **Alternatives.**
  - *Keep `run.py` as a hidden debugging tool.* That would still be a second interface to keep in step with the engine, which is the cost this decision removes. *How it decided* in the web app shows every check for every role.
  - *Remove `evaluate.py` too.* The pre-commit hook and CLAUDE.md depend on it, and it runs in about a second without a browser.
- **Consequences.**
  - The matching rules now exist in exactly one place, which closes the "Removing `broker/`" open question.
  - The supplied cases are no longer run from their structured fields anywhere. The only difference between the two readings (the weight of "ideally") is still shown on the page.
  - The deleted files can be recovered from git history (last present in `95d1cd2`).
- **Revisit when** someone needs to run cases in batch, or from a script. That would be an API client of `BrokerageService`, not a second interface with its own logic.

### D-83 · A pre-push hook runs the frontend build and the browser check
`Accepted` · amends D-81 · commit: (to be added)

- **Context.** D-81 kept `npm run build` and `check:browser` out of the commit hook because they're too slow for every commit, and left them for a CI that the project doesn't have yet. Until then nothing ran them, so a broken build or a broken flow could be pushed.
- **Decision.** `.husky/pre-push` runs the unit tests and `evaluate.py`. If the commits being pushed touch `frontend/`, it also runs:
  - the typecheck
  - the production build
  - `check:browser`, against `app.py` started on a spare port (8765, or `BROKER_CHECK_PORT`) and stopped afterwards

  The changed files come from the refs git passes the hook. When the remote has commits that aren't available locally, the hook can't tell what changed, so it runs every check.
- **Alternatives.** *Always build.* That's simpler, but it adds about 16 seconds to pushes that change only Python.
- **Consequences.**
  - A Python-only push takes about 1 second, and a push with frontend changes takes about 20 seconds.
  - Without Chrome, the hook skips only the browser check, and says so.
  - This is a local stand-in for CI, not a replacement. The "Interface check in CI" open question still stands.

### D-84 · Split modules by job, not by length
`Accepted` · commit: (to be added)

- **Context.** The question was whether to split the code until files average about 100 lines. The frontend already averages about 45 lines a file, and the Python engine about 180, with most modules being one pipeline stage. A line target would split code that changes together, so one change would touch several files. Three modules did hold two jobs each, with different reasons to change:
  - `knowledge.py` held the concept map (how wording is matched) and the catalogue (how records are loaded and parsed). It also defined the `data/` path, so `ranking` and `cases` imported the concept-map module just to find a folder.
  - `evaluation.py` held both the scenario-claim checkers and the evaluation panel.
  - `interpret.py` held both reading the volunteer's words and applying corrections made in the controls, which are nobody's words.
- **Decision.** Split each one by job; leave everything else as it is.
  - `knowledge.py` becomes:
    - `concepts.py`: stemming, `ConceptMap`, `label`
    - `catalogue.py`: `parse_opportunity`, `CatalogueSource`, `JsonCatalogue`
    - `paths.py`: only `DATA`
  - `evaluation.py` becomes `claims.py` (the checker registry, `check_step` and the scenario run) and `evaluation.py` (the panel). The panel's use of the private `_rec` became the public `recommendation_for`.
  - `interpret.py` keeps the reading; `corrections.py` takes `apply_correction` and its validators. The shared ordering helper moved to `domain.in_order`, so the two modules don't depend on each other.
  - The layering table in `NFR5_SeparationOfConcerns` names each new module. It's tighter than before: the matching stages may use the concept map but not the catalogue, so only the pipeline, the simulation and the service load data. `interpret` and `corrections` may not import each other.
- **Alternatives.**
  - *Split to a line target.* Size is a hint about where to look, not the rule. `feasibility.py` (205 lines) is four checks that always change together, and splitting it would scatter one rule across files.
  - *Split `domain.py` (about 500 lines).* It is one job, the shared vocabulary and data model, and holds no logic. Almost every module imports it, so splitting it would add imports everywhere for no gain in clarity.
  - *Keep `knowledge.py` as a shim that re-exports the new modules.* Nothing outside the repo imports it, and a shim would keep two names for one thing.
- **Consequences.** No behaviour changed: all 182 tests, 71 scenario claims and the browser check pass. Code that imported from `brokerage.knowledge`, from `brokerage.evaluation` (for the claims), or `apply_correction` from `brokerage.interpret` now imports from the new modules. Every caller in the repo was updated.

### D-85 · Document the API with OpenAPI and a local Swagger UI, tested against the server
`Accepted` · commit: (to be added)

- **Context.** The web application talks to the engine only through four HTTP routes (D-42), but nothing described them. Each request's shape, its actions, the audiences and the error messages could only be learned by reading `service.py` and `simulation.py`. The owner asked for Swagger documentation, linked from the README.
- **Decision.**
  - **The spec.** [docs/api/openapi.json](api/openapi.json) is an OpenAPI 3.1 description of every route. It covers each action as its own schema, the run request, each audience's journey, the reference data and the two evaluations. It has working request examples (Case A, Case B, a correction, a verification, the other policy, a single audience) and the real error messages. `app.py` serves it at `/api/openapi.json`.
  - **Swagger UI, local and pinned.** `swagger-ui-dist` 5.34.1 is vendored in `docs/api/vendor/swagger-ui/`: two files plus the licence. Their SHA-256 hashes are recorded in `VERSION.md`, and `app.py` serves the page at `/api/docs`. The page loads nothing from the internet, so the documentation works offline, like the rest of the app (D-1). Files are served only from `docs/api/`, using the same path-escape guard as the static pages.
  - **Kept honest by tests** (`tests/test_api_docs.py`). The test checks that:
    - the documented routes and the served routes are the same set
    - every `$ref` resolves
    - each request example matches its schema, runs through the service, and its real response matches the documented response schema
    - each documented error message is exactly what the server says for the bad request behind it
    - the enums (audiences, policies, actions, days, periods, credential statuses) equal the engine's vocabulary
    - the three GET responses match their schemas
    - the docs page and its files are served, load nothing external, and match their recorded hashes

    The responses are checked with the project's own validator (D-80), so no new dependency is needed.
- **Alternatives.**
  - *Load Swagger UI from a CDN.* That's the usual way, but it would make the documentation the one part of the app that needs the internet, and would load unpinned third-party code into the page.
  - *Generate the spec from the code.* The routes are four lines in `app.py`, and the request shapes are spread across hand-written validators. A generator would be more code than the spec. Testing the spec against the running service gives the same guarantee: it cannot drift without a failing test.
  - *ReDoc or a hand-written Markdown page.* The owner asked for Swagger, and **Try it out** is the most useful part for an API reviewer.
- **Consequences.**
  - About 1.9 MB of vendored, minified third-party files sit in the repo. Upgrading Swagger UI is a deliberate step, described in `VERSION.md`.
  - A change to a route, a request field or an error message must update the spec in the same change, and CLAUDE.md says so.
  - Swagger UI has been driven in headless Chrome against a running server: it rendered the spec, **Try it out** sent the Case A example to `/api/run`, and the engine answered 200 with Digital access buddy first. No request left the machine. That check is not yet automated.
- **Revisit when** the API is used by anything other than this interface (it would then need versioning and authentication, D-38), or the vendored Swagger UI needs a security update.

### D-86 · Deploy as one Vercel project: static pages plus one Python function per API route
`Accepted` · amends D-52 · commit: (to be added)

- **Context.** The owner wants to deploy from GitHub with Vercel, as one deployment. D-52 ruled out cloud deployment to keep the prototype focused. A public demo link is a narrower exception: it adds no infrastructure the code depends on, and `python app.py` stays the way to run it. Vercel doesn't run a long-lived Python server like `app.py`, so the API needed a form Vercel can run.
- **Decision.**
  - **One project, at the repository root.** Vercel's Python functions "include all files from your project that are reachable", so functions at the root can use `brokerage/` and `data/` as they are. `vercel.json` sets everything, so the dashboard needs no settings:
    - framework *Other*
    - `installCommand` installs only `frontend/`, not the root git-hook tooling
    - `buildCommand` is `scripts/vercel-build.sh`
    - `outputDirectory` is `frontend/out`
    - `cleanUrls` serves `/checked` from `checked.html`, as `app.py` does
    - `includeFiles` and `excludeFiles` keep the function bundle to `app.py`, `brokerage/` and `data/`
  - **One function per route.** `api/meta.py`, `api/run.py`, `api/evaluation.py` and `api/evaluate.py` each subclass `app.Handler`. Vercel serves each `api/*.py` at its file path, and supports a `handler` class that inherits from `BaseHTTPRequestHandler`. So there are no rewrites (the docs leave unclear which path a rewritten function sees), and the validation, body limit and no-logging rule stay in one handler. Each file adds the repository root to `sys.path`, because the docs don't say it is there.
  - **Pages and API docs are static.** The pages are the same export `app.py` serves. The build script copies the Swagger page, its pinned files and the spec to the paths `app.py` uses (`/api/docs`, `/api/docs/`, `/api/openapi.json`).
  - **Tests** (`tests/test_deploy.py`) check that:
    - there is exactly one function file per served route, and nothing else in `api/` (a helper module there would become a function)
    - each function is only `app.Handler`, and loads from a clean, isolated interpreter in another folder
    - the config bundles what the engine reads, and installs only the frontend
    - the build copies every file the Swagger page loads
- **How it was checked before any deploy.**
  - The build script ran locally.
  - The four functions ran from a copy holding only the bundle's files, behind a stand-in for Vercel's routing: static files first with clean URLs, then `/api/<name>` to its function.
  - Every page, docs route and API route returned the expected status. The browser check passed 10/10, and Swagger UI's **Try it out** ran Case A through the function.
  - That proves the files and the layout, not Vercel itself.
- **To confirm on the first preview deploy.** The docs don't settle three things:
  - whether Vercel's Python detection treats the root `app.py` as an app entrypoint (`app.py` is on its list of entrypoint names; `"framework": null` and the `api/` functions should take precedence)
  - whether `404.html` is used for missing pages
  - whether `includeFiles` is needed at all (it is kept, to be safe)
- **Alternatives.**
  - *A container on Cloud Run, Render or Fly.io, with `app.py` unchanged.* This is the fallback if Vercel's Python runtime proves awkward.
  - *One catch-all function with a rewrite.* One file instead of four, but it depends on rewrite behaviour the docs don't specify.
  - *Frontend on Vercel and the API elsewhere.* Two deployments, CORS and two URLs, for no gain at this size.
  - *Let Vercel build Next.js natively.* Then Vercel and `app.py` would serve different artefacts.
- **Consequences.**
  - Production is live at [https://intelligent-volunteer-brokerage-fro.vercel.app/](https://intelligent-volunteer-brokerage-fro.vercel.app/). Every push can deploy, with a preview URL per branch.
  - The link is public, with no sign-in: acceptable only for fictional data (D-38 still applies).
  - Vercel's Hobby plan is for non-commercial use.
  - Vercel records request metadata (paths and statuses), though never bodies, because the handler prints nothing. This is weaker than running locally, where nothing is recorded (NFR12).
- **Revisit when** the preview deploy shows one of the three unknowns behaving differently, or when the app holds real data.

### D-87 · The honest framing is required wording, and its test proves it catches weaker versions
`Accepted` · amends D-73 · commit: (to be added)

- **Context.** A copy-editing pass on `data/demo_guide.json` (in the spirit of D-73) shortened two lines that the brief's framing depends on:
  - The caveat lost "not a claim that every volunteer feels the same". It also lost "exercise" from "KTP exercise brief".
  - The principle lost "Don't just recommend what sounds relevant" and "what remains uncertain".

  The test then failed, and was first loosened to accept the new wording. That made the test pass by making the guarantee weaker. The owner's ruling: the framing cannot be weaker; fix the wording, not the test.
- **Decision.**
  - The original wording is restored.
  - `tests/test_demo.py` holds the required phrases in one table, `REQUIRED_FRAMING`:
    - `personal`: where the idea came from
    - `caveat`: that it is one person's experience, not a claim about every volunteer, and that the cases come from an exercise
    - `principle`: that relevance alone is not enough, and that what remains uncertain is said clearly
  - A second test feeds in every weaker version seen so far and requires each one to be caught, so the test shows its own strength.
  - The phrases live in `data/required_framing.json`, the one list read by both checks below, so they can't drift apart.
  - **They must reach the page, not only the data file.**
    - A unit test, run on every commit, checks that the home page uses `IdeaView` and that `IdeaView` renders `idea.personal`, `idea.caveat` and `idea.principle`. Deleting `{idea.caveat}` fails it.
    - `npm run check:browser`, run on push, opens the home page in Chrome and requires all six phrases in the visible text.
  - Each check was broken on purpose to show it fails: the caveat was removed from the component, and the caveat was weakened while the server ran. Both were caught, and the browser check named the missing phrase.
- **Alternatives.** *Check meaning with looser patterns.* That's what failed: a pattern loose enough to survive rewording also accepted the weaker framing.
- **Consequences.** These phrases can change only through a new decision entry, not a copy edit. Other guide text stays free to be reworded under D-73.
- **What no test can catch.** A sentence that keeps every phrase but undermines it ("…not a claim that every volunteer feels the same, though most do"), or an edit that loosens `data/required_framing.json` itself. Both are left to review, which is why changing the file needs a decision entry.

### D-88 · The coordinator gets their own heading: empty until the volunteer acts, then pick an opportunity
`Amended by D-89, D-91` · amends D-65 · commit: (to be added)

- **Context.** The coordinator's view sat in two places: a **For the coordinator** toggle on the volunteer's Matches page, and the "Before referral" step in the journey. The owner wanted the coordinator to have their own heading in the top bar, empty until a volunteer has asked for something, and then able to choose which opportunity to look at.

  The question was whether that needs state. A real coordinator inbox, with requests from many volunteers seen later by someone else, would need server storage, sign-in, consent and retention rules. That reverses NFR12 and D-38, and the brief says "do not add unnecessary personal-data storage". The same workflow inside one browser needs none of that.
- **Decision.** Build the in-browser version.
  - **Three headings.** The top bar shows **Journey**, **For coordinators** and **Behind the scenes**. The journey is the volunteer's story, now seven steps. "Before referral" and the coordinator toggle become one page at `/coordinator`, so nothing is shown twice. Matches shows only the volunteer's cards, plus a link to the coordinator page.
  - **Empty until a person acts.** The app still opens on Case A, already run, so the journey pages have something to show. `BrokerProvider` tracks one flag, `hasVolunteerInput`:
    - false for the automatic opening and after **Start over**
    - true after anything a person does: sending a request, correcting a value, applying a change

    It lives in memory like the journey, so nothing is stored or shared.
  - **Choose an opportunity.** The page shows:
    - what the broker understood about the volunteer, as values, without their own words (as in the coordinator API audience, NFR12)
    - every opportunity, grouped as the engine sorted them: matched (by rank), possible but not in the top three, and ruled out

    Choosing one shows what to do about it. A match shows its verdict, what to ask the organisation and the volunteer, why it ranks there, and anything worth confirming. A possible role shows why it isn't recommended and what is open. A ruled-out role shows the hard requirement it fails. The top match is selected first, and the choice survives a rerun as long as that role is still listed.
  - **The ranking rule moves here.** Choosing a policy is the coordinator's decision, so the control left the volunteer's page.
  - **The guide.** The journey sections in `data/demo_guide.json` are numbered 1–7. The coordinator section keeps its words, with `"heading": "For coordinators"` instead of a step number.
- **Checked.** The browser check gained a flow: on a fresh visit the page says "No volunteer to review yet". After the volunteer sends their request, it fills in, reached through the top bar without a reload. The top match is selected first, and choosing a ruled-out role shows its reason (15/15). These were also checked by hand:
  - **Start over** empties the page again.
  - A match with open checks shows who to ask.
  - Matches no longer has the toggle.
  - The verdict no longer gets a second full stop. The engine's reworded verdict already ends in one, and the old card added another.
- **Alternatives.**
  - *Keep "Before referral" in the journey as well.* The same content would appear twice, under two names.
  - *Empty until the form is submitted, not after any action.* Then a correction or applying Case B would leave the coordinator with nothing, though the volunteer has clearly acted.
  - *A real coordinator inbox.* That's the product, not the prototype, and it is an open question below.
- **Consequences.**
  - The demonstration's order changes: the coordinator is shown from the top bar after Matches. The runbook says so.
  - One browser still plays both roles. It shows the coordinator's workflow, not the separation between two people.
- **Revisit when** volunteers and coordinators are different people on different devices. That needs the inbox, storage, sign-in and retention described in Open questions.

### D-89 · One heading per audience, each screen reading its own payload; only coordinators verify
`Accepted` · amends D-88 and D-65 · commit: (to be added)

- **Context.** After D-88 the owner asked whether volunteer and coordinator were the only concerns to separate. They weren't. A review found four overlaps:
  1. **A volunteer could verify their own safeguarding clearance.** The volunteer's clearance control offered **verified**, which turned a role from "needs confirmation" to Confirmed. That broke the rule behind "unknown clearance means needs confirmation": only a coordinator verifies.
  2. **Every screen read the panel payload.** The server has shaped three payloads since D-38: `volunteer` (plain language, NFR13), `coordinator` (never the volunteer's words, NFR12) and `panel` (everything). The page asked for `panel` only, so the separation existed in the API and the interface didn't use it.
  3. **Coordinator content sat on volunteer pages.** The Change page listed the coordinator's next steps, and Matches showed every ruled-out role.
  4. **Presentation material sat inside the journey.** "Why it exists" and "Limits" are for the people the prototype is shown to, not for a volunteer.
- **Decision.**
  - **Only a coordinator verifies.** `meta.vocabulary.self_reported_credential_statuses` (every status except verified) drives the volunteer's control. Once a clearance is verified, the volunteer sees it as read-only. On the coordinator page, an unconfirmed credential gets **Record as verified**, which sends `verify_credential`. Credential rows in the coordinator payload name their credential, so the page doesn't parse field names.
  - **Each screen reads its own audience.** One replay asks for all three payloads (`audiences: ["volunteer", "coordinator", "panel"]`), and there is a hook for each: `useVolunteerStep`, `useCoordinatorStep`, `useLatestStep`.
    - **Matches** is built from the `volunteer` payload. The volunteer payload gained what its cards show, in plain words: rank, fit, status, and the practical checks (Time, Mode, Distance, each pass, fail or unknown, with its sentence). It still holds no ids, scores, concept names or field names; NFR13's test still passes.
    - **For coordinators** is built from the `coordinator` payload. It gained `feasible_not_recommended` and `infeasible` (every ruled-out role), built by the same `story.not_recommended_rows` and `story.ruled_out_rows` the panel uses, so the two can't disagree. Each coordinator recommendation gained `fit` and `status`.
    - **The journey's reasoning pages** stay on the `panel` payload: what was heard with sources, the four checks for all seven roles, the flipped check after Case B, and the case-file comparison. That isn't mixing. The brief asks the demonstration to show the broker's reasoning (D-65), and these pages are where it does.
  - **Coordinator content leaves the volunteer pages.** The Change page now links to the coordinator page instead of listing next steps. Matches no longer lists the other roles; the coordinator page lists all of them with reasons.
  - **One heading per audience:** **Journey** (the volunteer's five steps), **For coordinators**, **About this prototype** (why it exists, limits) and **Behind the scenes**. The guide's journey sections are numbered 1–5, and the others carry a `heading`. Previous and Next follow one tour order (the idea, the journey, the coordinator, the limits, behind the scenes), kept separate from the menus.
- **Checked.** The browser check passed 18/18. New checks cover:
  - the volunteer's clearance control offers no "verified"
  - a coordinator can verify the clearance
  - the coordinator page's next steps are complete instructions (moved from the Change page)
  - the Change page sends coordinators to their page

  All Python tests pass, including NFR12, NFR13 and the API-documentation checks; `self_reported_credential_statuses` is in the spec.
- **Alternatives.**
  - *Move the journey's reasoning pages to the volunteer payload too.* That would drop sources, the four-check table and the flipped check, all of which the brief requires the demonstration to show.
  - *Keep one panel request and filter in the page.* The page would then decide what each audience may see, which is the server's job (D-38).
- **Consequences.**
  - The browser still receives all three payloads, because one browser plays every role. The separation is now in what each screen reads, which is what a real split needs: a volunteer app would request only `volunteer`, and a coordinator app only `coordinator`.
  - **Not enforced by the server.** The API doesn't know who is calling, so a request could still send `verify_credential`. Enforcing "only coordinators verify" needs sign-in, which is the coordinator-inbox open question.

### D-90 · The page refuses a server whose payload version differs
`Accepted` · commit: (to be added)

- **Context.** Twice a `python app.py` started before a change kept serving old code. Python doesn't reload, while the Next.js dev server does. The first time, `/api/docs` gave a 404. The second time, the page crashed with "Cannot read properties of undefined (reading 'map')", because the old volunteer payload had no `checks`. Neither message pointed at the cause.
- **Decision.** `/api/meta` reports `api_version`, from `API_VERSION` in `brokerage/service.py`, and `frontend/src/lib/api.ts` holds the version the page was built for. On load the page compares the two. If they differ, it shows "The broker server is running older (or newer) code than this page. Restart it…" instead of rendering screens that expect missing fields. `tests/test_api_docs.py` fails if the two numbers differ, and CLAUDE.md says to bump both when a field the page reads changes. It started at 3, the payload shape introduced by D-89.
- **Checked.** Against a real stale server, the page showed the restart message rather than the crash.
- **Alternatives.**
  - *Default every missing field in the page (`r.checks ?? []`).* That hides drift: the page would quietly show less, and nobody would know why.
  - *A fingerprint computed from the code.* It would remove the manual bump, but it needs a build step shared by Python and Next.js, which is more machinery than one number and a test.
- **Consequences.** A payload change without a version bump isn't caught automatically. It relies on the CLAUDE.md rule and review, and the contract tests in `tests/test_reliability.py` still catch missing fields on the server side.

### D-91 · Nothing runs until the volunteer sends a request; results pages wait
`Amended by D-92` · amends D-88 and D-65 · commit: (to be added)

- **Context.** The app ran Case A automatically on load, so "What we heard", "Role checks" and "Matches" showed results before anyone had asked for anything. The owner's point: the journey should be cause and effect. A request comes first, then its results. It also left two rules side by side: D-88 kept the coordinator page empty until a person acted, while the volunteer's own pages were filled from the start. From a data point of view, every output should trace back to an input event; outputs with no request behind them can't be explained or audited.
- **Decision.**
  - **No automatic run.** The journey starts empty. The request page stays pre-filled with Case A, so starting is still one click (**Find matches**).
  - **One gate, in `<Ready>`.** A page whose route has `needsRun` (in `lib/routes.ts`, now the only place that says it) shows "Nothing to show yet" with a link to the request until a request has been sent. That covers the journey's results pages, the coordinator page, and the inspection pages that show a run (trace, evidence sources, the keyword comparison, design rules). The About pages, the request page and the Tests page stay open. Pages no longer pass their own `run` flag, and D-88's `hasVolunteerInput` and its own empty state are gone, because the shared gate covers them.
  - **The menu shows what is waiting.** Waiting pages stay visible and clickable, marked "after the request". People see the whole journey ahead, and opening one shows the empty state, not an error.
  - **Start over really starts over.** It empties the journey, discards any run still in flight, and returns to the request page. "Go back to Case A" on the Change page sends Case A as a request.
- **Checked.** The browser check's flows now start by sending the request, as a person would, and move between pages through the app's links. A reload would start a new, empty journey. New checks (24/24):
  - results pages and the inspection pages that show a run wait before the request
  - the menu marks them, and stops marking them after the request
  - the Tests page needs no request
  - Start over returns to an empty journey on the request page
  - after a failed load, Try again recovers to the waiting state
- **Alternatives.**
  - *Hide or disable the waiting pages.* That hides the journey's shape, and a shared link would land on nothing.
  - *Keep the automatic run, but label it as an example.* The results would still precede the request, which is the problem.
  - *Keep the journey in session storage, so a reload doesn't empty it.* That stores the volunteer's statement in the browser, so it would need its own decision (NFR12).
- **Consequences.**
  - Reloading empties the journey. The runbook starts with **Find matches**.
  - Opening a results page directly (a bookmark, a shared link) shows the empty state until a request is sent in that browser.

### D-92 · The waiting page explains itself; the menu is not marked
`Accepted` · amends D-91 · commit: (to be added)

- **Context.** Before the first request, D-91 labelled nine menu entries "after the request". Clicking any of them already showed "Nothing to show yet", with a link back to the request, so the label repeated the page. It also crowded the first view, which is exactly when the app is being presented.
- **Decision.**
  - The menu labels are removed. Every entry looks the same before and after the request.
  - D-91's gate is unchanged: a results page still shows "Nothing to show yet" until a request is sent. That is a waiting state, not an error, and it carries the explanation for anyone who arrives on the live link without the runbook.
  - The request page gets one line, shown only before the first request: "Results appear on the next pages once you send this request." One cue in the place where the action is, instead of nine in the menu.
  - The README and the runbook say it in words. The runbook's first step can open **Matches** first, to show it waiting.
- **Alternatives.** *Keep the menu labels.* They show what is waiting before anyone clicks, but every click already says so, and the cost is clutter on the first screen.
- **Checked.** The browser check confirms that waiting pages still wait, that the menu carries no marks, that the request page shows the cue before the request, and that the cue is gone afterwards.

---

## Open questions and likely next decisions

- **Day and time pairs.** "Monday mornings and Friday evenings" is read as every combination of those days and times. The fix is to store availability as (day, time) slots. This would change the profile model, so it needs its own decision entry.
- **Where concept-map changes come from.** Today a developer edits `CONCEPTS`. With real data, should suggestions come from coordinator corrections, or from an embedding model whose suggestions a person approves? Either way the principle from D-1 stands: models suggest, rules decide.
- **Choosing the default policy.** `confirmed_first` is a safety-led default chosen without user research. Coordinators should choose it.
- **From designed behaviour to real-world evidence.** The evaluation panel (D-58) shows only that the prototype does what it was designed to do. The research questions it records (recall of the concept map, how real volunteers phrase constraints, how complete real records are, and whether coordinators trust the trace) need real TeamKinetic data and user research.
- **Removing `web/`.** Since D-72 the original page is only a fallback for when `frontend/` hasn't been built. Once the Next build is part of the setup, removing `web/` would leave one interface.
- **Schemas for the other data files.** D-80 covers the cases and the catalogue. `scenarios.json`, `evaluation_tests.json`, `concepts.json`, `ranking_policy.json` and `demo_guide.json` are still checked only by code (D-33, D-51). Moving those checks into schemas would let an editor check every data file.
- **Interface check in CI.** `npm run build` and `npm run check:browser` (D-79) should join the automated suite once the project has CI, with a pinned Chromium. `python evaluate.py` is already CI-ready (D-41).
- **A real coordinator inbox.** D-88 shows the coordinator's workflow in one browser. For volunteers and coordinators to be different people, the app needs:
  - stored requests, with a status (new, reviewed, referred) and the opportunities each matched
  - sign-in, with roles
  - the volunteer's consent, and a retention and deletion policy for their statements
  - a database: Vercel has no disk

  It reverses NFR12 (nothing is stored), so it needs its own decision.
- **Enforcing audiences.** Audiences are chosen by the viewer (D-38). Tying them to authenticated roles, and storing volunteer statements separately, is the first production change.
- **An embedding retriever.** The interface exists (D-34). The open question is how its proposals are explained to the panel, for example "proposed because it is semantically close to …", since a proposal is not evidence.
