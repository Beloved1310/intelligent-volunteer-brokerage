"""Collect unknown facts and assumptions from feasibility checks."""
from __future__ import annotations

from typing import List

from .domain import (ASSUMPTION, CORRECTED, CREDENTIAL_PREFIX, DERIVED, INFERRED, MISSING_FACT, PASS,
                     SIDE_LISTING as LISTING, SIDE_VOLUNTEER as VOLUNTEER, ConstraintCheck,
                     Feasibility, Opportunity, Uncertainty, VolunteerNeeds, is_requirement_field)
from .wording import FIELD_LABELS, value_text


def _who_resolves(c: ConstraintCheck, vol: VolunteerNeeds) -> str:
    """The volunteer, if the gap is in what they said or a credential they hold; else the listing."""
    volunteer_gap = any(not vol.requirement(u).known for u in c.uses if is_requirement_field(u))
    holds_credential = any(u.startswith(CREDENTIAL_PREFIX) for u in c.uses)
    return VOLUNTEER if volunteer_gap or holds_credential else LISTING


def assess_uncertainty(opp: Opportunity, feas: Feasibility, vol: VolunteerNeeds) -> List[Uncertainty]:
    out = [Uncertainty(MISSING_FACT, c.name, _who_resolves(c, vol), c.detail, c.action, True, c.confirm)
           for c in feas.unknowns]
    seen_needs, seen_attrs = set(), set()
    for c in feas.checks:
        if c.status != PASS:
            continue
        for u in c.uses:
            f = vol.requirement(u) if is_requirement_field(u) else None
            if f and f.source in (INFERRED, CORRECTED) and u not in seen_needs:
                seen_needs.add(u)
                how = (f"inferred from \"{f.evidence[0].quote}\"" if f.source == INFERRED
                       else "set in the scenario controls")
                out.append(Uncertainty(ASSUMPTION, u, VOLUNTEER,
                                       f"Volunteer: {FIELD_LABELS.get(u, u).lower()} ({value_text(u, f.value)}) "
                                       f"was {how}, not said.",
                                       "Confirm with the volunteer.", False))
        for name in c.opp_uses:
            a = opp.attr(name)
            if a.provenance == DERIVED and name not in seen_attrs:
                seen_attrs.add(name)
                out.append(Uncertainty(ASSUMPTION, name, LISTING,
                                       f"Listing: {a.note or f'{name} is assumed, not stated.'}",
                                       "Confirm with the provider if it matters.", False))
    return out
