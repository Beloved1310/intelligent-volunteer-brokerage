"""Stages 10-11: evidence-based explanations for the volunteer and the coordinator.

Every sentence is assembled from the checks, the concept bridges and the
profile's evidence. Nothing here states a fact the record or the volunteer's
words do not contain.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .feasibility import miles
from .knowledge import label
from .model import (CATEGORY_LABELS, CORRECTED, DAY_NAMES, INFERRED, PASS, Assessment,
                    BrokerageResult, VolunteerProfile, to_jsonable)
from .ranking import sort_key


def when_where(a: Assessment) -> str:
    o = a.opportunity
    when = f"{DAY_NAMES.get(o.day, o.day)} {o.period}" if o.day and o.period else "Time not recorded"
    if o.mode == "online":
        return f"{when}, online"
    if o.distance_miles is None:
        return f"{when}, in person (distance not recorded)"
    return f"{when}, in person, {miles(o.distance_miles)} away"


def bridge_sentence(b, who: str = "you") -> str:
    if b.volunteer_said == b.listing_says:
        return f"{label(b.concept)}: {who} said \"{b.volunteer_said}\" and so does the listing"
    return (f"{label(b.concept)}: {who} said \"{b.volunteer_said}\", the listing says "
            f"\"{b.listing_says}\"")


def volunteer_view(a: Assessment) -> Dict:
    lines = [bridge_sentence(b) + "." for b in a.bridges.values()]
    if a.missed:
        lines.append("It does not offer " + " or ".join(label(m) for m in a.missed) + ".")
    pending = len(a.unknowns)
    if pending:
        lines.append(f"Before you are referred, the coordinator needs to confirm "
                     f"{pending} thing{'s' if pending > 1 else ''}.")
    return {"title": a.opportunity.title, "when_where": when_where(a), "why": lines}


def _assumptions(a: Assessment, vol: VolunteerProfile) -> List[str]:
    """Passed checks that rest on an inferred or edited fact, not the volunteer's own words."""
    out = []
    for c in a.checks:
        if c.status != PASS:
            continue
        for field in c.uses:
            f = vol.fact(field) if "." not in field else None
            if f and f.source in (INFERRED, CORRECTED):
                quote = f.evidence[0].quote if f.evidence else ""
                out.append(f"{c.name} relies on '{field}' being {f.value}, which was {f.source}"
                           + (f" from \"{quote}\"" if quote and f.source == INFERRED else "") + ".")
    return sorted(set(out))


def rank_reason(a: Assessment, below: Optional[Assessment], policy: str) -> str:
    if below is None:
        return "Nothing ranks below it."
    ka, kb = sort_key(a), sort_key(below)
    name = below.opportunity.title
    if ka[0] != kb[0]:
        return (f"Ranked above {name} because {a.fit} fit + {a.feasibility} comes before "
                f"{below.fit} fit + {below.feasibility} under the {policy} policy.")
    if ka[1] != kb[1]:
        return (f"Ranked above {name} because it meets more of the weighted preferences "
                f"(fit score {a.score:.2f} vs {below.score:.2f}).")
    if ka[2] != kb[2]:
        return f"Ranked above {name} because it has fewer conflicting signals."
    if ka[3] != kb[3]:
        return f"Ranked above {name} because it has fewer facts left to confirm."
    if ka[4] != kb[4]:
        return f"Ranked above {name} because it is closer."
    return f"Tied with {name}; order broken alphabetically."


def coordinator_view(a: Assessment, vol: VolunteerProfile, below: Optional[Assessment],
                     policy: str) -> Dict:
    conflicts = [f"Volunteer prefers {label(c.preferred)}, but the role involves "
                 f"{label(c.found)} (\"{c.listing_says}\")." for c in a.conflicts]
    return {
        "decision": CATEGORY_LABELS[a.category],
        "fit": a.fit, "fit_score": a.score, "feasibility": a.feasibility,
        "why_recommended": [bridge_sentence(b, "the volunteer") for b in a.bridges.values()],
        "confirmed": [c.detail for c in a.checks if c.status == PASS],
        "to_check": [c.detail for c in a.unknowns],
        "conflicts": conflicts,
        "assumptions": _assumptions(a, vol),
        "rank_reason": rank_reason(a, below, policy),
    }


def exclusion_reason(a: Assessment) -> str:
    return " ".join(c.detail for c in a.failures)


def not_relevant_reason(a: Assessment, vol: VolunteerProfile) -> str:
    if not vol.preferences:
        return "Feasible, but the volunteer has not said what kind of activity they want."
    return ("Feasible, but meets none of the stated preferences ("
            + ", ".join(label(m) for m in a.missed) + "). A coordinator could still offer it.")


def present(result: BrokerageResult) -> Dict:
    """The full, inspectable output of one brokerage run, ready for an interface."""
    vol = result.profile
    ranked = result.recommended + result.also_viable

    def rec(a: Assessment) -> Dict:
        below = ranked[a.rank] if a.rank < len(ranked) else None
        return {"id": a.opportunity.id, "rank": a.rank, "category": a.category,
                "volunteer": volunteer_view(a),
                "coordinator": coordinator_view(a, vol, below, result.policy)}

    return {
        "policy": result.policy,
        "interpretation": to_jsonable(vol),
        "recommended": [rec(a) for a in result.recommended],
        "also_viable": [rec(a) for a in result.also_viable],
        "not_relevant": [{"id": a.opportunity.id, "title": a.opportunity.title,
                          "reason": not_relevant_reason(a, vol)} for a in result.not_relevant],
        "excluded": [{"id": a.opportunity.id, "title": a.opportunity.title,
                      "reason": exclusion_reason(a)} for a in result.excluded],
        "trace": [to_jsonable(a) for a in result.assessments],
    }
