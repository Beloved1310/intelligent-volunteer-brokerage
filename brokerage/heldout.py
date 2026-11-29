"""The held-out comparison: concept map versus a language model, on text neither was built from (decision 01).

data/concepts.json was written with the seven original records in view, so its results on them
prove little. Here both retrievers propose roles for fifteen held-out volunteer statements over
eight held-out listings (data/heldout/), and the unchanged pipeline decides. For every proposal
the comparison records what the rules did with it, so the question "can a model's suggestion
become a recommendation on its own?" is answered from the output, not asserted.

Relevance is scored against data/heldout/answer_key.json: the kind of activity only.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any, Dict, List, Set

from .catalogue import JsonCatalogue
from .concepts import label
from .domain import INFEASIBLE, NOT_RELEVANT, MatchEvaluation
from .embeddings import TOP_K, EmbeddingRetriever, StoredEmbeddings, listing_text
from .interpret import interpret
from .paths import DATA
from .pipeline import broker
from .retrieval import ConceptRetriever

HELDOUT = DATA / "heldout"
# The names the page shows for each method, defined once here.
METHODS = {"concept": {"name": "Concept map", "description": "Hand-written phrases"},
           "embedding": {"name": "Sentence model", "description": "Finds similar wording"}}

# What happened to a proposed role once the rules saw it.
RECOMMENDED, RANKED_LOWER, FAILED_CHECK, NO_EVIDENCE = "recommended", "ranked_lower", "failed_check", "no_evidence"
OUTCOME_TEXT = {
    RECOMMENDED: "Recommended",
    RANKED_LOWER: "Possible, ranked below the top three",
    FAILED_CHECK: "Stopped by a check",
    NO_EVIDENCE: "Not recommended: no evidence of fit the rules recognise (a suggestion for a coordinator)",
}


# Why a wrong role was recommended anyway. An analysis lens for this comparison, not a rule: the
# concept map itself treats these four as activities, which is one of the things this exposes.
FORMAT_OR_AUDIENCE = {"one_to_one", "group", "adults", "young_people"}
NEGATION, FORMAT_ONLY, ACTIVITY_LINK = "negation", "format_or_audience", "activity_link"
CAUSE_TEXT = {
    NEGATION: "a linked phrase sits after \"rather than\", so the rules read the opposite of what was meant",
    FORMAT_ONLY: "the only links are about format or audience (one to one, group, adults, young people), not the activity",
    ACTIVITY_LINK: "an activity link the answer key disagrees with",
}


def _cause(e: MatchEvaluation, statement: str) -> str:
    texts = [statement.lower().replace("-", " "), listing_text(e.opportunity).lower().replace("-", " ")]
    for b in e.bridges.values():
        for phrase in (b.volunteer_said, b.listing_says):
            if phrase and any(re.search(r"rather than[^.]*\b" + re.escape(phrase.lower().replace("-", " ")), t)
                              for t in texts):
                return NEGATION
    if all(c in FORMAT_OR_AUDIENCE for c in e.bridges):
        return FORMAT_ONLY
    return ACTIVITY_LINK


def _provenance(written: Dict[str, str], key: Dict[str, Any]) -> Dict[str, Any]:
    """Who wrote the test data and who drafted and reviewed the answer key, in words (decision 01)."""
    reviewed = bool(key.get("reviewed_by"))
    return {
        "statements": f"The statements and listings were {written['how'].split(',')[0]} by {written['written_by']}.",
        "answer_key": (f"The answer key was drafted by {key['drafted_by'].split(',')[0]} and "
                       + (f"reviewed row by row by {key['reviewed_by']} on {key['reviewed_on']} "
                          f"({key['changes_at_review']})." if reviewed else "has NOT been reviewed yet.")),
        "reviewed": reviewed,
        # One line for the page; the two sentences above stay in the payload for anyone who asks.
        "short": ("Statements: written by the project owner. Answer key: drafted by the AI assistant, "
                  + ("reviewed row by row by the owner." if reviewed else "NOT yet reviewed.")),
        "limitation": key.get("limitation", ""),
    }


def _load(name: str) -> Dict[str, Any]:
    with open(HELDOUT / name, encoding="utf-8") as f:
        return json.load(f)


def _outcome(e: MatchEvaluation, recommended: List[str]) -> Dict[str, str]:
    if e.opportunity.id in recommended:
        return {"outcome": RECOMMENDED, "detail": f"#{e.rank}"}
    if e.feasibility.status == INFEASIBLE:
        return {"outcome": FAILED_CHECK, "detail": e.failures[0].detail}
    if e.match_level == NOT_RELEVANT:
        return {"outcome": NO_EVIDENCE, "detail": e.retrieval.reason}
    return {"outcome": RANKED_LOWER, "detail": f"#{e.rank}"}


@lru_cache(maxsize=1)
def compare() -> Dict[str, Any]:
    """Run both retrievers on the held-out set. Static data, so computed once per process."""
    volunteers, answer_key = _load("volunteers.json"), _load("answer_key.json")
    statements = volunteers["statements"]
    key: Dict[str, List[str]] = answer_key["relevant"]
    catalogue = JsonCatalogue(HELDOUT / "opportunities.json").load()
    title = {o.id: o.title for o in catalogue}
    store = StoredEmbeddings()
    retrievers = {"concept": ConceptRetriever(), "embedding": EmbeddingRetriever(store)}

    totals = {m: {"relevant": 0, "proposed": 0, "proposed_relevant": 0, "recommended": 0,
                  "recommended_relevant": 0, FAILED_CHECK: 0, NO_EVIDENCE: 0, "wrong_recommended": 0,
                  "causes": {c: 0 for c in CAUSE_TEXT}}
              for m in METHODS}
    rows = []
    for s in statements:
        needs = interpret(s["text"])
        relevant: Set[str] = set(key[s["id"]])
        row: Dict[str, Any] = {"id": s["id"], "text": s["text"],
                               "relevant": sorted(title[i] for i in relevant), "methods": {}}
        found = {}
        for m, retriever in retrievers.items():
            result = broker(needs, catalogue, retriever=retriever)
            recommended = [e.opportunity.id for e in result.recommended]
            sims = retriever.similarities(catalogue, needs) if m == "embedding" else {}
            proposed = [e for e in result.evaluations if e.candidate]
            found[m] = {e.opportunity.id for e in proposed}
            t = totals[m]
            t["relevant"] += len(relevant)
            t["proposed"] += len(proposed)
            t["proposed_relevant"] += len(found[m] & relevant)
            t["recommended"] += len(recommended)
            t["recommended_relevant"] += len(set(recommended) & relevant)
            items = []
            for e in sorted(proposed, key=lambda e: (-sims.get(e.opportunity.id, 0), e.opportunity.title)):
                o = _outcome(e, recommended)
                is_relevant = e.opportunity.id in relevant
                cause = None
                if not is_relevant:
                    if o["outcome"] in (FAILED_CHECK, NO_EVIDENCE):
                        t[o["outcome"]] += 1
                    elif o["outcome"] == RECOMMENDED:
                        t["wrong_recommended"] += 1
                        cause = _cause(e, s["text"])
                        t["causes"][cause] += 1
                # The evidence the rules relied on: the concept-map links between the two texts.
                evidence = [f"{label(b.concept)}: \"{b.volunteer_said}\" ~ \"{b.listing_says}\""
                            for b in e.bridges.values()]
                items.append({"title": e.opportunity.title, "relevant": is_relevant, "evidence": evidence,
                              "why_wrong": CAUSE_TEXT[cause] if cause else "",
                              "similarity": round(sims[e.opportunity.id], 2) if sims else None,
                              "outcome": o["outcome"], "outcome_text": OUTCOME_TEXT[o["outcome"]],
                              "detail": o["detail"]})
            row["methods"][m] = {"proposed": items,
                                 "recommended": [title[i] for i in recommended],
                                 "missed": sorted(title[i] for i in relevant - found[m])}
        row["model_only"] = sorted(title[i] for i in (found["embedding"] - found["concept"]) & relevant)
        rows.append(row)

    def _finding(summary: Dict[str, Any]) -> str:
        """The headline, written from the counts, so it cannot claim more than the data shows."""
        held = summary["embedding"][NO_EVIDENCE]
        wrong = sum(x["wrong_recommended"] for x in summary.values())
        causes = {c: sum(x["causes"][c] for x in summary.values()) for c in CAUSE_TEXT}
        parts = [f"{n} because {CAUSE_TEXT[c]}" for c, n in causes.items() if n]
        found_more = sum(len(r["model_only"]) for r in rows)
        opening = (f"The model found {found_more} relevant roles the concept map missed, and the rules held back all "
                   f"{held} of its suggestions that had no evidence of fit. ")
        if not wrong:
            return opening + ("Across both methods, no wrong role was still recommended. The larger "
                              "gap is recall: relevant roles the concept map never proposed.")
        return (opening + f"Across both methods, {wrong} wrong "
                f"{'role was' if wrong == 1 else 'roles were'} still recommended: " + "; ".join(parts) + ". Each comes from how the rules read the "
                f"evidence, not from the model, so that is what to improve next.")

    def rate(a: int, b: int):
        return round(a / b, 2) if b else None

    summary = {m: {"label": METHODS[m]["name"], "description": METHODS[m]["description"],
                   "recall": rate(t["proposed_relevant"], t["relevant"]),
                   "precision": rate(t["proposed_relevant"], t["proposed"]),
                   "recommendation_precision": rate(t["recommended_relevant"], t["recommended"]),
                   **t} for m, t in totals.items()}
    return {"model": store.model, "top_k": TOP_K, "volunteers": len(statements), "listings": len(catalogue),
            "outcomes": OUTCOME_TEXT, "summary": summary, "rows": rows,
            "finding": _finding(summary),
            "provenance": _provenance(volunteers["provenance"], answer_key["provenance"]),
            "about": ("Fifteen volunteer statements and eight listings written without the concept map's "
                      "wording, stored apart from the original records. Each retriever proposes roles; the same "
                      "rules then decide. Relevance is judged on the kind of activity only. The model proposes "
                      f"its closest {TOP_K}, fixed before any result was seen.")}
