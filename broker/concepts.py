"""Concept map: links different wordings of the same activity to one shared concept.

This is the part that handles "similar interests described in different words".
It is deliberately a readable list, not a trained model, so the panel can see
exactly why a role matched and can add a phrase and watch the result change.

Design decisions
- Only the opportunity's title and 'involves' text are scanned. The 'when and
  where' field is not, so the delivery mode "online" is never mistaken for the
  activity "digital support".
- For the same reason, the bare word "online" is not a digital-support phrase;
  "get online" and "online forms" are, because they describe what the volunteer does.
- Every match keeps the phrase that triggered it, so explanations can quote it
  and a coordinator can challenge it.
"""
import re

CONCEPTS = {
    "one_to_one": {
        "label": "one to one support",
        "phrases": ["one to one", "one on one", "1:1", "individually", "individual"],
    },
    "group": {
        "label": "group or team work",
        "phrases": ["group", "small team", "team", "alongside"],
    },
    "digital_support": {
        "label": "digital support",
        "phrases": ["digital", "get online", "online forms", "online services",
                    "smartphone", "computer", "internet", "tablet", "email"],
    },
    "language_support": {
        "label": "language support",
        "phrases": ["practise english", "english", "conversation"],
    },
    "reading": {
        "label": "reading support",
        "phrases": ["reading", "readers", "literacy"],
    },
    "hospitality": {
        "label": "hospitality",
        "phrases": ["refreshments", "welcome visitors", "cafe", "café"],
    },
    "food": {
        "label": "food distribution",
        "phrases": ["food", "parcels"],
    },
    "young_people": {
        "label": "work with young people",
        "phrases": ["young", "youth", "children"],
    },
    "adults": {
        "label": "work with adults",
        "phrases": ["adults", "adult"],
    },
}

# A preferred concept that clashes with another concept found in the same role.
CONFLICTS = {"one_to_one": "group"}


def _normalise(text):
    text = text.lower()
    text = re.sub(r"[-–—]", " ", text)  # one-to-one -> one to one
    return re.sub(r"\s+", " ", text)


def find_concepts(text):
    """Return {concept: [phrases found]} for a piece of text."""
    norm = _normalise(text)
    found = {}
    for concept, spec in CONCEPTS.items():
        hits = []
        for p in spec["phrases"]:
            m = re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", norm)
            if m:
                hits.append((m.start(), p))
        if hits:
            found[concept] = [p for _, p in sorted(hits)]  # earliest phrase first
    return found


def opportunity_concepts(opp):
    """Derived tags for an opportunity, from its activity text and title only.

    The activity text comes first so explanations quote what the role involves
    rather than its title."""
    return find_concepts(opp["record"]["involves"] + ". " + opp["title"])


def label(concept):
    return CONCEPTS.get(concept, {}).get("label", concept.replace("_", " "))
