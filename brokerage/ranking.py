"""Order viable matches by policy without changing fit or feasibility."""
from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional, Tuple

from .domain import MatchEvaluation, RankingDecision
from .vocabulary import NOT_RELEVANT, RELEVANT_INFEASIBLE, UNKNOWN
from .wording import FEASIBILITY_LABELS
from .paths import DATA

DEFAULT_POLICY_FILE = DATA / "ranking_policy.json"


# name -> (label, meaning, key). Smaller keys rank higher.
CRITERIA: Dict[str, Tuple[str, str, Callable[[MatchEvaluation], Any]]] = {
    "fit_score": ("fit score", "higher weighted share of the volunteer's preferences supported",
                  lambda e: -e.score),
    "conflicts": ("conflicts", "fewer conflicting signals", lambda e: len(e.conflicts)),
    "checks_needed": ("checks needed", "fewer facts left to confirm",
                      lambda e: sum(c.status == UNKNOWN for c in e.checks)),
    "assumptions": ("assumptions", "fewer inferred or derived facts relied on",
                    lambda e: len(e.assumptions)),
    "supporting_evidence": ("supporting evidence", "more listing phrases supporting the match",
                            lambda e: -sum(len(e.concepts.get(c, [])) for c in e.bridges)),
    "title": ("title", "alphabetical, so the order is always deterministic",
              lambda e: e.opportunity.title),
}


def load_policy(path=DEFAULT_POLICY_FILE) -> Dict[str, Any]:
    """Load and validate the ranking policy file. Fails loudly on an unknown criterion."""
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    unknown = [c for c in cfg["tie_breaks"] if c not in CRITERIA]
    if unknown:
        raise ValueError(f"Unknown tie-break criteria in {path}: {unknown}")
    policies = {name: {"label": p["label"], "description": p["description"],
                       "bands": {(rel, feas): i for i, (rel, feas)
                                 in enumerate(p["band_order"], start=1)}}
                for name, p in cfg["policies"].items()}
    if cfg["default"] not in policies:
        raise ValueError(f"Default policy {cfg['default']!r} is not defined in {path}")
    return {"policies": policies, "default": cfg["default"], "tie_breaks": cfg["tie_breaks"],
            "max": int(cfg["max_recommendations"])}


_CFG = load_policy()
POLICIES: Dict[str, Dict[str, Any]] = _CFG["policies"]
DEFAULT_POLICY: str = _CFG["default"]
MAX_RECOMMENDATIONS: int = _CFG["max"]
TIE_BREAK_ORDER: List[str] = _CFG["tie_breaks"]
TIE_BREAKS = [(CRITERIA[c][0], CRITERIA[c][1]) for c in TIE_BREAK_ORDER]


def band(e: MatchEvaluation, policy: str) -> Optional[int]:
    if e.match_level in (NOT_RELEVANT, RELEVANT_INFEASIBLE):
        return None
    return POLICIES[policy]["bands"].get((e.relevance.level, e.feasibility.status))


def _key(e: MatchEvaluation, b: int) -> Tuple:
    return (b, *(CRITERIA[c][2](e) for c in TIE_BREAK_ORDER))


def _reason(a: MatchEvaluation, ka: Tuple, below: Optional[MatchEvaluation], kb: Optional[Tuple],
            policy: str) -> str:
    if below is None or kb is None:
        return "Nothing viable ranks below it."
    name = below.opportunity.title
    if ka[0] != kb[0]:
        return (f"Above {name}: {a.relevance.level} relevance + "
                f"{FEASIBILITY_LABELS[a.feasibility.status].lower()} comes before "
                f"{below.relevance.level} relevance + "
                f"{FEASIBILITY_LABELS[below.feasibility.status].lower()} under the "
                f"'{POLICIES[policy]['label']}' policy.")
    for i, (criterion, meaning) in enumerate(TIE_BREAKS, start=1):
        if ka[i] != kb[i]:
            extra = f" ({a.score:.2f} vs {below.score:.2f})" if criterion == "fit score" else ""
            return f"Above {name} on {criterion}: {meaning}{extra}."
    return f"Level with {name}."


def check_policy(policy: str) -> str:
    """Return the policy name, or fail with the choices if it is not one."""
    if policy not in POLICIES:
        raise ValueError(f"Unknown ranking policy {policy!r}; choose from {list(POLICIES)}")
    return policy


def _ordered(evaluations: List[MatchEvaluation], policy: str) -> List[Tuple[MatchEvaluation, Tuple]]:
    keyed = [(e, _key(e, b)) for e in evaluations for b in [band(e, policy)] if b is not None]
    return sorted(keyed, key=lambda x: x[1])


def order(evaluations: List[MatchEvaluation], policy: str) -> List[MatchEvaluation]:
    """Viable evaluations in the order `policy` puts them. Changes nothing."""
    check_policy(policy)
    return [e for e, _ in _ordered(evaluations, policy)]


def rank(evaluations: List[MatchEvaluation], policy: str) -> List[MatchEvaluation]:
    """Return viable evaluations in order, each with its RankingDecision filled in."""
    check_policy(policy)
    keyed = _ordered(evaluations, policy)
    for i, (e, k) in enumerate(keyed):
        below, kb = keyed[i + 1] if i + 1 < len(keyed) else (None, None)
        e.ranking = RankingDecision(policy, k[0], i + 1, _reason(e, k, below, kb, policy))
    return [e for e, _ in keyed]
