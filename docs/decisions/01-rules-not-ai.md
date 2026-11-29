# 01 · Rules, not AI: every match can be traced

## Context

A coordinator can only trust a referral they can trace. The panel also needs to run the prototype on any laptop, change an input, and watch the result move for a reason they can see.

## Decision

- Interpretation and matching are rules, written in Python with the standard library only. At runtime there are no models, LLM calls or API keys. A language model has been run once, offline, to show where a model would help (below), and the app reads its stored output as data.
- Different wordings meet through a readable **concept map** (`data/concepts.json`). For example, "individually" and "one to one" both reach *one to one support*. Every match keeps the words that triggered it.
- A small in-house stemmer lets "computers", "computing" and "technology" reach the same concept, so matching isn't exact keyword matching.
- Only a role's title and activity text are scanned, never its "when and where". The delivery mode "online" is never read as the activity "digital support".
- No chatbot, authentication, payments, TeamKinetic integration or knowledge graph. Each would add surface area without making the brokerage idea easier to see.

## Models suggest, rules decide: shown on held-out text

The concept map was written with the seven records in view, so its results on them prove little. Fifteen volunteer statements and eight listings were written by the project owner without the map's wording, and stored apart (`data/heldout/`). A small open sentence-embedding model (all-MiniLM-L6-v2) embedded them once, offline. The app then compares the concept map with an embedding retriever, behind the same `Retriever` seam (*Behind the scenes → Models suggest, rules decide*). Each method only proposes roles, and the same rules decide.

At the time of writing:
- **The concept map finds about half the relevant roles** (recall 51%). For three of the fifteen volunteers it proposes nothing, because they used none of its phrases.
- **The model finds 12 relevant roles the map missed** (recall 57%, precision 62%). It proposes its closest three, a number fixed before any result was seen.
- **The rules held back every model suggestion that had no evidence of fit** (8), and stopped others with a failed check. The model cannot turn a suggestion into a recommendation by itself.
- **The comparison found two faults in the rules, not the model.** Wrong roles were still recommended (7 across both methods) when a negation was ignored ("rather than a whole group" read as wanting group work), or when the only links were format or audience ("one to one", "adults").
- **The second fault is fixed** by the minimum bar in decision 04: a recommendation must match the work the volunteer asked for. Wrong recommendations fell from 7 to 1. The concept map's precision rose from 54% to 78%, and the model's recommendations went from 87% to 100% relevant. The one left is a negation.

So the model is worth adding as a retriever, and the next work in the rules is negation. The numbers are computed on each call, and `tests/test_heldout.py` keeps the headline consistent with them. The answer key was drafted by the assistant and still needs the owner's review.

## Alternatives

- **An LLM to interpret and match.** Fluent, but not deterministic, hard to audit, and able to invent facts. That is the opposite of what a referral needs.
- **Embeddings.** Better recall, but opaque, and they need a dependency.

## Consequences

- Recall is limited to the phrases the map lists. Wording it doesn't know is listed as "not understood", never guessed.
- The Limits page shows this on one example: Case A reworded in everyday words (`rephrased` in `data/case_a.json`), read by the same rules and compared with the case file field by field. Some of the new wording is understood ("individually", "after work", "DBS"). Some is missed ("remotely", "a 10 minute drive"), and each missed fact becomes a check. Some is misread: "Monday to Friday" is read as only Monday and Friday, and nothing flags it, so a person still reads what was heard. The comparison is computed on each call, so it changes if the rules change.
- In exchange, every output can be traced to a rule and a quote, and the same input always gives the same result.

## In the code

`brokerage/concepts.py` (stemming, `ConceptMap`), `brokerage/interpret.py`, `data/concepts.json`. The reworded case: `BrokerageService.rephrasing` and `views.rephrasing_view`, shown by `frontend/src/features/limits/RephrasingView.tsx`. The held-out comparison: `brokerage/embeddings.py` (the retriever over stored vectors), `brokerage/heldout.py`, `scripts/embed_heldout.py` (the one offline run), `data/heldout/`.

## Revisit when

There is enough real listing text to learn from. Even then, a model should only *suggest* phrases for a person to approve. Models suggest; rules decide.
