# Volunteer Brokerage

A small web application that helps match volunteers with community opportunities. It considers what a volunteer wants to do, what they can realistically do, and what the opportunity listing actually tells us.

The app shows its reasoning. It keeps facts, assumptions and missing information separate, so a coordinator can see what still needs checking before making a referral.

This is a prototype for the TeamKinetic and NTU KTP exercise. It uses fictional listings and cases; it is not connected to TeamKinetic or intended for live referrals.

**Live demo:** [intelligent-volunteer-brokerage-fro.vercel.app](https://intelligent-volunteer-brokerage-fro.vercel.app/)

## For the panel: start here

The brief asked for a small build. The matching itself is about 400 lines of plain Python, in four files with no dependencies. Everything else is there to deliver and display it: a frontend, a deployment and documentation. You can skip all of that.

Read these, in this order (about 15 minutes):

1. [brokerage/pipeline.py](brokerage/pipeline.py): the whole matching flow on one screen. It shows each stage and what it hands to the next.
2. [brokerage/feasibility.py](brokerage/feasibility.py): the hard checks. Missing information is never a pass: every check is PASS, FAIL or UNKNOWN, and every UNKNOWN says who must confirm it.
3. [brokerage/relevance.py](brokerage/relevance.py) and [brokerage/ranking.py](brokerage/ranking.py), with [data/ranking_policy.json](data/ranking_policy.json): whether a role fits is assessed separately from whether it's possible. Ranking is a written policy, not a hidden score, and the other policy's order is shown too.
4. [docs/decisions/README.md](docs/decisions/README.md): the 12 decisions behind it, one short page each. Decisions 01–05 are the brokerage idea itself.

To see it working without installing anything, open the [live demo](https://intelligent-volunteer-brokerage-fro.vercel.app/), go to **Volunteer request** and choose **Find matches**. Then open step 5, **When circumstances change**, to see Case B.

**Safe to skip:** `frontend/`, `web/`, `api/`, `vercel.json`, `scripts/`, `.husky/` and `docs/api/`. None of them contain matching logic. The interface only displays what the engine returns.

## Limits

- It uses seven fictional opportunities and two supplied volunteer cases.
- Its phrase map is small and written by hand. Unrecognised wording may not be understood.
- Its ranking policies and weights are design choices, not learned from real outcomes.
- It does not connect to TeamKinetic, store user data, or authenticate volunteers and coordinators.
- It cannot make a referral decision. A coordinator must resolve unknown facts and decide what to do.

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

The top bar has one heading per audience. The engine shapes a separate payload for each, and each screen reads only its own (D-89).

**Journey**, the volunteer's request in five steps. Nothing runs until the request is sent. Until then the later pages show "Nothing to show yet" with a link back to the request, so every result follows from what the volunteer asked (D-91, D-92).

1. **What the volunteer wants to contribute:** the supplied Case A statement, which you can edit.
2. **What the broker understood:** hard requirements, preferences and uncertain information, with the source of each value and controls to correct it. The volunteer can say whether they hold safeguarding clearance; only a coordinator can verify it.
3. **How it found and checked opportunities:** roles found from what they involve, with availability, mode, distance and eligibility checked.
4. **Recommendations:** up to three matches, built from the volunteer's payload only (plain language, no scores or ids).
5. **When circumstances change:** Case B applied to the same journey, with the before-and-after results.

**For coordinators** is the coordinator's side of the same run. Like every results page, it waits until the volunteer sends a request. It then shows what the broker understood about the volunteer, and every opportunity to choose from: matched, possible but not in the top three, or ruled out. Choosing one shows what to do about it: the verdict, what to ask the organisation and the volunteer, why it ranks where it does, and the ranking rule. A clearance the volunteer couldn't confirm can be recorded as verified here, and only here. The page reads the coordinator's payload, which never contains the volunteer's own words. It reads the journey in this browser only; nothing is stored or shared between people (D-88).

**About this prototype**: why it exists, framed as a starting point rather than a claim about every volunteer, and its limits and what to research before a pilot.

The **Behind the scenes** menu contains the keyword-search comparison and inspection pages for the decision trace, evidence layers, design decisions and behaviour checks. **Models suggest, rules decide** compares the concept map with a language model (sentence embeddings, computed once offline) on fifteen held-out statements written without the map's wording. It shows what each finds, and what the rules did with every suggestion ([decision 01](docs/decisions/01-rules-not-ai.md)). [docs/DEMO.md](docs/DEMO.md) is the presenter's runbook.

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

## How the code is organised

| Path | Purpose |
|---|---|
| `brokerage/` | The matching engine, split into interpretation, retrieval, checks, fit, ranking and explanations. |
| `data/` | The volunteer cases, opportunity listings, concepts, policies and scenarios. |
| `tests/` | Automated checks for the engine, API and application rules. |
| `docs/` | Architecture, design decisions, demo notes, deployment and API documentation. |
| `app.py` | Local HTTP server for the interface and API. |
| `frontend/` | The Next.js pages and shared interface components. |

Read [ARCHITECTURE.md](ARCHITECTURE.md) for how the engine and interface fit together. [docs/decisions/](docs/decisions/README.md) explains the twelve core decisions, one file each. Presenters can use the [demo runbook](docs/DEMO.md).

## API

With the server running, open [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs) for interactive API documentation, or use the [deployed copy](https://intelligent-volunteer-brokerage-fro.vercel.app/api/docs). The OpenAPI file is at [docs/api/openapi.json](docs/api/openapi.json). The documentation is stored locally, so it works offline.

| Route | Purpose |
|---|---|
| `POST /api/run` | Replay a journey and return results for the requested audience. |
| `GET /api/meta` | Return the vocabulary, policies, cases, catalogue and demonstration content. |
| `GET /api/evaluation` | Run the designed-behaviour checks. |
| `GET /api/evaluate` | Check the outcomes stated in the demonstration scenarios. |

## Deployment and tooling

The app deploys as one Vercel project, configured in [vercel.json](vercel.json). [docs/DEPLOY.md](docs/DEPLOY.md) has the steps and what to check before sharing the link.

To install the repository's Git hooks, run `npm install` from the project root. The hooks run checks before commits and pushes.
