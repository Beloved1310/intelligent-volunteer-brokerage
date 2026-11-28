"""Knowledge layer: the concept map and the opportunity catalogue.

Both are loaded from data files, so they can change without changing code (NFR8):
- data/concepts.json        the concept map (wordings -> shared concepts)
- data/opportunities.json   the catalogue (provider records)

Concept map (FR4)
    Matching is not exact keyword matching: both the text and each phrase are
    reduced to word stems, so "technology", "computers" and "computing" all
    reach digital support. The words actually found are returned, so
    explanations quote real wording. Only an opportunity's title and activity
    text are scanned, never its 'when and where', so the delivery mode
    "online" is never read as the activity "digital support".

Catalogue (FR3, NFR9)
    A CatalogueSource is anything with load() -> List[Opportunity]. Today that is
    JsonCatalogue over fictional records; a TeamKinetic API or knowledge-graph
    source would implement the same method. parse_opportunity() keeps the record
    verbatim and derives each structured attribute from it, marking whether the
    record states it (RECORD) or the system derived it (DERIVED).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Protocol, Tuple

from .domain import (DERIVED, NOT_APPLICABLE, NOT_RECORDED, PERIODS, RECORD, WEEK, Attribute,
                    Opportunity)

DATA = Path(__file__).resolve().parent.parent / "data"
DEFAULT_CATALOGUE = DATA / "opportunities.json"
DEFAULT_CONCEPTS = DATA / "concepts.json"


# ---- stems ----------------------------------------------------------------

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


def _strip_notes(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


# ---- concept map -----------------------------------------------------------

_LABELS: Dict[str, str] = {}   # every loaded map registers its labels, for explanations


class ConceptMap:
    """A concept map loaded from data. Matching rules live here; vocabulary lives in the file."""

    def __init__(self, data: dict):
        self.concepts: Dict[str, dict] = _strip_notes(data["concepts"])
        self.mode_preferences: Dict[str, dict] = _strip_notes(data.get("mode_preferences", {}))
        self.conflicts: Dict[str, str] = _strip_notes(data.get("conflicts", {}))
        self.requirement_terms: Dict[str, str] = _strip_notes(data.get("requirement_terms", {}))
        self._stems = {c: [[stem(t) for t in _tokens(p)] for p in spec["phrases"]]
                       for c, spec in self.concepts.items()}
        _LABELS.update(self.labels())

    @classmethod
    def from_file(cls, path=DEFAULT_CONCEPTS) -> "ConceptMap":
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def find(self, text: str) -> Dict[str, List[str]]:
        """Return {concept: [the words found in the text, earliest first]}."""
        words = _tokens(text)
        stems = [stem(w) for w in words]
        found: Dict[str, List[str]] = {}
        for concept, phrases in self._stems.items():
            hits: List[Tuple[int, str]] = []
            for pst in phrases:
                n = len(pst)
                for i in range(len(stems) - n + 1):
                    if stems[i:i + n] == pst:
                        hits.append((i, " ".join(words[i:i + n])))
                        break
            if hits:
                found[concept] = list(dict.fromkeys(q for _, q in sorted(hits)))
        return found

    def opportunity_concepts(self, opp: Opportunity) -> Dict[str, List[str]]:
        """Derived activity concepts, from the record's activity text and title only."""
        return self.find(opp.involves + ". " + opp.title)

    def is_activity(self, concept: str) -> bool:
        return concept in self.concepts

    def label(self, concept: str) -> str:
        if concept in self.mode_preferences:
            return self.mode_preferences[concept]["label"]
        if concept in self.concepts:
            return self.concepts[concept]["label"]
        return _LABELS.get(concept, concept.replace("_", " "))

    def labels(self) -> Dict[str, str]:
        out = {k: v["label"] for k, v in self.concepts.items()}
        out.update({k: v["label"] for k, v in self.mode_preferences.items()})
        return out


DEFAULT_MAP = ConceptMap.from_file()


def find_concepts(text: str, cmap: Optional[ConceptMap] = None) -> Dict[str, List[str]]:
    return (cmap or DEFAULT_MAP).find(text)


def opportunity_concepts(opp: Opportunity, cmap: Optional[ConceptMap] = None) -> Dict[str, List[str]]:
    return (cmap or DEFAULT_MAP).opportunity_concepts(opp)


def is_activity(concept: str, cmap: Optional[ConceptMap] = None) -> bool:
    return (cmap or DEFAULT_MAP).is_activity(concept)


def label(concept: str) -> str:
    """Human label for a concept from any loaded map (labels are not secret or map-specific)."""
    return DEFAULT_MAP.label(concept)


# ---- record -> structured attributes ------------------------------------

_DAYS = {d.lower(): d for d in WEEK}
_DAYS.update({"monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu",
              "friday": "Fri", "saturday": "Sat", "sunday": "Sun"})


def _when_attributes(ww: str) -> Dict[str, Attribute]:
    low = ww.lower()
    attrs: Dict[str, Attribute] = {}
    m = re.search(r"\b(" + "|".join(_DAYS) + r")\b", low)
    attrs["day"] = (Attribute(_DAYS[m.group(1)], RECORD, ww[m.start():m.end()]) if m
                    else Attribute(None, NOT_RECORDED, note="The record gives no day."))
    m = re.search(r"\b(" + "|".join(PERIODS) + r")s?\b", low)   # "Evenings" as well as "evening"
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
        attrs["mode"] = Attribute(None, NOT_RECORDED,
                                  note="The record does not say online or in person.")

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
    return attrs


def parse_opportunity(d: dict, cmap: Optional[ConceptMap] = None) -> Opportunity:
    terms = (cmap or DEFAULT_MAP).requirement_terms
    record = dict(d["record"])
    attrs = _when_attributes(record.get("when_where", ""))
    req = record.get("requirement", "").strip()
    if not req or req.lower() in ("none listed", "none"):
        attrs["requirements"] = Attribute((), RECORD, req,
                                          "The record lists no requirement; this is not proof "
                                          "that none exists.")
    else:
        codes = tuple(terms.get(part.strip().lower(), "unrecognised:" + part.strip())
                      for part in re.split(r";|\band\b", req) if part.strip())
        attrs["requirements"] = Attribute(codes, RECORD, req)
    return Opportunity(d["id"], d["title"], record, attrs)


# ---- catalogue sources (NFR9) ----------------------------------------------

class CatalogueSource(Protocol):
    """Anything that can supply opportunities. Replace JsonCatalogue to change the data source."""

    def load(self) -> List[Opportunity]:
        ...


class JsonCatalogue:
    """Opportunities from a JSON file of provider records (the exercise's fictional data)."""

    def __init__(self, path=DEFAULT_CATALOGUE, cmap: Optional[ConceptMap] = None):
        self.path, self.cmap = Path(path), cmap

    def load(self) -> List[Opportunity]:
        return [parse_opportunity(d, self.cmap) for d in self.raw()]

    def raw(self) -> List[dict]:
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)["opportunities"]


def load_catalogue(path=DEFAULT_CATALOGUE) -> List[Opportunity]:
    return JsonCatalogue(path).load()


def load_raw_catalogue(path=DEFAULT_CATALOGUE) -> List[dict]:
    return JsonCatalogue(path).raw()
