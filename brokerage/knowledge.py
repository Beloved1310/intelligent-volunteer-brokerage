"""Domain knowledge: the concept map and the opportunity catalogue.

The concept map is adapted from broker/concepts.py (the earlier CLI prototype)
and slightly extended for volunteer-side wording ("computers", "kids").
It is deliberately a readable list, not a trained model, so a panel member can
see why two different wordings were linked and can add a phrase to change it.

Only an opportunity's title and 'involves' text are scanned, never its
'when and where', so the delivery mode "online" is never read as the activity
"digital support". For the same reason the bare word "online" is not a
digital-support phrase.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

from .model import Opportunity

DEFAULT_CATALOGUE = Path(__file__).resolve().parent.parent / "data" / "opportunities.json"

CONCEPTS = {
    "one_to_one": {
        "label": "one to one support",
        "phrases": ["one to one", "one on one", "1:1", "1 to 1", "individually", "individual"],
    },
    "group": {
        "label": "group or team work",
        "phrases": ["group", "groups", "small team", "team", "teams", "alongside"],
    },
    "digital_support": {
        "label": "digital support",
        "phrases": ["digital", "get online", "online forms", "online services", "smartphone",
                    "smartphones", "computer", "computers", "internet", "tablet", "tablets",
                    "email", "tech", "technology"],
    },
    "language_support": {
        "label": "language support",
        "phrases": ["practise english", "english", "conversation", "esol"],
    },
    "reading": {
        "label": "reading support",
        "phrases": ["reading", "readers", "literacy", "books"],
    },
    "hospitality": {
        "label": "hospitality",
        "phrases": ["refreshments", "welcome visitors", "cafe", "café", "serving"],
    },
    "food": {
        "label": "food distribution",
        "phrases": ["food", "parcels", "food bank"],
    },
    "young_people": {
        "label": "work with young people",
        "phrases": ["young", "youth", "children", "kids", "teenagers"],
    },
    "adults": {
        "label": "work with adults",
        "phrases": ["adults", "adult"],
    },
}

# A preferred concept that clashes with another concept found in the same role.
CONFLICTS = {"one_to_one": "group"}


def normalise(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[-–—]", " ", text)  # one-to-one -> one to one
    return re.sub(r"\s+", " ", text)


def find_concepts(text: str) -> Dict[str, List[str]]:
    """Return {concept: [phrases found, earliest first]} for a piece of text."""
    norm = normalise(text)
    found: Dict[str, List[str]] = {}
    for concept, spec in CONCEPTS.items():
        hits = []
        for p in spec["phrases"]:
            m = re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", norm)
            if m:
                hits.append((m.start(), p))
        if hits:
            found[concept] = [p for _, p in sorted(hits)]
    return found


def opportunity_concepts(opp: Opportunity) -> Dict[str, List[str]]:
    """Derived tags for an opportunity, from its activity text and title only."""
    return find_concepts(opp.involves + ". " + opp.title)


def label(concept: str) -> str:
    return CONCEPTS.get(concept, {}).get("label", concept.replace("_", " "))


def load_catalogue(path=DEFAULT_CATALOGUE) -> List[Opportunity]:
    with open(path, encoding="utf-8") as f:
        return [Opportunity.from_record(d) for d in json.load(f)["opportunities"]]
