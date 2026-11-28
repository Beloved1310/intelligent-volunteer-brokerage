"""Stage 4: find plausible opportunities even when the wording differs.

Both sides are mapped onto the same concepts (knowledge.CONCEPTS). A preference
is met when the opportunity carries the same concept, whatever words each side
used, and the Bridge records both sets of words so the link can be challenged.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from .knowledge import CONFLICTS
from .model import Bridge, Conflict, VolunteerProfile


def assess_relevance(concepts: Dict[str, List[str]], vol: VolunteerProfile
                     ) -> Tuple[Dict[str, Bridge], List[str], List[Conflict], float, str]:
    prefs = vol.preferences
    total = sum(p.weight for p in prefs.values()) or 1.0
    bridges: Dict[str, Bridge] = {}
    missed: List[str] = []
    conflicts: List[Conflict] = []
    score = 0.0
    for concept, pref in prefs.items():
        if concept in concepts:
            bridges[concept] = Bridge(concept, pref.evidence[0].quote, concepts[concept][0])
            score += pref.weight / total
        else:
            missed.append(concept)
            clash = CONFLICTS.get(concept)
            if clash and clash in concepts:
                conflicts.append(Conflict(concept, clash, concepts[clash][0]))
    fit = "strong" if prefs and not missed else "partial" if bridges else "none"
    return bridges, missed, conflicts, round(score, 2), fit
