"""Explanation layer: evidence-based reasons, for three audiences.

Every sentence is assembled from three things only: check details, concept
bridges (quoting both sides' actual words) and record-backed attributes.
Nothing here states a fact the record or the volunteer's words do not contain;
derived listing attributes are described as derived (NFR1, NFR2).

present(result, audience) returns only what that audience needs (NFR12, NFR13):
  volunteer    ordinary language: what we understood, what we're unsure of,
               suggestions and next steps. No concepts, weights, scores, ids or fields.
  coordinator  decision support: needs (without the raw statement), every check,
               uncertainty, actions before referral. The coordinator decides.
  panel        everything, including the stage-by-stage trace, for inspection.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .knowledge import is_activity, label, opportunity_concepts
from .model import (CATEGORY_LABELS, CONFIRMED, CORRECTED, DAY_NAMES, DERIVED, EXCLUDED_FEAS,
                    FACT_FIELDS, FAIL, FEASIBILITY_LABELS, INFERRED, STRONG, UNCONFIRMED,
                    UNKNOWN, VERIFIED, VIABLE, WEEK, Assessment, BrokerageResult, Opportunity,
                    VolunteerProfile, evidence_kind, format_miles, to_jsonable)
from .ranking import POLICIES, TIE_BREAKS, sort_key

AUDIENCES = ("volunteer", "coordinator", "panel")
FIELD_LABELS = {"days": "Days available", "periods": "Times of day", "online": "Can volunteer online",
                "in_person": "Can volunteer in person", "max_distance_miles": "Travel limit"}
DECISION_NOTE = ("This is decision support. The coordinator decides whether to refer, after "
                 "completing the actions listed.")
NEEDS_CONFIRMATION = "Needs confirmation"


# ---- small helpers -------------------------------------------------------

def _value_text(field: str, value) -> str:
    if value is None:
        return "unknown"
    if field == "days":
        return ", ".join(DAY_NAMES[d] for d in value) or "none"
    if field == "periods":
        return ", ".join(value) or "none"
    if field == "max_distance_miles":
        return format_miles(value)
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
        place = f"{format_miles(opp.distance_miles)} away"
        return f"{when}, {place}" if mode.provenance == DERIVED else f"{when}, in person, {place}"
    if mode.value == "in_person":
        return f"{when}, in person (distance not recorded)"
    return f"{when} (online or in person not recorded)"


def _quoted_support(a: Assessment) -> str:
    return " and ".join(f"\"{b.listing_says}\" ({label(b.concept)})" for b in a.bridges.values())


def _lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]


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
        return (f"Relevant match (the listing says {support}), but {_lower_first(first.detail)} "
                f"Coordinator should {_lower_first(first.action)}{tail}")
    return CATEGORY_LABELS[a.category]


# ---- NFR1: the score is never shown without its parts ----------------------

def score_breakdown(a: Assessment, vol: VolunteerProfile) -> Dict:
    total = sum(p.weight for p in vol.preferences.values()) or 1.0
    parts = [{"preference": label(c), "weight": p.weight, "supported": c in a.bridges,
              "contributes": round(p.weight / total, 2) if c in a.bridges else 0.0}
             for c, p in vol.preferences.items()]
    sentence = " + ".join(f"{x['preference']} {x['weight']:g}/{total:g}" for x in parts
                          if x["supported"]) or "no preference supported"
    return {"score": a.score, "total_weight": total, "parts": parts,
            "explained": f"{a.score:.2f} = {sentence}"}


# ---- NFR10: eligibility is never assumed -----------------------------------

def eligibility_status(a: Assessment) -> str:
    checks = [c for c in a.checks if c.name == "eligibility"]
    if any(c.status == FAIL for c in checks):
        return "Not eligible"
    if any(c.status == UNKNOWN for c in checks):
        return NEEDS_CONFIRMATION
    if a.opportunity.requirements:
        return "Confirmed by a coordinator"
    return "No requirement listed (not proof that none exists)"


def _resolvable_credentials(a: Assessment) -> List[str]:
    """Credentials a coordinator could verify to resolve an UNKNOWN check (for the interface)."""
    return sorted({u.split(".", 1)[1] for c in a.unknowns for u in c.uses
                   if u.startswith("credential.")})


# ---- volunteer level (NFR13) -------------------------------------------------

_VOLUNTEER_HEADINGS = {STRONG: "A strong match for you", VIABLE: "A possible match",
                       UNCONFIRMED: "A possible match: we need to check something first"}
_PLAIN_CHECKS = {"availability": "the session time", "mode": "whether it is online or in person",
                 "distance": "how far away it is", "exclusions": "what the role involves"}


def _plain_check(a: Assessment, name: str) -> str:
    if name == "eligibility":
        return f"the role's requirement ({_lower_first(a.opportunity.record.get('requirement', ''))})"
    return _PLAIN_CHECKS.get(name, name)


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
    pending = list(dict.fromkeys(_plain_check(a, c.name) for c in a.unknowns))
    next_step = ("A coordinator will be in touch to arrange this." if not pending else
                 "Before you start, a coordinator will check " + " and ".join(pending) + ".")
    return {"heading": _VOLUNTEER_HEADINGS.get(a.category, ""), "title": a.opportunity.title,
            "when_where": when_where(a.opportunity), "why": why, "next_step": next_step}


def _days_text(days) -> str:
    if tuple(days) == WEEK[:5]:
        return "weekdays"
    if tuple(days) == WEEK:
        return "any day"
    return ", ".join(DAY_NAMES[d] for d in days) or "no days"


def volunteer_summary(vol: VolunteerProfile) -> Dict[str, List[str]]:
    """What we understood and what we're unsure of, in ordinary language."""
    understood: List[str] = []
    unsure: List[str] = []
    days, periods = vol.fact("days"), vol.fact("periods")
    if days.known or periods.known:
        when = []
        if days.known:
            when.append(f"on {_days_text(days.value)}")
        if periods.known:
            when.append("in the " + " and ".join(periods.value) if periods.value else "at no time")
        understood.append("You are free " + ", ".join(when) + ".")
    if not days.known:
        unsure.append("You didn't say which days you are free.")
    if not periods.known:
        unsure.append("You didn't say what time of day suits you.")
    for key, can, cannot in (("online", "You can volunteer online.", "You can't volunteer online."),
                             ("in_person", "You can volunteer in person.",
                              "You can't volunteer in person.")):
        f = vol.fact(key)
        if f.source == INFERRED:
            unsure.append(f"We assumed {_lower_first(can)[:-1]}, because you gave a travel limit. "
                          f"Tell us if that's wrong.")
        elif f.known:
            understood.append(can if f.value else cannot)
        else:
            unsure.append(f"You didn't say whether you can volunteer "
                          f"{'online' if key == 'online' else 'in person'}.")
    dist = vol.fact("max_distance_miles")
    if dist.known:
        understood.append(f"You can travel up to {format_miles(dist.value)}.")
    elif vol.fact("in_person").value is not False:
        unsure.append("You didn't say how far you can travel.")
    if vol.preferences:
        wishes = [label(c) + (" (if possible)" if p.weight < 1 else "")
                  for c, p in vol.preferences.items()]
        understood.append("You'd like: " + ", ".join(wishes) + ".")
    if not any(is_activity(c) for c in vol.preferences):
        unsure.append("You didn't say what kind of volunteering you'd like to do.")
    if vol.avoid:
        understood.append("You don't want: " + ", ".join(label(c) for c in vol.avoid) + ".")
    for name, f in vol.credentials.items():
        thing = label(name).lower()
        if f.value == "verified":
            understood.append(f"Your {thing} has been confirmed by a coordinator.")
        elif f.value == "not_held":
            understood.append(f"You don't currently hold a {thing}.")
        elif f.value == "claimed":
            unsure.append(f"You said you have a {thing}; a coordinator will check it.")
        else:
            unsure.append(f"You weren't sure whether your {thing} is still valid; a coordinator "
                          f"will check it.")
    unsure += [f"We didn't use this part: \"{s}\"" for s in vol.unused]
    return {"understood": understood, "unsure": unsure}


# ---- coordinator level (FR10, NFR10) ------------------------------------------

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
            extra = f" ({a.score:.2f} vs {below.score:.2f})" if criterion == "fit score" else ""
            return f"Above {name} on {criterion}: {meaning}{extra}."
    return f"Level with {name}."


def verdict(a: Assessment) -> str:
    if a.feasibility == EXCLUDED_FEAS:
        return "Not suitable: a hard requirement is not met"
    if a.feasibility == CONFIRMED:
        return ("Discuss with the volunteer before referring" if a.conflicts
                else "No checks outstanding: ready for the coordinator to refer")
    return "Needs confirmation before referral"


def coordinator_view(a: Assessment, vol: VolunteerProfile, below: Optional[Assessment],
                     policy: str) -> Dict:
    conflicts = [f"The volunteer prefers {label(c.preferred)}, but the role involves "
                 f"{label(c.found)} (the listing says \"{c.listing_says}\")." for c in a.conflicts]
    actions = [c.action for c in a.unknowns if c.action]
    actions += [f"Discuss with the volunteer: the role involves {label(c.found)}, not "
                f"{label(c.preferred)}." for c in a.conflicts]
    return {
        "status": FEASIBILITY_LABELS[a.feasibility],
        "category": CATEGORY_LABELS[a.category],
        "verdict": verdict(a),
        "decision_note": DECISION_NOTE,
        "eligibility": eligibility_status(a),
        "headline": headline(a),
        "why_matched": [f"{label(b.concept)}: the volunteer said \"{b.volunteer_said}\", the "
                        f"listing says \"{b.listing_says}\"" for b in a.bridges.values()],
        "preferences_satisfied": [label(c) for c in a.bridges],
        "preferences_not_satisfied": [label(c) for c in a.missed],
        "constraints_checked": [{"check": c.name, "status": c.status, "detail": c.detail,
                                 "display": (NEEDS_CONFIRMATION if c.status == UNKNOWN
                                             else c.status.upper())} for c in a.checks],
        "uncertain": [c.detail for c in a.unknowns],
        "conflicts": conflicts,
        "assumptions": a.assumptions,
        "actions_before_referral": actions,
        "resolvable_credentials": _resolvable_credentials(a),
        "fit_score": a.score,
        "score_breakdown": score_breakdown(a, vol),
        "rank_reason": rank_reason(a, below, policy),
    }


# ---- FR2 / NFR2: the interpretation, with evidence kinds ------------------------

def interpretation_view(vol: VolunteerProfile, include_statements: bool = True) -> Dict:
    def evid(f):
        return f.evidence[0].quote if f.evidence else ""

    def row(field, lab, value, text, f):
        return {"field": field, "label": lab, "value": value, "text": text, "source": f.source,
                "kind": evidence_kind(f.source), "quote": evid(f), "note": f.note,
                "carried": f.carried}

    hard = [row(k, FIELD_LABELS[k], vol.fact(k).value, _value_text(k, vol.fact(k).value), vol.fact(k))
            for k in FACT_FIELDS if vol.fact(k).known]
    hard += [row(f"credential.{k}", label(k).capitalize(), f.value, f.value.replace("_", " "), f)
             for k, f in vol.credentials.items()]
    hard += [row(f"avoid.{k}", "Rules out", True, label(k), p) for k, p in vol.avoid.items()]
    # A preference concept is derived from the volunteer's words by the concept map.
    prefs = [{"field": f"preference.{k}", "label": label(k), "weight": p.weight,
              "source": p.source, "kind": "derived" if p.source not in (CORRECTED, VERIFIED)
              else "supplied", "quote": evid(p), "note": p.note, "carried": p.carried}
             for k, p in vol.preferences.items()]
    unknown = [{"field": k, "label": FIELD_LABELS[k], "kind": "missing", "text": "Not stated"}
               for k in FACT_FIELDS if not vol.fact(k).known]
    unknown += [{"field": k, "label": FIELD_LABELS[k], "kind": "inferred",
                 "text": vol.fact(k).note} for k in FACT_FIELDS if vol.fact(k).source == INFERRED]
    unknown += [{"field": f"credential.{k}", "label": label(k).capitalize(), "kind": "missing",
                 "text": f.note} for k, f in vol.credentials.items()
                if f.value in ("unknown", "claimed")]
    if not any(is_activity(k) for k in vol.preferences):
        unknown.append({"field": "preferences", "label": "Activity", "kind": "missing",
                        "text": "The volunteer has not said what they would like to do."})
    out = {"hard": hard, "preferences": prefs, "unknown": unknown}
    if include_statements:
        out.update({"statements": vol.statements, "not_understood": vol.unused})
    return out


# ---- FR3: the two-layer opportunity view -----------------------------------

def opportunity_view(opp: Opportunity) -> Dict:
    return {
        "id": opp.id, "title": opp.title, "record": opp.record,
        "attributes": [{"name": k, "value": to_jsonable(a.value), "provenance": a.provenance,
                        "kind": evidence_kind(a.provenance), "quote": a.quote, "note": a.note}
                       for k, a in opp.attributes.items()],
        "derived_concepts": [{"concept": c, "label": label(c), "phrases": ph,
                              "provenance": DERIVED, "kind": "derived"}
                             for c, ph in opportunity_concepts(opp).items()],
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
                            "score_explained": score_breakdown(a, result.profile)["explained"],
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


# ---- one payload per audience ---------------------------------------------

def _rec(a: Assessment, result: BrokerageResult) -> Dict:
    ranked = result.ranked
    below = ranked[a.rank] if a.rank < len(ranked) else None
    return {"id": a.opportunity.id, "rank": a.rank, "category": a.category,
            "status": FEASIBILITY_LABELS[a.feasibility], "headline": headline(a),
            "volunteer": volunteer_view(a),
            "coordinator": coordinator_view(a, result.profile, below, result.policy)}


def _excluded(a: Assessment) -> Dict:
    return {"id": a.opportunity.id, "title": a.opportunity.title,
            "status": FEASIBILITY_LABELS[EXCLUDED_FEAS],
            "reason": " ".join(c.detail for c in a.failures),
            "would_have_matched": [label(c) for c in a.bridges]}


def _not_candidate(a: Assessment) -> Dict:
    return {"id": a.opportunity.id, "title": a.opportunity.title, "category": a.category,
            "about": [label(c) for c in a.concepts]}


def present(result: BrokerageResult, audience: str = "panel") -> Dict:
    if audience not in AUDIENCES:
        raise ValueError(f"Unknown audience {audience!r}; choose from {list(AUDIENCES)}")
    if audience == "volunteer":
        summary = volunteer_summary(result.profile)
        recs = [{**volunteer_view(a)} for a in result.recommended]
        return {"audience": audience, **summary, "suggestions": recs,
                "message": ("" if recs else "We couldn't find a suitable opportunity right now. "
                            "A coordinator can talk through other options with you.")}
    base = {
        "audience": audience,
        "policy": result.policy,
        "decision_note": DECISION_NOTE,
        "recommended": [_rec(a, result) for a in result.recommended],
        "also_viable": [_rec(a, result) for a in result.also_viable],
        "excluded": [_excluded(a) for a in result.excluded],
        "not_candidates": [_not_candidate(a) for a in result.not_candidates],
    }
    if audience == "coordinator":
        base["needs"] = interpretation_view(result.profile, include_statements=False)
        return base
    base["interpretation"] = interpretation_view(result.profile)
    base["trace"] = trace(result)
    return base


__all__ = ["AUDIENCES", "present", "headline", "volunteer_view", "volunteer_summary",
           "coordinator_view", "interpretation_view", "opportunity_view", "trace", "when_where",
           "score_breakdown", "eligibility_status"]
