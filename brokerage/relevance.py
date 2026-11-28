"""Stage 6: preference fit, evaluated after the hard checks (FR6).

For each stated preference: is it supported by this opportunity, not
supported, or contradicted by a conflicting signal? Activity preferences are
matched on shared concepts; delivery-mode preferences on the 'mode'
attribute. Fit is one dimension of a MatchEvaluation; it never changes a
check and never overrides a failed one (domain.match_level_of).
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .knowledge import DEFAULT_MAP, ConceptMap, label
from .domain import (NO_REL, STRONG_REL, WEAK_REL, Bridge, Conflict, Opportunity, Relevance,
                     VolunteerNeeds)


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
        said = (pref.evidence[0].quote if pref.evidence and pref.evidence[0].quote
                else f"({label(concept)}, set in the scenario controls)")
        if concept in cmap.mode_preferences:
            supported = opp.mode == cmap.mode_preferences[concept]["mode"]
            listing = opp.attr("mode").quote
        else:
            supported = concept in concepts
            listing = concepts[concept][0] if supported else ""
        if supported:
            bridges[concept] = Bridge(concept, said, listing)
            score += pref.weight / total
        else:
            missed.append(concept)
            clash = cmap.conflicts.get(concept)
            if clash and clash in concepts:
                conflicts.append(Conflict(concept, clash, concepts[clash][0]))
    level = STRONG_REL if prefs and not missed else WEAK_REL if bridges else NO_REL
    return Relevance(level, bridges, missed, conflicts, round(score, 2))
