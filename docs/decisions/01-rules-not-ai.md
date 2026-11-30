# 01 · Rules, not AI: every match can be traced

## Context

Coordinators need to trace each referral. Reviewers also need to change inputs and see why results change.

## Decision

- Interpretation and matching use Python's standard library. The app makes no model calls and needs no API keys. One language model run was done offline. Its saved output is used for comparison only.
- The **concept map** (`data/concepts.json`) links different phrases to one concept. For example, “individually” and “one to one” map to *one to one support*. Each match records the words that triggered it.
- A small stemmer groups related words, so matching is not limited to exact keywords.
- The system scans role titles and activity text, not schedules or locations. It does not mistake “online” for “digital support”.
- The prototype has no chatbot, sign-in, payments, TeamKinetic integration or knowledge graph. These are outside the matching demonstration.

## Models suggest, rules decide: shown on held-out text

The concept map was written using the seven sample listings, so those listings cannot fairly test it. I wrote 15 volunteer statements and eight listings without using the map's phrases. They are stored in `data/heldout/`. An open sentence-embedding model (all-MiniLM-L6-v2) encoded them once, offline. The app compares the concept map with an embedding retriever through the same `Retriever` interface (*Behind the scenes → AI comparison*). Both methods suggest roles, and the same rules assess them.

Current results:
- **The concept map finds about half the relevant roles** (49% recall). It finds none for three volunteers whose wording is absent from the map.
- **The model finds 13 roles the map missed** (57% recall, 62% precision). It always suggests its three closest roles.
- **The rules rejected all eight model suggestions with no evidence of fit** and stopped others that failed a check. A model suggestion cannot become a recommendation on its own.
- **The comparison found two faults in the rules.** Seven unsuitable roles appeared across both methods because the system missed negation or matched format and audience instead of the activity.
- **The activity requirement fixed the second fault** (decision 04). Unsuitable recommendations fell from seven to one. Concept map precision rose from 54% to 78%, and model suggestions rose from 87% to 100% relevant.
- **Scoped negation fixed the first fault** (decision 02). A "no" now applies to the phrase it governs, in the volunteer's words and in the listing's. The last unsuitable recommendation came from a listing: "a small group rather than individual participants" had been read as one to one support. No unsuitable roles are now recommended by either method. Concept map precision is 83%, and every role it recommends is relevant.

The model may help retrieve roles. The larger gap is now recall, the relevant roles the concept map never proposes. Results are recalculated on each call, and `tests/test_heldout.py` checks the summary. **Who wrote what.** I wrote the 15 statements and eight listings by hand. The answer key (which roles suit which volunteer, judged on the activity) was drafted by the AI assistant that built the app. I then reviewed it row by row on 29 November 2026 and confirmed it without changes, deciding three judgement calls explicitly: h07, h10, and h11/h13 (recorded in `data/heldout/answer_key.json`). The labels are therefore not independent of me. A second person labelling independently would make the numbers stronger.

## Alternatives

- **An LLM to interpret and match.** Fluent, but not deterministic, hard to audit, and able to invent facts. That is the opposite of what a referral needs.
- **Embeddings.** Better recall, but opaque, and they need a dependency.

## Consequences

- The map only recognises listed phrases. It marks unfamiliar wording as “not understood” instead of guessing.
- **Different wording is the known weak spot.** "Cooking and chatting over a cuppa" finds no role, though Community café host fits. Neither does "benefits paperwork online", though Form-filling volunteer fits. The AI comparison shows a model would find more. The first release would add it as a suggester for coordinators only: a model suggestion with no rule evidence of fit is shown to a coordinator as "suggested, fit not confirmed", never recommended to a volunteer. It is not in the prototype because new text needs the model at run time: on the server it breaks the standard-library engine, through a hosted API it sends volunteers' words to a third party, and in the browser it adds a large first download. Adding the missing words to the map would fix these two sentences, but not the next ones, and "paperwork" already appears in a held-out listing, so it would also spoil that test.
- The Limits page shows this on one example: Case A reworded in everyday words (`rephrased` in `data/case_a.json`), read by the same rules and compared with the case file field by field. Most of the new wording is understood ("individually", "after work", "DBS"). Day ranges ("Monday to Friday", "Mon-Fri") cover every day in them, and a mode a few words after its verb is heard ("happy to do it remotely"), but never across "so", "but" or "not". A travel time ("a 10 minute drive") is heard but not converted to miles, because that would invent a fact (decision 03): the limit stays unknown, in person is inferred, and the distance becomes a check for each in-person role. Wording the rules don't know is listed as not understood, and wording known only in part can still be misread with nothing to flag it, so a person still reads what was heard. The comparison is computed on each call, so it changes if the rules change.
- Every result can be traced to a rule and its evidence. The same input always gives the same result.

## In the code

`brokerage/concepts.py` (stemming, `ConceptMap`), `brokerage/interpret.py`, `data/concepts.json`. The reworded case: `BrokerageService.rephrasing` and `rephrasing.rephrasing_view`, shown by `frontend/src/features/limits/RephrasingView.tsx`. The held-out comparison: `brokerage/embeddings.py` (the retriever over stored vectors), `brokerage/heldout.py`, `scripts/embed_heldout.py` (the one offline run), `data/heldout/`.

## Revisit when

There is enough real listing text to learn from. Even then, a model should only suggest phrases for a person to approve. Rules make the decisions.
