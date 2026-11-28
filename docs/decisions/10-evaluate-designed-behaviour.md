# 10 · Evaluate designed behaviour, and say it isn't real-world accuracy

**Status:** Accepted · **Brings together:** D-7, D-20, D-30, D-41, D-43, D-51, D-58, D-59, D-60, D-61

## Context

"Why not just search?" is the first question a reviewer will ask. The second is "how do you know it works?" With seven fictional roles and no outcome data, the honest answer is that the prototype can show it behaves *as designed*, not that it matches people well.

## Decision

- **Scenarios are data with stated outcomes.** Each step in `data/scenarios.json` can say what must happen (the top role, a check's status, what entered the top three and why). One evaluator checks those claims in the tests, in `python evaluate.py` and in the app.
- **The evaluator fails loudly.** It refuses any expectation it doesn't know, after one was found being skipped silently.
- **Eight designed-behaviour tests** (`data/evaluation_tests.json`): a person writes the input and the expected behaviour; the system writes the actual behaviour from its own output. Tests prove they can fail, and claims can catch an invented fact.
- **Invariants run over every step of every scenario**, for example: no PASS rests on missing evidence, and shuffling the catalogue doesn't change the ranking.
- **A naive keyword search ships inside the product**, compared live with the broker.
- Every result carries the disclaimer: these tests show designed behaviour, not real-world effectiveness.

## Consequences

- Writing the tests found three gaps in the product, and they were fixed in the product, not in the tests.
- Real-world evidence (recall of the concept map, how complete real records are, whether coordinators trust the trace) needs real TeamKinetic data and user research.

## In the code

`brokerage/claims.py`, `brokerage/evaluation.py`, `brokerage/baseline.py`, `evaluate.py`, `tests/`.
