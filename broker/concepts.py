"""Map volunteer and role phrases to shared activity concepts."""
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
