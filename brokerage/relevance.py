"""Measure preference fit separately from feasibility."""
from __future__ import annotations

from typing import Dict, List, Optional

from .concepts import DEFAULT_MAP, ConceptMap
from .domain import (CASE_FILE, FORMAT_ONLY_REL, NO_REL, STRONG_REL, WEAK_REL, Bridge, Conflict, Opportunity,
                     Relevance, VolunteerNeeds)


def assess_relevance(opp: Opportunity, concepts: Dict[str, List[str]], vol: VolunteerNeeds,
                     cmap: Optional[ConceptMap] = None) -> Relevance:
    """Stage: preference fit. Knows nothing about feasibility or ranking."""
    cmap = cmap or DEFAULT_MAP
    prefs = vol.preferences
    total = sum(p.weight for p in prefs.values()) or 1.0
    bridges: Dict[str, Bridge] = {}
    missed: List[str] = []
    conflicts: List[Conflict] = []
    score = 0.0
    for concept, pref in prefs.items():
        said = pref.evidence[0].quote if pref.evidence else ""
        said_by = pref.evidence[0].origin if pref.evidence else CASE_FILE
        if concept in cmap.mode_preferences:
            supported = opp.mode == cmap.mode_preferences[concept]["mode"]
            listing = opp.attr("mode").quote
        else:
            supported = concept in concepts
            listing = concepts[concept][0] if supported else ""
        if supported:
            bridges[concept] = Bridge(concept, said, listing, said_by)
            score += pref.weight / total
        else:
            missed.append(concept)
            clash = cmap.conflicts.get(concept)
            if clash and clash in concepts:
                conflicts.append(Conflict(concept, clash, concepts[clash][0]))
    level = STRONG_REL if prefs and not missed else WEAK_REL if bridges else NO_REL
    # The minimum bar for a recommendation: if the volunteer asked for an activity, a role must
    # match at least one. Format or audience alone ("one to one", "adults") matches how, not what.
    asked_for_work = any(cmap.names_the_work(c) for c in prefs)
    if bridges and asked_for_work and not any(cmap.names_the_work(c) for c in bridges):
        level = FORMAT_ONLY_REL
    return Relevance(level, bridges, missed, conflicts, round(score, 2))
