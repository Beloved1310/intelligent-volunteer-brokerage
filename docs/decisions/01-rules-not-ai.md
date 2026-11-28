# 01 · Rules, not AI: every match can be traced

**Status:** Accepted · **Brings together:** D-1, D-3, D-23, D-33, D-52

## Context

A coordinator can only trust a referral they can trace. The panel also needs to run the prototype on any laptop, change an input, and watch the result move for a reason they can see.

## Decision

- Interpretation and matching are rules, written in Python with the standard library only. There are no models, embeddings, LLM calls or API keys.
- Different wordings meet through a readable **concept map** (`data/concepts.json`). For example, "individually" and "one to one" both reach *one to one support*. Every match keeps the words that triggered it.
- A small in-house stemmer lets "computers", "computing" and "technology" reach the same concept, so matching isn't exact keyword matching.
- Only a role's title and activity text are scanned, never its "when and where". The delivery mode "online" is never read as the activity "digital support".
- No chatbot, authentication, payments, TeamKinetic integration or knowledge graph. Each would add surface area without making the brokerage idea easier to see.

## Alternatives

- **An LLM to interpret and match.** Fluent, but not deterministic, hard to audit, and able to invent facts. That is the opposite of what a referral needs.
- **Embeddings.** Better recall, but opaque, and they need a dependency.

## Consequences

- Recall is limited to the phrases the map lists. Wording it doesn't know is listed as "not understood", never guessed.
- In exchange, every output can be traced to a rule and a quote, and the same input always gives the same result.

## In the code

`brokerage/concepts.py` (stemming, `ConceptMap`), `brokerage/interpret.py`, `data/concepts.json`.

## Revisit when

There is enough real listing text to learn from. Even then, a model should only *suggest* phrases for a person to approve. Models suggest; rules decide.
