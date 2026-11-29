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

## How a match is decided

The app keeps **relevance**, **feasibility** and **ranking** separate:

- **Relevance** asks whether an opportunity offers activities the volunteer wants.
- **Feasibility** checks hard requirements. Each check is `PASS`, `FAIL` or `UNKNOWN`.
- **Ranking** orders opportunities that have evidence of fit and are not excluded. It cannot turn a failed check into a pass.

A missing fact stays `UNKNOWN`; it is never treated as a pass. The app can keep an uncertain opportunity visible, but it tells the coordinator what to confirm. Only a coordinator can verify eligibility or make a referral decision.

The ranking policy in [`data/ranking_policy.json`](data/ranking_policy.json) shows the trade-off between confirmed requirements and preference fit. Concepts are in [`data/concepts.json`](data/concepts.json); role listings are in [`data/opportunities.json`](data/opportunities.json).

## Keep evidence separate

The system tracks four kinds of information:

| Information | Example | Where it appears |
|---|---|---|
| What the volunteer said | “I can't travel more than three miles.” | The original statement and its evidence. |
| What the system understood | Travel limit: three miles. | A requirement or preference linked to its source. |
| What the listing says | “Tuesday evening, one mile away.” | The provider's original record and structured attributes. |
| What the system derived | An activity concept inferred from listing wording. | A derived attribute, labelled as derived. |

Explanations never present an inference as a quote or provider fact. Values entered through controls are labelled as such and are not given invented quotes.

Shared data types are in [`domain.py`](brokerage/domain.py). [`catalogue.py`](brokerage/catalogue.py) reads role listings and tracks each attribute's source. [`schema.py`](brokerage/schema.py) validates cases and listings against `data/schemas/`.

## The interface and API

The Next.js interface is in [`frontend/`](frontend/). Its pages display server results using shared components. Only [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts) sends network requests. `BrokerProvider` holds the journey, which the server replays after each change.

[`app.py`](app.py) serves the built interface and Python API. If the Next.js app is not built, page requests show how to build it; the API still runs. API details are in [`docs/api/openapi.json`](docs/api/openapi.json) and the local Swagger UI at `/api/docs`.

The main API routes are:

| Route | Purpose |
|---|---|
| `POST /api/run` | Replay actions and return a result for one or more audiences. |
| `GET /api/meta` | Return the interface vocabulary, policies, cases, catalogue and guide. |
| `GET /api/evaluation` | Run the designed-behaviour checks. |
| `GET /api/evaluate` | Check the claims made by the demonstration scenarios. |

The app also deploys as one Vercel project (decision 12). Its static pages come from `frontend/out`; each Python route in [`api/`](api/) uses the same `Handler` and matching engine as `app.py`.

## Tests and known limits

The tests cover matching rules, evidence handling, API responses and separation between the engine and interface. Scenario expectations live in `data/scenarios.json`; the evaluation panel's expectations live in `data/evaluation_tests.json`.

Run the checks from the project root:

```sh
python -m unittest discover tests -v
python evaluate.py -v
```

Passing checks show that the prototype follows its rules. They do not show how well it works with real volunteers.

The prototype uses a small phrase map and fictional role listings. It may miss unfamiliar wording. Days and times are checked separately, and the ranking policy is a design choice. There is no sign-in, data storage or TeamKinetic integration.
