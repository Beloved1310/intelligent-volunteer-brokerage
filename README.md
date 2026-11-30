# Volunteer Brokerage

A web app that matches volunteers with community roles. It checks what they want to do, what they can do, and what each listing confirms.

The app explains each match and separates known facts from assumptions and missing details. Coordinators can see what to confirm before making a referral.

This prototype was built for the TeamKinetic and NTU KTP exercise. It uses fictional data and is not connected to TeamKinetic or for live referrals.

**Live demo:** [intelligent-volunteer-brokerage-fro.vercel.app](https://intelligent-volunteer-brokerage-fro.vercel.app/)

**Prototype note (PDF):** [ktp-note-adefisayo-adejumo.pdf](frontend/public/ktp-note-adefisayo-adejumo.pdf), also downloadable from the footer of the live demo.

## Start here

The brief asked for a small build. The part that answers it is the matching engine: about 400 lines of Python in four files, with no dependencies. Everything else (the web interface, deployment, API docs and tooling) exists so the demo runs from one link. It holds no matching rules and can be skipped.

Read these in order (about 20 minutes):

1. [brokerage/pipeline.py](brokerage/pipeline.py): the whole matching flow on one screen. It shows each stage and what it hands to the next.
2. [brokerage/feasibility.py](brokerage/feasibility.py): the hard checks. Missing information is never a pass: every check is PASS, FAIL or UNKNOWN, and every UNKNOWN says who must confirm it.
3. [brokerage/relevance.py](brokerage/relevance.py) and [brokerage/ranking.py](brokerage/ranking.py), with [data/ranking_policy.json](data/ranking_policy.json): whether a role fits is assessed separately from whether it's possible. Ranking is a written policy, not a hidden score, and the other policy's order is shown too.
4. [tests/test_product.py](tests/test_product.py), class `BriefSection8`: the brief's required behaviours, one short test each, run against the supplied cases. Different wording reaches the same concept; a missing distance is not confirmed; unknown clearance is "needs confirmation", not "not held"; one to one vs group is a conflict, not an exclusion; Case B excludes the online role; never more than three.

**Why it's built this way:** [docs/decisions/](docs/decisions/README.md) has 12 decisions, one short page each. Decisions 01–05 are the brokerage idea itself.

**The hard calls:** [ARCHITECTURE.md → The hard calls](ARCHITECTURE.md#the-hard-calls) lists each judgement call on one screen: what the system does, what it costs, and the decision behind it. Known failure modes follow.

**Where AI fits:** models suggest, rules decide. A language model is compared with the hand-written concept map on 15 held-out statements the map wasn't built from. I wrote the statements; the AI assistant drafted the answer key, and I reviewed it row by row. It finds roles the map misses, and the rules still decide every recommendation ([decision 01](docs/decisions/01-rules-not-ai.md); in the app, **Behind the scenes → AI comparison**).

To try it without installing anything, open the [live demo](https://intelligent-volunteer-brokerage-fro.vercel.app/), choose **Volunteer request**, then **Find matches**. Open step 5, **When circumstances change**, to see Case B.

**Safe to skip:** `frontend/`, `api/`, `vercel.json`, `scripts/`, `.husky/` and `docs/api/`. None of them contain matching logic. The interface only displays what the engine returns. `data/heldout/` is test data for the AI comparison; there's no need to read it.

## Limits

- It uses seven fictional opportunities and two supplied volunteer cases.
- **Different wording is the known weak spot.** The hand-written phrase map finds about half the relevant roles on new text (49%). "Cooking and chatting over a cuppa" does not find Community café host, and "benefits paperwork online" does not find Form-filling volunteer; the app says it recognised nothing, rather than guessing. The AI comparison shows a sentence model would find more (57%). The first release would add it as a suggester for coordinators only, with the rules still deciding ([decision 01](docs/decisions/01-rules-not-ai.md)).
- Its ranking policies and weights are design choices, not learned from real outcomes.
- It does not connect to TeamKinetic, store user data, or authenticate volunteers and coordinators.
- It has no knowledge graph or open-data feed. The data model could support both: the concept map could use SKOS, and roles could use the ODI's OpenActive format. OpenActive would need a volunteering extension. See [decision 12](docs/decisions/12-data-and-deployment.md).
- It cannot make a referral decision. A coordinator must resolve unknown facts and decide what to do.

[docs/NEXT-STEPS.md](docs/NEXT-STEPS.md) sets out what comes next: from prototype to a coordinator pilot, then from pilot to production.

## Start the app

You need Python 3.9 or later and Node.js 18.18 or later.

Build the interface, then start the server:

```sh
cd frontend
npm install
npm run build
cd ..
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Stop the server with **Ctrl+C**.

Without the build, the server still runs the API, and page requests show how to build the interface.

For interface development, run the Python server in one terminal and this in another:

```sh
cd frontend
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000). The development server forwards API requests to Python on port 8000.

## Explore the demonstration

The top bar groups pages by audience. The server creates a separate payload for each audience (decision 08).

The home page is the **dashboard**: why the prototype exists, then a link into each area.

**Journey** follows the volunteer's request in five steps on two pages. Results appear only after the volunteer submits it (decision 09). Before then, the results page links back to the request. After it, one page shows one step at a time, with Back and Next, and shows a short checklist of what the broker did, with this run's counts.

1. **What the volunteer wants to contribute:** the supplied Case A statement, which you can edit.
2. **What the broker understood:** hard requirements, preferences and uncertain information, with the source of each value and controls to correct it. The volunteer can say whether they hold safeguarding clearance; only a coordinator can verify it.
3. **How it found and checked opportunities:** roles found from what they involve, with availability, mode, distance and eligibility checked.
4. **Recommendations:** up to three matches, built from the volunteer's payload only (plain language, no scores or ids).
5. **When circumstances change:** Case B applied to the same journey, with the before-and-after results.

**For coordinators** shows the same run without the volunteer's original words. It lists matched, possible and ruled-out roles. Select a role to see the verdict, follow-up questions and ranking reason. Only this page can mark a clearance as verified. The journey stays in this browser and is not shared (decision 08).

The **Behind the scenes** menu links to the keyword comparison, evidence sources (where each fact came from), behaviour checks, the **AI comparison** and, last, **Limits**: what it cannot do and what to research before a pilot. **Models suggest, rules decide** compares the concept map with sentence embeddings on 15 held-out statements. It shows each method's suggestions and how the rules handle them ([decision 01](docs/decisions/01-rules-not-ai.md)). See [docs/DEMO.md](docs/DEMO.md) for the presentation guide.

## Run the checks

From the project root:

```sh
python -m unittest discover tests -v
python evaluate.py -v
```

The first command runs the Python tests. The second checks the behaviours and claims in the sample scenarios. Passing checks show the prototype follows its rules; they do not prove real-world accuracy.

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
| `docs/` | Architecture, design decisions, next steps, demo notes, deployment and API documentation. |
| `app.py` | Local HTTP server for the interface and API. |
| `frontend/` | The Next.js pages and shared interface components. |

Read [ARCHITECTURE.md](ARCHITECTURE.md) for how the engine and interface fit together. [docs/decisions/](docs/decisions/README.md) explains the 12 design decisions. Use the [demo runbook](docs/DEMO.md) to present the app.

## API

With the server running, open [API docs](http://127.0.0.1:8000/api/docs), or use the [deployed docs](https://intelligent-volunteer-brokerage-fro.vercel.app/api/docs). The OpenAPI file is [docs/api/openapi.json](docs/api/openapi.json). The docs are stored locally and work offline.

| Route | Purpose |
|---|---|
| `POST /api/run` | Replay a journey and return results for the requested audience. |
| `GET /api/meta` | Return the vocabulary, policies, cases, catalogue and demonstration content. |
| `GET /api/evaluation` | Run the designed-behaviour checks. |
| `GET /api/evaluate` | Check the outcomes stated in the demonstration scenarios. |

## Deployment and tooling

The app deploys as one Vercel project, configured in [vercel.json](vercel.json). [docs/DEPLOY.md](docs/DEPLOY.md) has the steps and what to check before sharing the link.

To install the repository's Git hooks, run `npm install` from the project root. The hooks run checks before commits and pushes.
