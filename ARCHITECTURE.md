# How the application works

This app matches volunteers with community roles. A recommendation must fit their interests, meet their requirements, and have enough evidence to review.

The Python package in [`brokerage/`](brokerage/) makes every matching decision. The web pages display its results and do not match roles themselves.

For the reasons behind the design, see the [core decisions](docs/decisions/README.md). For setup and commands, see the [README](README.md).

## A journey through the system

The interface sends the server a list of actions, such as a volunteer statement, a correction, a verified credential or a ranking choice. The server replays them and returns the current result.

The engine processes each volunteer and opportunity through these stages:

| Stage | What it does | Main module |
|---|---|---|
| Interpret | Turn the volunteer's words into requirements and preferences. | [`interpret.py`](brokerage/interpret.py) |
| Retrieve | Find opportunities that share an activity concept. | [`retrieval.py`](brokerage/retrieval.py) |
| Check feasibility | Check availability, delivery mode, distance, eligibility and excluded activities. | [`feasibility.py`](brokerage/feasibility.py) |
| Measure fit | Compare the volunteer's preferences with each opportunity. | [`relevance.py`](brokerage/relevance.py) |
| Assess uncertainty | Collect facts that are missing and assumptions that need review. | [`uncertainty.py`](brokerage/uncertainty.py) |
| Rank | Order viable opportunities under the selected policy. | [`ranking.py`](brokerage/ranking.py) |
| Explain | Build evidence-based explanations for the volunteer and coordinator. | [`explanation.py`](brokerage/explanation.py), [`decision_support.py`](brokerage/decision_support.py) |

[`pipeline.py`](brokerage/pipeline.py) connects the matching stages. [`simulation.py`](brokerage/simulation.py) replays actions and records changes. [`service.py`](brokerage/service.py) connects the interface to the engine.

The result is turned into words by one module per concern: [`heard.py`](brokerage/heard.py) (what the broker heard and understood), [`story.py`](brokerage/story.py) (how roles were found, checked and recommended), [`changes.py`](brokerage/changes.py) (what changed between steps), [`rephrasing.py`](brokerage/rephrasing.py) (one case in other words) and [`inspection.py`](brokerage/inspection.py) (the panel's behind-the-scenes views). [`views.py`](brokerage/views.py) only assembles them into one payload per audience. Shared labels and text helpers live in [`wording.py`](brokerage/wording.py).

## How a match is decided

The app keeps **relevance**, **feasibility** and **ranking** separate:

- **Relevance** asks whether an opportunity offers activities the volunteer wants.
- **Feasibility** checks hard requirements. Each check is `PASS`, `FAIL` or `UNKNOWN`.
- **Ranking** orders opportunities that have evidence of fit and are not excluded. It cannot turn a failed check into a pass.

A missing fact stays `UNKNOWN`. It is never treated as a pass. The app can keep an uncertain opportunity visible, but it tells the coordinator what to confirm. Only a coordinator can verify eligibility or make a referral decision.

The ranking policy in [`data/ranking_policy.json`](data/ranking_policy.json) shows the trade-off between confirmed requirements and preference fit. Concepts are in [`data/concepts.json`](data/concepts.json), and role listings are in [`data/opportunities.json`](data/opportunities.json).

## Keep evidence separate

The system tracks four kinds of information:

| Information | Example | Where it appears |
|---|---|---|
| What the volunteer said | “I can't travel more than three miles.” | The original statement and its evidence. |
| What the system understood | Travel limit: three miles. | A requirement or preference linked to its source. |
| What the listing says | “Tuesday evening, one mile away.” | The provider's original record and structured attributes. |
| What the system derived | An activity concept inferred from listing wording. | A derived attribute, labelled as derived. |

Explanations never present an inference as a quote or provider fact. Values entered through controls are labelled as such and are not given invented quotes.

Shared data types are in [`domain.py`](brokerage/domain.py), and the codes they carry (statuses, match levels, evidence sources, days) in [`vocabulary.py`](brokerage/vocabulary.py). [`catalogue.py`](brokerage/catalogue.py) reads role listings and tracks each attribute's source. [`schema.py`](brokerage/schema.py) validates cases and listings against `data/schemas/`.

## The hard calls

These are the judgement calls the design makes. Each one could reasonably go the other way, so each says what it costs.

| Call | What the system does | What it costs | Decision |
|---|---|---|---|
| A confirmed role or a closer fit? (Case B) | *Confirmed first*: the facilitator, confirmed but a group session, ranks above form-filling, a strong fit with no recorded distance. | A closer fit ranks lower. *Fit first*, one line in `data/ranking_policy.json`, reverses it, and the app shows both orders. | [06](docs/decisions/06-explicit-ranking-policy.md) |
| How much does "ideally" count? | A hedged wish counts for half (`HEDGED_WEIGHT = 0.5`). | The weight is a design choice, not learned from outcomes. | [02](docs/decisions/02-requirements-vs-preferences.md) |
| Is a match on format enough? | No. A role must offer the *work* asked for. One to one or "young people" alone is not a match. | A role that fits only on format or audience is not recommended. | [04](docs/decisions/04-relevance-and-feasibility.md) |
| What can be inferred? | One thing: a travel limit means the volunteer can attend in person. "Can't travel" does not mean online is fine. | The inference is shown as an assumption for the volunteer to confirm. | [05](docs/decisions/05-evidence-layers.md) |
| "Not sure" about clearance | Unknown, not "not held". Only a coordinator can mark it verified. | More checks for the coordinator, but no one is excluded for being unsure. | [03](docs/decisions/03-missing-is-never-a-pass.md) |
| A fact is missing | UNKNOWN: the role stays visible as *needs confirmation* and the check names who must answer. | Shortlists hold roles that need a call before referral. | [03](docs/decisions/03-missing-is-never-a-pass.md) |
| "A 10 minute drive" | Heard as a travel limit, but not converted to miles. | Every in-person role needs its distance confirmed. | [03](docs/decisions/03-missing-is-never-a-pass.md) |
| The volunteer says both | "Online is fine. I can't volunteer online." Neither wins: the fact is unknown and the volunteer is asked which is right. A change word ("no longer", "now") makes it an update instead. | One extra question. A change said without a change word is still flagged as a conflict. | [03](docs/decisions/03-missing-is-never-a-pass.md) |
| "None listed" requirements | Recorded as what the listing says, not proof of no checks. | The organisation may still have checks it didn't list. | [03](docs/decisions/03-missing-is-never-a-pass.md) |
| Fewer than three | No weak role is added to fill the list (Case B returns two). Nothing viable gives "none", with the reason for each role. | A short or empty list, explained. | [07](docs/decisions/07-explanations-and-human-decision.md) |
| A model suggests a role the rules can't support | Shown as a suggestion for a coordinator, never a recommendation. | The shortlist finds no more than the concept map does: 49% of relevant roles on held-out text. | [01](docs/decisions/01-rules-not-ai.md) |

### Known failure modes

- **Unfamiliar wording is missed.** The concept map knows listed phrases only. On held-out text it finds about half the relevant roles. Missed words are listed as not understood, never guessed.
- **Wording known only in part can be misread**, with nothing to flag it. A person still reads what was heard.
- **Negation is matched by listed phrasings.** An unusual way of saying "no" can be read as a wish.
- **Only the first travel limit is used** if a statement gives two ("3 miles, or 5 miles at a push" is read as 3 miles).
- **The tests check the design, not the world.** The rules, concept map and expected outcomes were written from the same seven records, and the held-out answer key was reviewed by the person who wrote the statements.

Each behaviour check in [`data/evaluation_tests.json`](data/evaluation_tests.json) also names its known limitation, how it could include a wrong role, and how it could miss a right one.

## The interface and API

The Next.js interface is in [`frontend/`](frontend/). Its pages display server results using shared components. Only [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts) sends network requests. `BrokerProvider` holds the journey, which the server replays after each change.

[`app.py`](app.py) serves the built interface and Python API. If the Next.js app is not built, page requests show how to build it, and the API still runs. API details are in [`docs/api/openapi.json`](docs/api/openapi.json) and the local Swagger UI at `/api/docs`.

The main API routes are:

| Route | Purpose |
|---|---|
| `POST /api/run` | Replay actions and return a result for one or more audiences. |
| `GET /api/meta` | Return the interface vocabulary, policies, cases, catalogue and guide. |
| `GET /api/evaluation` | Run the designed-behaviour checks. |
| `GET /api/evaluate` | Check the claims made by the demonstration scenarios. |

The app also deploys as one Vercel project (decision 12). Its static pages come from `frontend/out`, and each Python route in [`api/`](api/) uses the same `Handler` and matching engine as `app.py`.

## Tests and known limits

The tests cover matching rules, evidence handling, API responses and separation between the engine and interface. Scenario expectations live in `data/scenarios.json`, and the evaluation panel's expectations live in `data/evaluation_tests.json`.

Run the checks from the project root:

```sh
python -m unittest discover tests -v
python evaluate.py -v
```

Passing checks show that the prototype follows its rules. They do not show how well it works with real volunteers.

The prototype uses a small phrase map and fictional role listings. It may miss unfamiliar wording. Days and times are checked separately, and the ranking policy is a design choice. There is no sign-in, data storage or TeamKinetic integration.
