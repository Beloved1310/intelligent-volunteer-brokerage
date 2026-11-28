# 12 · Validated JSON data, and one deployment

**Status:** Accepted · **Brings together:** D-33, D-35, D-44, D-80, D-85, D-86

## Context

A reviewer will ask why the data is plain JSON rather than a database, and how the app reaches them. Separately, a misspelt field used to read as "not stated", so a typo looked like honest uncertainty.

## Decision

- **Data stays in JSON files**, separate from the rules: the catalogue, cases, concepts, ranking policy, scenarios and tests. Changing a phrase or a policy needs no code change.
- **Cases and the catalogue are checked against JSON Schemas** by a small standard-library validator. A misspelt or out-of-range field fails at load time and names the field.
- **The catalogue comes from a swappable `CatalogueSource`**, which is where real TeamKinetic data would plug in.
- **No database, cache or queue.** Performance has budgets instead, and a run takes about a millisecond.
- **The API is documented** with OpenAPI and a local Swagger UI at `/api/docs`, tested against the real server so it cannot drift.
- **One Vercel project** serves the pages, the API and its docs, live at [intelligent-volunteer-brokerage-fro.vercel.app](https://intelligent-volunteer-brokerage-fro.vercel.app/). Each API route is a Python function that reuses the same request handler.

## Alternatives

- **YAML, CSV or SQLite.** YAML needs a third-party parser and can turn `no` into `false`; CSV can't hold the nested records; a database isn't needed for seven records.

## Consequences

- The deployment is public with no sign-in, which is acceptable only because the data is fictional.

## In the code

`brokerage/schema.py`, `brokerage/catalogue.py`, `data/schemas/`, `docs/api/`, `vercel.json`, `api/`.
