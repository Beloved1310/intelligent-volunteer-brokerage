# 11 · One Python engine; the interface holds no matching logic

**Status:** Accepted · **Brings together:** D-9, D-42, D-72, D-77, D-78, D-79, D-82, D-84, D-90

## Context

If the rules exist in two places, they drift. An audit once found the page deciding when to offer "verify clearance" by matching text, which is a rule hiding in the interface.

## Decision

- **One engine.** All matching, checking, ranking and explaining lives in `brokerage/`. The command line and the original prototype were removed, so the rules exist in exactly one place.
- **One door.** The interface reaches the engine only through `BrokerageService` and four HTTP routes. Everything the page needs, including the vocabulary its controls offer, comes from the server, keyed by stable ids rather than display text.
- **A Next.js interface** with one route per step of the journey. It renders; it never decides. Its static export is served by the same Python server.
- **Bad input is refused at the boundary** with a message that names the problem, never dropped or coerced. The page refuses a server running a different payload version.
- **Modules are split by job**, one per pipeline stage, not by length.
- **Layering is tested.** A test parses every module's imports against an allowed-dependency table, and checks the frontend contains no matching logic and calls the network from one file only.

## Alternatives

- **Move the engine to TypeScript, or add a Next.js server in front of Python.** Either would duplicate the rules or add a second place for logic to leak.

## Consequences

- Building the interface needs Node; running the engine and its tests needs only Python.

## In the code

`brokerage/service.py`, `app.py`, `frontend/src/lib/api.ts`, `tests/test_nfr.py` (`NFR5_SeparationOfConcerns`).
