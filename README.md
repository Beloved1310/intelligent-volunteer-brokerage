# Volunteer Brokerage

A small web application that helps match volunteers with community opportunities. It considers what a volunteer wants to do, what they can realistically do, and what the opportunity listing actually tells us.

The app shows its reasoning. It keeps facts, assumptions and missing information separate, so a coordinator can see what still needs checking before making a referral.

This is a local prototype for the TeamKinetic and NTU KTP exercise. It uses fictional listings and cases; it is not connected to TeamKinetic or intended for live referrals.

## Start the app

You need Python 3.9 or later and Node.js 18.18 or later.

Build the interface once, then start the application:

```sh
cd frontend
npm install
npm run build
cd ..
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Stop the server with **Ctrl+C**.

The build serves the Next.js interface. If you skip the build, the server serves the older page in `web/` instead.

For interface development, run the Python server in one terminal and this in another:

```sh
cd frontend
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000). The development server forwards API requests to Python on port 8000.

## Explore the demonstration

The main pages follow a volunteer's journey:

1. **The idea** explains the motivation behind the project.
2. **Tell us** starts with the supplied Case A statement. You can edit it.
3. **Heard** shows the requirements and preferences the app understood, where each came from, and what is uncertain. You can correct the values.
4. **Checked** shows how the app found and checked opportunities.
5. **Matches** explains recommendations from the volunteer's or coordinator's point of view.
6. **Next steps** shows what needs confirming before referral.
7. **Life changes** applies Case B as a change to the same volunteer's circumstances.
8. **Limits** explains what the prototype cannot establish and what needs research.

The **Behind the scenes** menu contains the keyword-search comparison and inspection pages for the decision trace, evidence layers, design decisions and behaviour checks.

## API

With the server running, open [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs) for interactive API documentation. The OpenAPI file is at [docs/api/openapi.json](docs/api/openapi.json).

| Route | Purpose |
|---|---|
| `POST /api/run` | Replay a journey and return results for the requested audience. |
| `GET /api/meta` | Return the vocabulary, policies, cases, catalogue and demonstration content. |
| `GET /api/evaluation` | Run the designed-behaviour checks. |
| `GET /api/evaluate` | Check the outcomes stated in the demonstration scenarios. |

The API documentation and Swagger UI are stored locally, so they work without a connection to an external service.

## Run the checks

From the project root:

```sh
python -m unittest discover tests -v
python evaluate.py -v
```

The first command runs the Python test suite. The second checks the designed behaviours and the claims in the sample scenarios. These checks show that the prototype follows its rules; they do not prove real-world accuracy.

For frontend checks:

```sh
cd frontend
npm run typecheck
npm run build
```

To check key browser flows, keep `python app.py` running and run `npm run check:browser` from `frontend/`.

To install the repository's Git hooks, run `npm install` from the project root. The hooks run checks before commits and pushes.

## How the code is organised

| Path | Purpose |
|---|---|
| `brokerage/` | The matching engine, split into interpretation, retrieval, checks, fit, ranking and explanations. |
| `frontend/` | The Next.js pages and shared interface components. |
| `data/` | The volunteer cases, opportunity listings, concepts, policies and scenarios. |
| `tests/` | Automated checks for the engine, API and application rules. |
| `docs/` | Architecture, design decisions, demo notes and API documentation. |
| `app.py` | Local HTTP server for the interface and API. |

Read [ARCHITECTURE.md](ARCHITECTURE.md) for how the engine and interface fit together. [docs/DECISIONS.md](docs/DECISIONS.md) records why the design evolved. Presenters can use the [demo runbook](docs/DEMO.md).

## What the prototype cannot do

- It uses seven fictional opportunities and two supplied volunteer cases.
- Its phrase map is small and written by hand. Unrecognised wording may not be understood.
- Its ranking policies and weights are design choices, not learned from real outcomes.
- It does not connect to TeamKinetic, store user data, or authenticate volunteers and coordinators.
- It cannot make a referral decision. A coordinator must resolve unknown facts and decide what to do.
