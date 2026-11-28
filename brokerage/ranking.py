"""Stage 8: categorise and rank. Rules decide the category; a score orders within it.

Category = relevance x feasibility
  excluded               any hard check failed
  feasible_not_relevant  no stated preference met (listed, never recommended)
  strong_fit             every preference met, every hard check confirmed
  weaker_viable_fit      some preferences met, every hard check confirmed
  relevant_unconfirmed   some or all preferences met, at least one check UNKNOWN

Ranking policy decides how relevance and confirmation trade off:
  confirmed_first (default)  strong+confirmed, partial+confirmed,
                             strong+unconfirmed, partial+unconfirmed
  fit_first                  strong+confirmed, strong+unconfirmed,
                             partial+confirmed, partial+unconfirmed
Within a band: higher fit score, fewer conflicts, fewer unknowns, shorter
distance, then title.
"""
from __future__ import annotations

from typing import List, Tuple

from .model import (EXCLUDED, NOT_RELEVANT, STRONG, UNCONFIRMED, UNKNOWN, VIABLE, Assessment)

DEFAULT_POLICY = "confirmed_first"
POLICIES = {
    "confirmed_first": {("strong", "confirmed"): 1, ("partial", "confirmed"): 2,
                        ("strong", "unconfirmed"): 3, ("partial", "unconfirmed"): 4},
    "fit_first": {("strong", "confirmed"): 1, ("strong", "unconfirmed"): 2,
                  ("partial", "confirmed"): 3, ("partial", "unconfirmed"): 4},
}
MAX_RECOMMENDATIONS = 3


def categorise(fit: str, feasibility: str) -> str:
    if feasibility == "excluded":
        return EXCLUDED
    if fit == "none":
        return NOT_RELEVANT
    if feasibility == "confirmed":
        return STRONG if fit == "strong" else VIABLE
    return UNCONFIRMED


def band(fit: str, feasibility: str, policy: str):
    return POLICIES[policy].get((fit, feasibility))


def sort_key(a: Assessment) -> Tuple:
    opp = a.opportunity
    dist = 0 if opp.mode == "online" else (opp.distance_miles if opp.distance_miles is not None else 99)
    unknowns = sum(c.status == UNKNOWN for c in a.checks)
    return (a.band, -a.score, len(a.conflicts), unknowns, dist, opp.title)


def rank(assessments: List[Assessment]) -> List[Assessment]:
    ranked = sorted((a for a in assessments if a.band is not None), key=sort_key)
    for i, a in enumerate(ranked, 1):
        a.rank = i
    return ranked
