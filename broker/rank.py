"""Tiering and ranking. Rules decide feasibility; a score decides order within a tier.

Feasibility (from filters.py)
  confirmed   every hard check passed
  unconfirmed no check failed, but at least one is unknown
  excluded    at least one check failed

Fit (from preferences only)
  strong   every stated preference is met
  partial  at least one is met
  none     no stated preference is met -> never recommended, but listed

Tiers, default policy "confirmed_first":
  1 strong + confirmed     2 partial + confirmed
  3 strong + unconfirmed   4 partial + unconfirmed
Policy "fit_first" swaps tiers 2 and 3, so a strong but unconfirmed role
outranks a confirmed partial one. This is the main trade-off in the design.
"""
from dataclasses import dataclass, field

from . import concepts as C
from .filters import FAIL, UNKNOWN, run_checks

POLICIES = {
    "confirmed_first": {("strong", "confirmed"): 1, ("partial", "confirmed"): 2,
                        ("strong", "unconfirmed"): 3, ("partial", "unconfirmed"): 4},
    "fit_first": {("strong", "confirmed"): 1, ("strong", "unconfirmed"): 2,
                  ("partial", "confirmed"): 3, ("partial", "unconfirmed"): 4},
}
MAX_RESULTS = 3


@dataclass
class Evaluation:
    opp: dict
    checks: list
    feasibility: str
    concepts: dict
    matched: dict = field(default_factory=dict)   # preference -> evidence phrases
    missed: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)
    score: float = 0.0
    fit: str = "none"
    tier: int = None

    @property
    def tier_label(self):
        if self.tier:
            # label by meaning, not by position, so it reads correctly under either policy
            return {"strong": "Strong fit", "partial": "Partial fit"}[self.fit] + \
                   (", confirmed" if self.feasibility == "confirmed" else ", needs a check")
        return None


def evaluate(opp, vol, policy="confirmed_first"):
    checks = run_checks(opp, vol)
    statuses = {c.status for c in checks}
    feasibility = ("excluded" if FAIL in statuses
                   else "unconfirmed" if UNKNOWN in statuses else "confirmed")

    found = C.opportunity_concepts(opp)
    ev = Evaluation(opp, checks, feasibility, found)

    prefs = {k: v for k, v in vol.get("preferences", {}).items() if not k.startswith("_")}
    total = sum(prefs.values()) or 1.0
    for pref, weight in prefs.items():
        if pref in found:
            ev.matched[pref] = found[pref]
            ev.score += weight / total
        else:
            ev.missed.append(pref)
            clash = C.CONFLICTS.get(pref)
            if clash and clash in found:
                ev.conflicts.append((pref, clash, found[clash]))

    ev.score = round(ev.score, 2)
    ev.fit = "strong" if prefs and not ev.missed else "partial" if ev.matched else "none"
    if feasibility != "excluded" and ev.fit != "none":
        ev.tier = POLICIES[policy][(ev.fit, feasibility)]
    return ev


def _sort_key(ev):
    unknowns = sum(c.status == UNKNOWN for c in ev.checks)
    dist = ev.opp["structured"].get("distance_miles")
    dist = 0 if ev.opp["structured"].get("mode") == "online" else (dist if dist is not None else 99)
    return (ev.tier, -ev.score, len(ev.conflicts), unknowns, dist, ev.opp["title"])


def shortlist(vol, opportunities, policy="confirmed_first"):
    evals = [evaluate(o, vol, policy) for o in opportunities]
    ranked = sorted([e for e in evals if e.tier], key=_sort_key)
    return {
        "recommended": ranked[:MAX_RESULTS],
        "also_viable": ranked[MAX_RESULTS:],
        "feasible_no_fit": [e for e in evals if e.feasibility != "excluded" and e.fit == "none"],
        "excluded": [e for e in evals if e.feasibility == "excluded"],
        "all": evals,
    }
