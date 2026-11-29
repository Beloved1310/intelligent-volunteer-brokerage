# 10 · Evaluate designed behaviour, and say it isn't real-world accuracy

## Context

Reviewers may ask why this is more than search and how it was evaluated. With seven fictional roles and no outcome data, the prototype can show that it follows its rules, not that it matches people accurately.

## Decision

- **Scenarios define expected outcomes.** `data/scenarios.json` can specify the top role, a check status or why a role entered the top three. One evaluator checks them in tests, `python evaluate.py` and the app.
- **Unknown expectations fail the evaluation.** This prevents a misspelled or unsupported claim from being ignored.
- **Eight behaviour tests** (`data/evaluation_tests.json`) compare human-written inputs and expected outcomes with actual results. Tests confirm failures are detected and unsupported claims are caught.
- **Rules are checked at every scenario step.** For example, missing evidence cannot pass, and catalogue order cannot change ranking.
- **A naive keyword search ships inside the product**, compared live with the broker.
- Every result says these tests do not measure real-world effectiveness.

## Consequences

- Writing the tests found three gaps in the product, and they were fixed in the product, not in the tests.
- Testing with real volunteers requires TeamKinetic data and user research. It should measure concept-map coverage, listing completeness and coordinator trust.

## In the code

`brokerage/claims.py`, `brokerage/evaluation.py`, `brokerage/baseline.py`, `evaluate.py`, `tests/`.
