"""Stages 7-9: categorise and rank with an explicit policy (FR7).

Category = feasibility first, then fit:
  excluded                  any hard check FAILED (fit cannot rescue it)
  strong_fit                every preference supported, every hard check PASS
  weaker_viable_fit         some preferences supported, every hard check PASS
  relevant_needs_checking   some or all supported, at least one check UNKNOWN
  not_candidate             retrieval did not put it forward

Ranking policy: the order of the four (fit, feasibility) bands, then the same
tie-break criteria for every policy. At most three are recommended; the
system never pads the list to reach three.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .model import (CONFIRMED, EXCLUDED, EXCLUDED_FEAS, NEEDS_CHECKING, NOT_CANDIDATE, STRONG,
                    UNCONFIRMED, UNKNOWN, VIABLE, Assessment)

DEFAULT_POLICY = "confirmed_first"
POLICIES: Dict[str, Dict[str, Any]] = {
    "confirmed_first": {
        "label": "Confirmed first",
        "description": "A role the system can fully confirm outranks a stronger fit that still "
                       "needs checking. Safer for referral.",
        "bands": {("strong", CONFIRMED): 1, ("partial", CONFIRMED): 2,
                  ("strong", NEEDS_CHECKING): 3, ("partial", NEEDS_CHECKING): 4},
    },
    "fit_first": {
        "label": "Fit first",
        "description": "A role that meets every preference outranks a confirmed partial fit, "
                       "even if a coordinator must check something first.",
        "bands": {("strong", CONFIRMED): 1, ("strong", NEEDS_CHECKING): 2,
                  ("partial", CONFIRMED): 3, ("partial", NEEDS_CHECKING): 4},
    },
}

# Applied in this order within a band, for every policy.
TIE_BREAKS = [
    ("fit score", "higher weighted share of the volunteer's preferences supported"),
    ("conflicts", "fewer conflicting signals"),
    ("checks needed", "fewer facts left to confirm"),
    ("assumptions", "fewer inferred or derived facts relied on"),
    ("supporting evidence", "more listing phrases supporting the match"),
    ("distance", "closer (online counts as 0)"),
    ("title", "alphabetical, so the order is always deterministic"),
]
MAX_RECOMMENDATIONS = 3


def categorise(candidate: bool, fit: str, feasibility) -> str:
    if not candidate:
        return NOT_CANDIDATE
    if feasibility == EXCLUDED_FEAS:
        return EXCLUDED
    if feasibility == CONFIRMED:
        return STRONG if fit == "strong" else VIABLE
    return UNCONFIRMED


def band(fit: str, feasibility, policy: str):
    return POLICIES[policy]["bands"].get((fit, feasibility))


def sort_key(a: Assessment) -> Tuple:
    opp = a.opportunity
    if opp.mode == "online":
        dist = 0.0
    else:
        dist = opp.distance_miles if opp.distance_miles is not None else 99.0
    unknowns = sum(c.status == UNKNOWN for c in a.checks)
    evidence = sum(len(a.concepts.get(c, [])) for c in a.bridges)
    return (a.band, -a.score, len(a.conflicts), unknowns, len(a.assumptions), -evidence, dist,
            opp.title)


def rank(assessments: List[Assessment]) -> List[Assessment]:
    ranked = sorted((a for a in assessments if a.band is not None), key=sort_key)
    for i, a in enumerate(ranked, 1):
        a.rank = i
    return ranked
