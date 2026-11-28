# Intelligent brokering prototype (TeamKinetic × NTU KTP exercise)

A small, inspectable matching service. It takes a volunteer input file and returns up to three recommended opportunities, in order, each with a reason for the volunteer and a note for the coordinator. It also lists what it excluded and why.

Python 3.9 or later, standard library only. No account, API key, internet connection or install step.

## The simulation application (new)

An interactive brokerage simulation, built in `brokerage/`, with a local web interface:

```
python app.py        # then open http://127.0.0.1:8000
python evaluate.py   # replay every demonstration scenario and check its stated outcomes
```

Describe a volunteer in ordinary words, change their circumstances (for example, Case A → Case B), correct the interpretation, and inspect every stage: interpreted needs → candidates → hard checks → preference fit → uncertainty → ranking → recommendation → explanation. It includes a coordinator view and a side-by-side comparison with naive keyword search. See [ARCHITECTURE.md](ARCHITECTURE.md) for how each requirement maps onto the code, and [docs/DECISIONS.md](docs/DECISIONS.md) for the engineering decisions behind it and the alternatives that were rejected.

The command-line prototype below is the earlier version. It is kept for comparison.

## Run the two cases

```
python run.py data/case_a.json
python run.py data/case_b.json
python run.py --both --compare --trace
```

- `--compare` shows the same case through a keyword search and a filter-only search, next to this prototype.
- `--trace` prints every check (pass, fail or unknown) and every derived concept for every role.
- `--json` prints machine-readable output.

## Change an input

Either edit the JSON file, or override a field from the command line:

```
python run.py data/case_a.json --set credentials.safeguarding_clearance=verified
python run.py data/case_a.json --set requirements.max_distance_miles=5
python run.py data/case_a.json --set 'requirements.modes=["in_person"]'      # this is Case B
python run.py data/case_a.json --set 'requirements.days=["Mon","Tue"]'
python run.py data/case_a.json --set preferences.digital_support=0
python run.py data/case_b.json --policy fit_first                           # the main trade-off
```

To test new wording, add a phrase to `CONCEPTS` in `broker/concepts.py`, or add an opportunity to `data/opportunities.json`.

## Run the tests

```
python -m unittest discover tests -v
```

## How the logic works

| Step | File | What it does |
|---|---|---|
| Represent | `data/*.json` | Each record keeps the pack's wording verbatim (`record`) and a direct transcription into checkable fields (`structured`). The volunteer input separates `requirements` (hard), `preferences` (soft) and `credentials` (verified, not_held or unknown). |
| Interpret | `broker/concepts.py` | A readable concept map links different wordings to one concept, for example "individually" and "one to one" to `one_to_one`. Tags are derived at runtime and keep the phrase they came from. Only the activity text and title are scanned, so the delivery mode "online" is never read as the activity "digital support". |
| Check | `broker/filters.py` | Availability, mode, distance and eligibility. Each returns pass, fail or unknown. A missing fact is never treated as a pass. |
| Rank | `broker/rank.py` | Any fail excludes the role. Remaining roles are tiered: strong and confirmed, partial and confirmed, strong but needs a check, partial but needs a check. A role that meets no stated preference is listed but not recommended. Within a tier, roles are ordered by a weighted fit score. |
| Explain | `broker/explain.py` | Builds both reasons only from the checks and the matched phrases. |
| Compare | `broker/baseline.py` | Keyword search and filter-only search, for comparison. |

## Known limits

- The concept map is hand-written and small. It will miss wordings it does not list. With more data, an embedding model (which places phrases with similar meanings close together) could suggest new phrases for a person to approve.
- Fit weights and tiers are design choices, not learned from evidence.
- The seven records and two cases are fictional; the results show the logic behaves as intended, not that it works in the real world.
