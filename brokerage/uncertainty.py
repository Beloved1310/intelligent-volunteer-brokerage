"""Stage: uncertainty assessment. What could the system not establish?

Two kinds of uncertainty are collected for each candidate, from the feasibility
checks and the evidence layers. Nothing here changes a check or a fit; it only
makes the gaps visible and actionable (NFR3, FR9).

  missing_fact  A hard check came out UNKNOWN: a fact is missing from the
                listing or from the volunteer's needs, or a credential is
                unverified. Blocks referral until a coordinator resolves it.
  assumption    A check PASSED, but it relied on something nobody stated:
                an inferred volunteer need ("in person", from a travel limit)
                or a derived listing attribute ("in person", from "1 mile").
                It doesn't block referral, but the coordinator should know.
"""
from __future__ import annotations

from typing import List

from .domain import (CORRECTED, DERIVED, INFERRED, PASS, Feasibility, Opportunity, Uncertainty,
                     VolunteerNeeds)


def _side(check_uses) -> str:
    return "volunteer" if any(u.startswith("credential.") for u in check_uses) else "listing"


def assess_uncertainty(opp: Opportunity, feas: Feasibility, vol: VolunteerNeeds) -> List[Uncertainty]:
    out: List[Uncertainty] = []
    for c in feas.unknowns:
        volunteer_gap = any(not vol.requirement(u).known for u in c.uses if "." not in u)
        side = "volunteer" if volunteer_gap else _side(c.uses)
        out.append(Uncertainty("missing_fact", c.name, side, c.detail, c.action, True, c.confirm))
    seen = set()
    for c in feas.checks:
        if c.status != PASS:
            continue
        for u in c.uses:
            f = vol.requirement(u) if "." not in u else None
            if f and f.source in (INFERRED, CORRECTED) and ("v", u) not in seen:
                seen.add(("v", u))
                how = (f"inferred from \"{f.evidence[0].quote}\"" if f.source == INFERRED
                       else "set in the scenario controls")
                out.append(Uncertainty("assumption", u, "volunteer",
                                       f"Volunteer side: '{u}' = {f.value} was {how}, not stated.",
                                       "Confirm with the volunteer.", False))
        for name in c.opp_uses:
            a = opp.attr(name)
            if a.provenance == DERIVED and ("o", name) not in seen:
                seen.add(("o", name))
                out.append(Uncertainty("assumption", name, "listing",
                                       f"Listing side: '{name}' = {a.value} is derived, not stated "
                                       f"in the record. {a.note}",
                                       "Confirm with the provider if it matters.", False))
    return out
