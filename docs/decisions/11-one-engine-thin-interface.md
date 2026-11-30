# 11 · One Python engine, and no matching logic in the interface

## Context

Rules duplicated across the engine and interface can drift. An earlier audit found the page deciding when to offer “verify clearance” by matching text.

## Decision

- **One engine:** Matching, checks, ranking and explanations live in `brokerage/`.
- **One entry point:** The interface uses `BrokerageService` and four HTTP routes. The server supplies page data and control options using stable IDs.
- **One source of words:** The server also supplies the labels the page shows beside its data: check names, credential wording, method names and each badge label's tone (`/api/meta` → `labels`). The page decides from codes and flags, never by matching a label's wording.
- **One interface:** Next.js renders a route for each journey step. The Python server serves its static export.
- **Validate input:** The API rejects invalid input with a clear error. When the API can't answer, the page names the HTTP status.
- **Clean free text in one place:** Every statement, the first request or a change, passes through `brokerage/validation.py`. It is trimmed, invisible characters are removed and spaces collapsed. Empty text, text with no letters, or more than 1,000 characters is refused with a sentence a person can act on. Unfamiliar wording is never refused: it is listed as not understood, and if nothing at all is recognised the page says so and what the broker can read.
- **Organise by task:** Each engine module handles one pipeline stage.
- **Check the boundaries:** Tests verify allowed imports, keep matching logic and copies of server labels out of the frontend, and ensure network calls come from one file.

## Alternatives

- **Move the engine to TypeScript, or add a Next.js server in front of Python.** Either would duplicate the rules or add a second place for logic to leak.

## Consequences

- Build the interface with Node. Run the engine and its tests with Python.

## In the code

`brokerage/service.py`, `brokerage/validation.py`, `brokerage/views.py` (`display_labels`), `app.py`, `frontend/src/lib/api.ts`, `tests/test_nfr.py` (`NFR5_SeparationOfConcerns`).
