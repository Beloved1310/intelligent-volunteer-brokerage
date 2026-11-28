# 07 · Explanations come only from evidence, and people decide

**Status:** Accepted · **Brings together:** D-6, D-15, D-47, D-55, D-57, D-65, D-87

## Context

A volunteer needs to know why a role suits them. A coordinator needs to know what to check before acting. Neither should be told anything the system cannot back up.

## Decision

- Every sentence is assembled from check results, concept matches (quoting both sides' actual words) and attributes the record states. Nothing is free-written.
- Uncertainty assessment and coordinator decision support are stages of their own. The coordinator's brief lists what is confirmed, what still needs confirming and who to ask, any preference conflict, and why each role ranks where it does.
- **The system suggests; the coordinator decides.** Verdicts leave the referral to a person, and only a coordinator can record a credential as verified.
- The comparison with keyword search argues its two lessons (relevance is not feasibility; keyword matching is not brokerage) from the run's own results, never from hand-written text.
- The honest framing on the home page (one person's experience; the cases come from an exercise) is required wording, protected by a test.

## Consequences

- Explanations are longer than a one-line summary, because each claim names its evidence.

## In the code

`brokerage/explanation.py`, `brokerage/uncertainty.py`, `brokerage/decision_support.py`, `brokerage/baseline.py`, `data/required_framing.json`.
