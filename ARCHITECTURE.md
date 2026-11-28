# How the application works

This project matches volunteers with community opportunities. Its main rule is that a recommendation must be relevant, feasible and supported by enough evidence to discuss.

The Python package in [`brokerage/`](brokerage/) makes the matching decisions. The web pages display the results returned by that package. They do not make their own matches.

For the reasons behind the design, see the [engineering decision log](docs/DECISIONS.md). For setup and commands, see the [README](README.md).

## A journey through the system

The interface sends a list of actions to the server. An action might contain a volunteer's statement, a correction, a verified credential or a ranking policy choice. The server replays the actions and returns the current result.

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

[`pipeline.py`](brokerage/pipeline.py) composes the matching stages. [`simulation.py`](brokerage/simulation.py) replays actions and records what changed. [`service.py`](brokerage/service.py) is the interface's entry point to the engine.

## How a match is decided

The app keeps **relevance**, **feasibility** and **ranking** separate:

- **Relevance** asks whether an opportunity offers activities the volunteer wants.
- **Feasibility** checks hard requirements. Each check is `PASS`, `FAIL` or `UNKNOWN`.
- **Ranking** orders opportunities that have evidence of fit and are not excluded. It cannot turn a failed check into a pass.

A missing fact stays `UNKNOWN`; it is never treated as a pass. The app can keep an uncertain opportunity visible, but it tells the coordinator what to confirm. Only a coordinator can verify eligibility or make a referral decision.

The ranking policy is stored in [`data/ranking_policy.json`](data/ranking_policy.json). It makes the trade-off between confirmed feasibility and stronger preference fit visible. The concept vocabulary is in [`data/concepts.json`](data/concepts.json), and the opportunity records are in [`data/opportunities.json`](data/opportunities.json).

## Keep evidence separate

The system tracks four kinds of information:

| Information | Example | Where it appears |
|---|---|---|
| What the volunteer said | “I can't travel more than three miles.” | The original statement and its evidence. |
| What the system understood | Travel limit: three miles. | A requirement or preference linked to its source. |
| What the listing says | “Tuesday evening, one mile away.” | The provider's original record and structured attributes. |
| What the system derived | An activity concept inferred from listing wording. | A derived attribute, labelled as derived. |

Explanations do not present inferred volunteer details or derived listing details as direct quotes or provider facts. Values set through a control are marked as control input and are not given invented quotes.

The shared data types live in [`domain.py`](brokerage/domain.py). [`catalogue.py`](brokerage/catalogue.py) reads opportunity records and tracks where each attribute came from. [`schema.py`](brokerage/schema.py) checks the supplied cases and catalogue against the JSON schemas in `data/schemas/`.

## The interface and API

The interface is a Next.js app in [`frontend/`](frontend/). Its route pages assemble shared components and display server results. [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts) is the only frontend module that sends network requests. Journey state lives in `BrokerProvider` and is replayed by the server after each change.

[`app.py`](app.py) serves the built interface and the Python API. If the Next.js app has not been built, it serves the older page in `web/`. The API is described by [`docs/api/openapi.json`](docs/api/openapi.json), with a local Swagger UI at `/api/docs`.

The main API routes are:

| Route | Purpose |
|---|---|
| `POST /api/run` | Replay actions and return a result for one or more audiences. |
| `GET /api/meta` | Return the interface vocabulary, policies, cases, catalogue and guide. |
| `GET /api/evaluation` | Run the designed-behaviour checks. |
| `GET /api/evaluate` | Check the claims made by the demonstration scenarios. |

The same code also deploys to Vercel as one project (D-86), live at [https://intelligent-volunteer-brokerage-fro.vercel.app/](https://intelligent-volunteer-brokerage-fro.vercel.app/). The static pages are the same `frontend/out` export. Each API route is a Python function in [`api/`](api/) whose handler is `app.py`'s `Handler`, so there is still one request handler and one engine.

## Tests and known limits

The tests cover matching rules, evidence handling, API responses and separation between the engine and interface. Scenario expectations live in `data/scenarios.json`; the evaluation panel's expectations live in `data/evaluation_tests.json`.

Run the checks from the project root:

```sh
python -m unittest discover tests -v
python evaluate.py -v
```

Passing checks show that the prototype follows its designed rules. They do not demonstrate accuracy or effectiveness with real volunteers.

The prototype has a small, hand-written phrase map and fictional opportunity records. It may not understand wording outside that map. Days and times are interpreted separately, and the ranking policy is a design choice. There is no authentication, data storage or TeamKinetic integration.
