"""The concept map: different wordings reduced to shared concepts (data/concepts.json).

Both the text and each phrase are reduced to word stems, so "technology", "computers" and
"computing" reach the same concept, and the words actually found are returned so that
explanations quote real wording.
"""
from __future__ import annotations

import json
import re
from typing import Dict, List, Optional, Tuple

from .domain import Opportunity
from .paths import DATA

DEFAULT_CONCEPTS = DATA / "concepts.json"

# Concept kinds (data/concepts.json "kind"; activity when absent).
ACTIVITY, FORMAT, AUDIENCE = "activity", "format", "audience"
CONCEPT_KINDS = (ACTIVITY, FORMAT, AUDIENCE)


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


# ---- whether a phrase is wanted or ruled out ---------------------------------

AVOID = re.compile(r"\b(?:don't want|do not want|not interested|rather not|no longer want|avoid|"
                   r"not keen|prefer not|don't like|do not like|not comfortable|can't work with)\b",
                   re.I)
# A "no" scoped to one phrase, not the whole clause. A refusal cue within a few words before the
# phrase ("I can't do group work", "no group work", "not in a group"), or a dismissal straight
# after it ("group work isn't for me"), rules the concept out, like AVOID. A contrast cue
# ("rather than", "instead of") only stops the phrase counting as a wish.
REFUSE = re.compile(r"\b(?:can't|cannot|can not|can no longer|no longer|unable to|not able to|"
                    r"won't|will not|never|don't|do not|not|no)\b", re.I)
REFUSE_AFTER = re.compile(r"^\W*(?:\w+\W+){0,3}?(?P<cue>(?:isn't|is not|aren't|are not|not)\s+"
                          r"(?:for me|my thing))\b", re.I)
CONTRAST = re.compile(r"\b(?:rather than|instead of|other than)\b", re.I)
# Look negative, but aren't a "no" to what follows.
NOT_A_REFUSAL = re.compile(r"\b(?:don't mind|do not mind|not only|not just|can't wait|cannot wait|"
                           r"no problem with|never mind|not sure)\b", re.I)
SCOPE_BREAK = re.compile(r"\b(?:and|so|because|while|whereas|then)\b", re.I)
SCOPE_WORDS = 6


def phrase_polarity(clause: str, phrase: str) -> Tuple[str, str]:
    """Whether the volunteer wants, refuses or sets aside this phrase: ('wanted' | 'refused' |
    'contrasted', the cue). Only the words just before the phrase, back to the last 'and' or
    'so', count, so "I want digital support and don't want group work" refuses only group work."""
    clause = normalise(clause)
    at = re.search(r"\b" + re.escape(normalise(phrase)) + r"\b", clause)
    if not at:
        return "wanted", ""
    before, after = clause[:at.start()], clause[at.end():]
    breaks = list(SCOPE_BREAK.finditer(before))
    scope = NOT_A_REFUSAL.sub(" ", before[breaks[-1].end():] if breaks else before)
    near = " ".join(scope.split()[-SCOPE_WORDS:])   # a refusal must be close to the phrase
    for pattern in (AVOID, REFUSE):
        cues = list(pattern.finditer(near))
        if cues:
            contrast = CONTRAST.search(near[cues[-1].end():])
            if contrast:   # "not ... rather than X": the contrast is nearer, so it governs
                return "contrasted", contrast.group(0)
            return "refused", cues[-1].group(0)
    contrast = list(CONTRAST.finditer(scope))   # "A rather than being responsible for a group"
    if contrast:
        return "contrasted", contrast[-1].group(0)
    dismissed = REFUSE_AFTER.search(after)
    if dismissed:
        return "refused", dismissed.group("cue")
    return "wanted", ""


def _clause_split(text: str) -> List[str]:
    """Sentences, then 'but' and commas: the reach of one "no"."""
    parts = re.split(r"[.!?;]+\s*|,\s*|\s+(?:but|however|although|though)\s+", text, flags=re.I)
    return [p.strip() for p in parts if p and p.strip()]


def _tokens(text: str) -> List[str]:
    return re.findall(r"[\w:]+", normalise(text))


def _strip_notes(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


# ---- concept map -----------------------------------------------------------

_LABELS: Dict[str, str] = {}   # every loaded map registers its labels, for explanations


class ConceptMap:
    """A concept map loaded from data. Matching rules live here; vocabulary lives in the file.

    The file is a small controlled vocabulary, so it maps directly onto a SKOS concept scheme:
    concepts to skos:Concept, phrases to skos:altLabel. A shared vocabulary, such as a taxonomy
    from the ODI volunteering data standard, could load here instead (docs/decisions/12-data-and-deployment.md).
    """

    def __init__(self, data: dict):
        self.concepts: Dict[str, dict] = _strip_notes(data["concepts"])
        # What each concept describes: the work itself, how it is done, or who it is for.
        self.kinds: Dict[str, str] = {c: spec.get("kind", ACTIVITY) for c, spec in self.concepts.items()}
        unknown = {c: k for c, k in self.kinds.items() if k not in CONCEPT_KINDS}
        if unknown:
            raise ValueError(f"Unknown concept kind {unknown}; choose from {list(CONCEPT_KINDS)}")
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
        return self.find_affirmed(opp.involves + ". " + opp.title)

    def find_affirmed(self, text: str) -> Dict[str, List[str]]:
        """find(), keeping only words the text does not rule out: "a small group rather than
        individual participants" involves group work, not one to one support."""
        found: Dict[str, List[str]] = {}
        for clause in _clause_split(text):
            for concept, words in self.find(clause).items():
                kept = [w for w in words if phrase_polarity(clause, w)[0] == "wanted"]
                if kept:
                    found.setdefault(concept, []).extend(w for w in kept if w not in found.get(concept, []))
        return found

    def is_activity(self, concept: str) -> bool:
        """Part of the concept map, so it can link a volunteer to a role (any kind)."""
        return concept in self.concepts

    def names_the_work(self, concept: str) -> bool:
        """Describes what the work is (an activity), not how it is done or who it is for."""
        return self.kinds.get(concept) == ACTIVITY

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


def concept_kind(concept: str, cmap: Optional[ConceptMap] = None) -> str:
    """Activity, format or audience (data/concepts.json "kind")."""
    return (cmap or DEFAULT_MAP).kinds.get(concept, ACTIVITY)


def label(concept: str) -> str:
    """Human label for a concept from any loaded map (labels are not secret or map-specific)."""
    return DEFAULT_MAP.label(concept)
