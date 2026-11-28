"""Stage 6: preference fit, evaluated after the hard checks (FR6).

For each stated preference: is it supported by this opportunity, not
supported, or contradicted by a conflicting signal? Activity preferences are
matched on shared concepts; delivery-mode preferences on the 'mode'
attribute. Fit never overrides a failed hard check: categorisation in
ranking.py looks at feasibility first.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .knowledge import DEFAULT_MAP, ConceptMap
from .model import Bridge, Conflict, Opportunity, VolunteerProfile


def assess_relevance(opp: Opportunity, concepts: Dict[str, List[str]], vol: VolunteerProfile,
                     cmap: Optional[ConceptMap] = None
                     ) -> Tuple[Dict[str, Bridge], List[str], List[Conflict], float, str]:
    cmap = cmap or DEFAULT_MAP
    prefs = vol.preferences
    total = sum(p.weight for p in prefs.values()) or 1.0
    bridges: Dict[str, Bridge] = {}
    missed: List[str] = []
    conflicts: List[Conflict] = []
    score = 0.0
    for concept, pref in prefs.items():
        said = pref.evidence[0].quote if pref.evidence else concept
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
    fit = "strong" if prefs and not missed else "partial" if bridges else "none"
    return bridges, missed, conflicts, round(score, 2), fit
