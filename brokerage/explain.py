"""Stages 10-12: evidence-based explanations and the inspectable trace.

Every sentence is assembled from three things only: check details, concept
bridges (quoting both sides' actual words) and record-backed attributes.
Nothing here states a fact the record or the volunteer's words do not contain;
derived listing attributes are described as derived.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .feasibility import miles
from .knowledge import is_activity, label, opportunity_concepts
from .model import (CATEGORY_LABELS, CONFIRMED, DAY_NAMES, DERIVED, EXCLUDED_FEAS,
                    FEASIBILITY_LABELS, FACT_FIELDS, INFERRED, STRONG, UNCONFIRMED, VIABLE,
                    Assessment, BrokerageResult, Opportunity, VolunteerProfile, to_jsonable)
from .ranking import POLICIES, TIE_BREAKS, sort_key

FIELD_LABELS = {"days": "Days available", "periods": "Times of day", "online": "Can volunteer online",
                "in_person": "Can volunteer in person", "max_distance_miles": "Travel limit"}


# ---- small helpers -------------------------------------------------------

def _value_text(field: str, value) -> str:
    if value is None:
        return "unknown"
    if field == "days":
        return ", ".join(DAY_NAMES[d] for d in value) or "none"
    if field == "periods":
        return ", ".join(value) or "none"
    if field == "max_distance_miles":
        return miles(value)
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def when_where(opp: Opportunity) -> str:
    """When and where, using only what the record says (derived mode is not asserted)."""
    when = (f"{DAY_NAMES.get(opp.day, opp.day)} {opp.period}" if opp.day and opp.period
            else "time not recorded")
    mode = opp.attr("mode")
    if mode.value == "online":
        return f"{when}, online"
    if opp.distance_miles is not None:
        place = f"{miles(opp.distance_miles)} away"
        return f"{when}, {place}" if mode.provenance == DERIVED else f"{when}, in person, {place}"
    if mode.value == "in_person":
        return f"{when}, in person (distance not recorded)"
    return f"{when} (online or in person not recorded)"


def _quoted_support(a: Assessment) -> str:
    parts = [f"\"{b.listing_says}\" ({label(b.concept)})" for b in a.bridges.values()]
    return " and ".join(parts)


# ---- FR8 / FR9: the headline ---------------------------------------------

def headline(a: Assessment) -> str:
    support = _quoted_support(a)
    where = when_where(a.opportunity)
    if a.category == STRONG:
        return f"Strong fit because the listing says {support}, and it takes place {where}."
    if a.category == VIABLE:
        lacking = " or ".join(label(m) for m in a.missed)
        return (f"Weaker but viable fit: the listing says {support}, but does not offer "
                f"{lacking}. It takes place {where}.")
    if a.category == UNCONFIRMED:
        first = a.unknowns[0]
        more = len(a.unknowns) - 1
        tail = f" ({more} more check{'s' if more > 1 else ''} below)" if more else ""
        return (f"Relevant match (the listing says {support}), but "
                f"{first.detail[0].lower() + first.detail[1:]} Coordinator should "
                f"{first.action[0].lower() + first.action[1:]}{tail}")
    return CATEGORY_LABELS[a.category]


# ---- volunteer view --------------------------------------------------------

_VOLUNTEER_HEADINGS = {STRONG: "A strong match for you", VIABLE: "A possible match",
                       UNCONFIRMED: "A possible match: we need to check something first"}


def volunteer_view(a: Assessment) -> Dict:
    why = []
    for b in a.bridges.values():
        if b.volunteer_said.lower() == b.listing_says.lower():
            why.append(f"You asked for {label(b.concept)} (\"{b.volunteer_said}\"), and the "
                       f"listing says the same.")
        else:
            why.append(f"You said \"{b.volunteer_said}\"; the listing says \"{b.listing_says}\". "
                       f"Both mean {label(b.concept)}.")
    if a.missed:
        why.append("It does not offer " + " or ".join(label(m) for m in a.missed) + ".")
    if a.unknowns:
        n = len(a.unknowns)
        why.append(f"Before you are referred, the coordinator will confirm {n} "
                   f"thing{'s' if n > 1 else ''}.")
    return {"heading": _VOLUNTEER_HEADINGS.get(a.category, ""), "title": a.opportunity.title,
            "when_where": when_where(a.opportunity), "why": why}


# ---- FR10: coordinator view ----------------------------------------------

def rank_reason(a: Assessment, below: Optional[Assessment], policy: str) -> str:
    if below is None:
        return "Nothing viable ranks below it."
    ka, kb = sort_key(a), sort_key(below)
    name = below.opportunity.title
    if ka[0] != kb[0]:
        return (f"Above {name}: {a.fit} fit + {FEASIBILITY_LABELS[a.feasibility].lower()} comes "
                f"before {below.fit} fit + {FEASIBILITY_LABELS[below.feasibility].lower()} under "
                f"the '{POLICIES[policy]['label']}' policy.")
    for i, (criterion, meaning) in enumerate(TIE_BREAKS, start=1):
        if ka[i] != kb[i]:
            extra = (f" ({a.score:.2f} vs {below.score:.2f})" if criterion == "fit score" else "")
            return f"Above {name} on {criterion}: {meaning}{extra}."
    return f"Level with {name}."


def coordinator_view(a: Assessment, below: Optional[Assessment], policy: str) -> Dict:
    conflicts = [f"The volunteer prefers {label(c.preferred)}, but the role involves "
                 f"{label(c.found)} (the listing says \"{c.listing_says}\")." for c in a.conflicts]
    actions = [c.action for c in a.unknowns if c.action]
    actions += [f"Discuss with the volunteer: the role involves {label(c.found)}, not "
                f"{label(c.preferred)}." for c in a.conflicts]
    verdict = ("Ready to refer" if a.feasibility == CONFIRMED and not a.conflicts
               else "Ready to refer after a conversation" if a.feasibility == CONFIRMED
               else "Check before referral" if a.feasibility != EXCLUDED_FEAS
               else "Do not refer")
    return {
        "status": FEASIBILITY_LABELS[a.feasibility],
        "category": CATEGORY_LABELS[a.category],
        "verdict": verdict,
        "headline": headline(a),
        "why_matched": [f"{label(b.concept)}: the volunteer said \"{b.volunteer_said}\", the "
                        f"listing says \"{b.listing_says}\"" for b in a.bridges.values()],
        "preferences_satisfied": [label(c) for c in a.bridges],
        "preferences_not_satisfied": [label(c) for c in a.missed],
        "constraints_checked": [{"check": c.name, "status": c.status, "detail": c.detail}
                                for c in a.checks],
        "uncertain": [c.detail for c in a.unknowns],
        "conflicts": conflicts,
        "assumptions": a.assumptions,
        "actions_before_referral": actions,
        "fit_score": a.score,
        "rank_reason": rank_reason(a, below, policy),
    }


# ---- FR2: interpretation view --------------------------------------------

def interpretation_view(vol: VolunteerProfile) -> Dict:
    def evid(f):
        return f.evidence[0].quote if f.evidence else ""

    hard = [{"field": k, "label": FIELD_LABELS[k], "value": vol.fact(k).value,
             "text": _value_text(k, vol.fact(k).value), "source": vol.fact(k).source,
             "quote": evid(vol.fact(k)), "note": vol.fact(k).note, "carried": vol.fact(k).carried}
            for k in FACT_FIELDS if vol.fact(k).known]
    for k, f in vol.credentials.items():
        hard.append({"field": f"credential.{k}", "label": label(k).capitalize(), "value": f.value,
                     "text": f.value.replace("_", " "), "source": f.source, "quote": evid(f),
                     "note": f.note, "carried": f.carried})
    for k, p in vol.avoid.items():
        hard.append({"field": f"avoid.{k}", "label": "Rules out", "value": True,
                     "text": label(k), "source": p.source, "quote": evid(p), "note": p.note,
                     "carried": p.carried})

    prefs = [{"field": f"preference.{k}", "label": label(k), "weight": p.weight,
              "source": p.source, "quote": evid(p), "note": p.note, "carried": p.carried}
             for k, p in vol.preferences.items()]

    unknown = [{"field": k, "label": FIELD_LABELS[k], "text": "Not stated"}
               for k in FACT_FIELDS if not vol.fact(k).known]
    unknown += [{"field": k, "label": FIELD_LABELS[k],
                 "text": vol.fact(k).note}
                for k in FACT_FIELDS if vol.fact(k).source == INFERRED]
    unknown += [{"field": f"credential.{k}", "label": label(k).capitalize(), "text": f.note}
                for k, f in vol.credentials.items() if f.value in ("unknown", "claimed")]
    if not any(is_activity(k) for k in vol.preferences):
        unknown.append({"field": "preferences", "label": "Activity",
                        "text": "The volunteer has not said what they would like to do."})
    return {"statements": vol.statements, "hard": hard, "preferences": prefs,
            "unknown": unknown, "not_understood": vol.unused}


# ---- FR3: the two-layer opportunity view -----------------------------------

def opportunity_view(opp: Opportunity) -> Dict:
    return {
        "id": opp.id, "title": opp.title, "record": opp.record,
        "attributes": [{"name": k, "value": to_jsonable(a.value), "provenance": a.provenance,
                        "quote": a.quote, "note": a.note} for k, a in opp.attributes.items()],
        "derived_concepts": [{"concept": c, "label": label(c), "phrases": ph,
                              "provenance": DERIVED} for c, ph in opportunity_concepts(opp).items()],
    }


# ---- FR12: the trace ------------------------------------------------------

def trace(result: BrokerageResult) -> Dict:
    a_all = result.assessments
    return {
        "statement": result.profile.statements,
        "interpreted": interpretation_view(result.profile),
        "candidates": [{"id": a.opportunity.id, "title": a.opportunity.title,
                        "candidate": a.candidate,
                        "shared": [label(c) for c in a.bridges if c in a.concepts],
                        "derived_concepts": {label(c): ph for c, ph in a.concepts.items()}}
                       for a in a_all],
        "hard_checks": [{"id": a.opportunity.id, "title": a.opportunity.title,
                         "checks": [{"check": c.name, "status": c.status, "detail": c.detail}
                                    for c in a.checks],
                         "feasibility": a.feasibility and FEASIBILITY_LABELS[a.feasibility]}
                        for a in a_all if a.candidate],
        "preference_fit": [{"id": a.opportunity.id, "title": a.opportunity.title, "fit": a.fit,
                            "score": a.score,
                            "supported": [label(c) for c in a.bridges],
                            "not_supported": [label(c) for c in a.missed],
                            "conflicts": [f"{label(c.preferred)} vs {label(c.found)}"
                                          for c in a.conflicts]}
                           for a in a_all if a.candidate],
        "uncertainty": [{"id": a.opportunity.id, "title": a.opportunity.title,
                         "unknown": [c.detail for c in a.unknowns],
                         "assumptions": a.assumptions}
                        for a in a_all if a.candidate and (a.unknowns or a.assumptions)],
        "ranking": {"policy": result.policy, "policy_label": POLICIES[result.policy]["label"],
                    "policy_description": POLICIES[result.policy]["description"],
                    "tie_breaks": [f"{c}: {m}" for c, m in TIE_BREAKS],
                    "order": [{"rank": a.rank, "id": a.opportunity.id, "title": a.opportunity.title,
                               "category": CATEGORY_LABELS[a.category], "score": a.score}
                              for a in result.ranked]},
        "recommendation": [a.opportunity.id for a in result.recommended],
    }


# ---- everything, for the interface ---------------------------------------

def present(result: BrokerageResult) -> Dict:
    ranked = result.ranked

    def rec(a: Assessment) -> Dict:
        below = ranked[a.rank] if a.rank < len(ranked) else None
        return {"id": a.opportunity.id, "rank": a.rank, "category": a.category,
                "status": FEASIBILITY_LABELS[a.feasibility],
                "headline": headline(a),
                "volunteer": volunteer_view(a),
                "coordinator": coordinator_view(a, below, result.policy)}

    return {
        "policy": result.policy,
        "interpretation": interpretation_view(result.profile),
        "recommended": [rec(a) for a in result.recommended],
        "also_viable": [rec(a) for a in result.also_viable],
        "excluded": [{"id": a.opportunity.id, "title": a.opportunity.title,
                      "status": FEASIBILITY_LABELS[EXCLUDED_FEAS],
                      "reason": " ".join(c.detail for c in a.failures),
                      "would_have_matched": [label(c) for c in a.bridges]}
                     for a in result.excluded],
        "not_candidates": [{"id": a.opportunity.id, "title": a.opportunity.title,
                            "about": [label(c) for c in a.concepts]}
                           for a in result.not_candidates],
        "trace": trace(result),
    }
