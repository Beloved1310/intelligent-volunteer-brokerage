"""Ranking layer: categorise candidates, then order them under an explicit policy (FR7).

The policy itself is data (data/ranking_policy.json, NFR8): which (fit,
feasibility) bands exist and in what order, which tie-breaks apply and in what
order, and how many recommendations to return. This module only knows how to
compute each named tie-break criterion.

Category = feasibility first, then evidence of fit:
  not_candidate              retrieval did not propose it
  excluded                   a hard check FAILED (fit cannot rescue it)
  proposed_without_evidence  proposed, feasible or not, but no preference is supported
                             (a retriever's say-so is not a reason; never recommended)
  strong_fit                 every preference supported, every hard check PASS
  weaker_viable_fit          some preferences supported, every hard check PASS
  relevant_needs_checking    some or all supported, at least one check UNKNOWN
"""
from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Tuple

from .knowledge import DATA
from .model import (CONFIRMED, EXCLUDED, EXCLUDED_FEAS, NOT_CANDIDATE, STRONG, UNCONFIRMED,
                    UNKNOWN, UNSUPPORTED, VIABLE, Assessment)

DEFAULT_POLICY_FILE = DATA / "ranking_policy.json"


def _distance(a: Assessment) -> float:
    o = a.opportunity
    if o.mode == "online":
        return 0.0
    return o.distance_miles if o.distance_miles is not None else 99.0


# name -> (label, meaning, key). Smaller keys rank higher.
CRITERIA: Dict[str, Tuple[str, str, Callable[[Assessment], Any]]] = {
    "fit_score": ("fit score", "higher weighted share of the volunteer's preferences supported",
                  lambda a: -a.score),
    "conflicts": ("conflicts", "fewer conflicting signals", lambda a: len(a.conflicts)),
    "checks_needed": ("checks needed", "fewer facts left to confirm",
                      lambda a: sum(c.status == UNKNOWN for c in a.checks)),
    "assumptions": ("assumptions", "fewer inferred or derived facts relied on",
                    lambda a: len(a.assumptions)),
    "supporting_evidence": ("supporting evidence", "more listing phrases supporting the match",
                            lambda a: -sum(len(a.concepts.get(c, [])) for c in a.bridges)),
    "distance": ("distance", "closer (online counts as 0)", _distance),
    "title": ("title", "alphabetical, so the order is always deterministic",
              lambda a: a.opportunity.title),
}


def load_policy(path=DEFAULT_POLICY_FILE) -> Dict[str, Any]:
    """Load and validate the ranking policy file. Fails loudly on an unknown criterion."""
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    unknown = [c for c in cfg["tie_breaks"] if c not in CRITERIA]
    if unknown:
        raise ValueError(f"Unknown tie-break criteria in {path}: {unknown}")
    policies = {}
    for name, p in cfg["policies"].items():
        policies[name] = {"label": p["label"], "description": p["description"],
                          "bands": {(fit, feas): i for i, (fit, feas)
                                    in enumerate(p["band_order"], start=1)}}
    if cfg["default"] not in policies:
        raise ValueError(f"Default policy {cfg['default']!r} is not defined in {path}")
    return {"policies": policies, "default": cfg["default"], "tie_breaks": cfg["tie_breaks"],
            "max": int(cfg["max_recommendations"])}


_CFG = load_policy()
POLICIES: Dict[str, Dict[str, Any]] = _CFG["policies"]
DEFAULT_POLICY: str = _CFG["default"]
MAX_RECOMMENDATIONS: int = _CFG["max"]
TIE_BREAK_ORDER: List[str] = _CFG["tie_breaks"]
TIE_BREAKS = [(CRITERIA[c][0], CRITERIA[c][1]) for c in TIE_BREAK_ORDER]   # for explanations


def categorise(candidate: bool, fit: str, feasibility) -> str:
    if not candidate:
        return NOT_CANDIDATE
    if feasibility == EXCLUDED_FEAS:
        return EXCLUDED
    if fit == "none":
        return UNSUPPORTED
    if feasibility == CONFIRMED:
        return STRONG if fit == "strong" else VIABLE
    return UNCONFIRMED


def band(fit: str, feasibility, policy: str):
    return POLICIES[policy]["bands"].get((fit, feasibility))


def sort_key(a: Assessment) -> Tuple:
    return (a.band, *(CRITERIA[c][2](a) for c in TIE_BREAK_ORDER))


def rank(assessments: List[Assessment]) -> List[Assessment]:
    ranked = sorted((a for a in assessments if a.band is not None), key=sort_key)
    for i, a in enumerate(ranked, 1):
        a.rank = i
    return ranked
