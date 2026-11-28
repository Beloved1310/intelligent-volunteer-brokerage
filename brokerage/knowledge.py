"""Domain knowledge: the concept map, and the two-layer opportunity catalogue.

Concept map (FR4)
    Adapted from broker/concepts.py and extended. Matching is not exact
    keyword matching: both the text and each phrase are reduced to word stems,
    so "technology", "computers" and "computing" all reach digital support,
    and "individually" and "one to one" both reach one-to-one support. The
    words actually found in the text are returned, so explanations quote the
    real wording. It is a readable list, not a trained model, so a panel member
    can see why two wordings were linked and add a phrase to change it.

    Only an opportunity's title and 'involves' text are scanned, never its
    'when and where', so the delivery mode "online" is never read as the
    activity "digital support". For the same reason the bare word "online" is
    not a digital-support phrase.

Opportunity layers (FR3)
    parse_opportunity() keeps the provider's record verbatim and derives each
    structured attribute from it, marking whether the record states it
    (RECORD) or the system derived it (DERIVED). Example: "Tue daytime · 1 mile"
    states a distance but never says "in person"; mode=in_person is DERIVED.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from .model import (DERIVED, NOT_APPLICABLE, NOT_RECORDED, PERIODS, RECORD, WEEK, Attribute,
                    Opportunity)

DEFAULT_CATALOGUE = Path(__file__).resolve().parent.parent / "data" / "opportunities.json"

CONCEPTS = {
    "one_to_one": {
        "label": "one to one support",
        "phrases": ["one to one", "one on one", "1:1", "1 to 1", "individually", "individual"],
    },
    "group": {
        "label": "group or team work",
        "phrases": ["group", "small team", "team", "alongside"],
    },
    "digital_support": {
        "label": "digital support",
        "phrases": ["digital", "get online", "online forms", "online services", "smartphone",
                    "computer", "computing", "internet", "tablet", "email", "tech",
                    "technology", "apps"],
    },
    "language_support": {
        "label": "language support",
        "phrases": ["practise english", "english", "conversation", "esol"],
    },
    "reading": {
        "label": "reading support",
        "phrases": ["reading", "reader", "literacy", "book"],
    },
    "hospitality": {
        "label": "hospitality",
        "phrases": ["refreshments", "welcome visitors", "cafe", "café", "serve"],
    },
    "food": {
        "label": "food distribution",
        "phrases": ["food", "parcel", "food bank"],
    },
    "young_people": {
        "label": "work with young people",
        "phrases": ["young", "youth", "children", "kids", "teenager"],
    },
    "adults": {
        "label": "work with adults",
        "phrases": ["adult"],
    },
}

# Delivery-mode preferences: soft signals matched against the 'mode' attribute.
MODE_PREFERENCES = {
    "prefers_online": {"label": "volunteering online", "mode": "online"},
    "prefers_in_person": {"label": "volunteering in person", "mode": "in_person"},
}

# A preferred concept that clashes with another concept found in the same role.
CONFLICTS = {"one_to_one": "group"}

# Requirement wording in a record -> requirement code used by eligibility checks.
REQUIREMENT_TERMS = {
    "verified safeguarding clearance": "verified_safeguarding_clearance",
}


# ---- stem-based concept matching ----------------------------------------

_SUFFIXES = (("ings", ""), ("ing", ""), ("ers", ""), ("ies", "y"), ("er", ""), ("es", ""),
             ("ed", ""), ("ly", ""), ("s", ""), ("e", ""))


def stem(word: str) -> str:
    """A deliberately tiny, predictable stemmer (no external library)."""
    if len(word) <= 4:
        return word
    for suffix, repl in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)] + repl
    return word


def normalise(text: str) -> str:
    text = text.lower().replace("’", "'")
    text = re.sub(r"[-–—]", " ", text)  # one-to-one -> one to one
    return re.sub(r"\s+", " ", text)


def _tokens(text: str) -> List[str]:
    return re.findall(r"[\w:]+", normalise(text))


_PHRASE_STEMS = {c: [(p, [stem(t) for t in _tokens(p)]) for p in spec["phrases"]]
                 for c, spec in CONCEPTS.items()}


def find_concepts(text: str) -> Dict[str, List[str]]:
    """Return {concept: [the words found in the text, earliest first]}."""
    words = _tokens(text)
    stems = [stem(w) for w in words]
    found: Dict[str, List[str]] = {}
    for concept, phrases in _PHRASE_STEMS.items():
        hits: List[Tuple[int, str]] = []
        for _, pst in phrases:
            n = len(pst)
            for i in range(len(stems) - n + 1):
                if stems[i:i + n] == pst:
                    hits.append((i, " ".join(words[i:i + n])))
                    break
        if hits:
            seen, ordered = set(), []
            for _, q in sorted(hits):
                if q not in seen:
                    seen.add(q)
                    ordered.append(q)
            found[concept] = ordered
    return found


def opportunity_concepts(opp: Opportunity) -> Dict[str, List[str]]:
    """Derived activity concepts, from the record's activity text and title only."""
    return find_concepts(opp.involves + ". " + opp.title)


def label(concept: str) -> str:
    if concept in MODE_PREFERENCES:
        return MODE_PREFERENCES[concept]["label"]
    return CONCEPTS.get(concept, {}).get("label", concept.replace("_", " "))


def is_activity(concept: str) -> bool:
    return concept in CONCEPTS


# ---- record -> structured attributes ------------------------------------

_DAYS = {d.lower(): d for d in WEEK}
_DAYS.update({"monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu",
              "friday": "Fri", "saturday": "Sat", "sunday": "Sun"})


def parse_opportunity(d: dict) -> Opportunity:
    record = dict(d["record"])
    ww = record.get("when_where", "")
    low = ww.lower()
    attrs: Dict[str, Attribute] = {}

    m = re.search(r"\b(" + "|".join(_DAYS) + r")\b", low)
    attrs["day"] = (Attribute(_DAYS[m.group(1)], RECORD, ww[m.start():m.end()]) if m
                    else Attribute(None, NOT_RECORDED, note="The record gives no day."))
    m = re.search(r"\b(" + "|".join(PERIODS) + r")\b", low)
    attrs["period"] = (Attribute(m.group(1), RECORD, ww[m.start():m.end()]) if m
                       else Attribute(None, NOT_RECORDED, note="The record gives no time of day."))

    dist = re.search(r"(\d+(?:\.\d+)?)\s*miles?", low)
    online = re.search(r"\bonline\b", low)
    in_person = re.search(r"\bin person\b", low)
    if online:
        attrs["mode"] = Attribute("online", RECORD, ww[online.start():online.end()])
    elif in_person:
        attrs["mode"] = Attribute("in_person", RECORD, ww[in_person.start():in_person.end()])
    elif dist:
        attrs["mode"] = Attribute("in_person", DERIVED, ww[dist.start():dist.end()],
                                  "The record gives a distance but does not say 'in person'; "
                                  "in person is derived from the distance.")
    else:
        attrs["mode"] = Attribute(None, NOT_RECORDED, note="The record does not say online or "
                                                           "in person.")

    if attrs["mode"].value == "online":
        attrs["distance_miles"] = Attribute(None, NOT_APPLICABLE, note="Online role.")
    elif dist:
        attrs["distance_miles"] = Attribute(float(dist.group(1)), RECORD,
                                            ww[dist.start():dist.end()])
    else:
        nr = re.search(r"distance not recorded", low)
        attrs["distance_miles"] = Attribute(None, NOT_RECORDED,
                                            ww[nr.start():nr.end()] if nr else "",
                                            "The record does not give a distance.")

    req = record.get("requirement", "").strip()
    if not req or req.lower() in ("none listed", "none"):
        attrs["requirements"] = Attribute((), RECORD, req or "",
                                          "The record lists no requirement; this is not proof "
                                          "that none exists.")
    else:
        codes = tuple(REQUIREMENT_TERMS.get(part.strip().lower(),
                                            "unrecognised:" + part.strip())
                      for part in re.split(r";|\band\b", req) if part.strip())
        attrs["requirements"] = Attribute(codes, RECORD, req)

    return Opportunity(d["id"], d["title"], record, attrs)


def load_catalogue(path=DEFAULT_CATALOGUE) -> List[Opportunity]:
    with open(path, encoding="utf-8") as f:
        return [parse_opportunity(d) for d in json.load(f)["opportunities"]]


def load_raw_catalogue(path=DEFAULT_CATALOGUE) -> List[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["opportunities"]
