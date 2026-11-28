"""Views: shape a BrokerageResult for one audience. Formatting only, no decisions.

    volunteer    "What we understood" and "Recommended opportunities", in ordinary
                 language: match level, title, why it matches, when/where, confirmation.
                 No concepts, weights, scores, ids or field names (NFR13).
    coordinator  volunteer requirements, opportunity evidence (record vs derived),
                 checks, preference fit, conflicts, reason and outstanding checks.
                 Never the volunteer's raw statement (NFR12).
    panel        everything above, plus the decision trace (input -> interpretation ->
                 retrieval -> feasibility -> fit -> uncertainty -> ranking ->
                 explanation -> decision support), the four evidence layers, and the
                 state of the scenario controls.
"""
from __future__ import annotations

from typing import Any, Dict, List

from .decision_support import DECISION_NOTE
from .domain import (FIT_LABELS, STATUS_LABELS, CORRECTED, DAY_NAMES, DERIVED, FEASIBILITY_LABELS, INFERRED, LAYERS,
                     MATCH_LABELS, PERIODS, RECORD, REQUIREMENT_FIELDS, VERIFIED, WEEK,
                     BrokerageResult, MatchEvaluation, Opportunity, Recommendation,
                     VolunteerNeeds, evidence_kind, format_miles, to_jsonable)
from .knowledge import is_activity, label, opportunity_concepts
from .ranking import POLICIES, TIE_BREAKS

AUDIENCES = ("volunteer", "coordinator", "panel")
FIELD_LABELS = {"days": "Days available", "periods": "Times of day", "online": "Can volunteer online",
                "in_person": "Can volunteer in person", "max_distance_miles": "Travel limit"}

# Scenario-control presets: what the panel can switch between, and how a set of
# needs maps back onto them. Presentation vocabulary, not matching logic.
AVAILABILITY_PRESETS = {
    "weekday_evenings": {"label": "Weekday evenings", "days": list(WEEK[:5]), "periods": ["evening"]},
    "weekday_daytime": {"label": "Weekday daytime", "days": list(WEEK[:5]), "periods": ["daytime"]},
    "weekends": {"label": "Weekends, any time", "days": list(WEEK[5:]), "periods": list(PERIODS)},
    "any_time": {"label": "Any day, any time", "days": list(WEEK), "periods": list(PERIODS)},
}
DISTANCE_PRESETS = [3, 5, 10]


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


def _lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]


# ---- what the system interpreted -------------------------------------------------

def interpretation_view(vol: VolunteerNeeds, include_statements: bool = True) -> Dict:
    def evid(f):
        return f.evidence[0].quote if f.evidence else ""

    def row(field, lab, value, text, f):
        return {"field": field, "label": lab, "value": value, "text": text, "source": f.source,
                "kind": evidence_kind(f.source), "quote": evid(f), "note": f.note,
                "carried": f.carried}

    hard = [row(k, FIELD_LABELS[k], vol.requirement(k).value,
                _value_text(k, vol.requirement(k).value), vol.requirement(k))
            for k in REQUIREMENT_FIELDS if vol.requirement(k).known]
    for k, f in vol.credentials.items():
        r = row(f"credential.{k}", label(k).capitalize(), f.value, f.value.replace("_", " "), f)
        if f.value in ("unknown", "claimed"):   # the volunteer spoke, but the fact is still missing
            r["kind"] = "missing"
        hard.append(r)
    hard += [row(f"avoid.{k}", "Rules out", True, label(k), p) for k, p in vol.avoid.items()]
    prefs = [{"field": f"preference.{k}", "label": label(k), "weight": p.weight,
              "source": p.source,
              "kind": "supplied" if p.source in (CORRECTED, VERIFIED) else "derived",
              "quote": evid(p), "note": p.note, "carried": p.carried}
             for k, p in vol.preferences.items()]
    unknown = [{"field": k, "label": FIELD_LABELS[k], "kind": "missing", "text": "Not stated"}
               for k in REQUIREMENT_FIELDS if not vol.requirement(k).known]
    unknown += [{"field": k, "label": FIELD_LABELS[k], "kind": "inferred",
                 "text": vol.requirement(k).note}
                for k in REQUIREMENT_FIELDS if vol.requirement(k).source == INFERRED]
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


def _days_text(days) -> str:
    if tuple(days) == WEEK[:5]:
        return "weekdays"
    if tuple(days) == WEEK:
        return "any day"
    return ", ".join(DAY_NAMES[d] for d in days) or "no days"


def volunteer_summary(vol: VolunteerNeeds) -> Dict[str, List[str]]:
    """'What we understood' and 'what we're not sure about', in ordinary language."""
    understood: List[str] = []
    unsure: List[str] = []
    days, periods = vol.requirement("days"), vol.requirement("periods")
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
        f = vol.requirement(key)
        if f.source == INFERRED:
            unsure.append(f"We assumed {_lower_first(can)[:-1]}, because you gave a travel limit. "
                          f"Tell us if that's wrong.")
        elif f.known:
            understood.append(can if f.value else cannot)
        else:
            unsure.append(f"You didn't say whether you can volunteer "
                          f"{'online' if key == 'online' else 'in person'}.")
    dist = vol.requirement("max_distance_miles")
    if dist.known:
        understood.append(f"You can travel up to {format_miles(dist.value)}.")
    elif vol.requirement("in_person").value is not False:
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


# ---- what the record says, and what the system derived ----------------------------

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


def layers_view(result: BrokerageResult) -> Dict:
    """The four information layers, side by side and never mixed."""
    vol = result.needs
    said = [{"quote": e.quote, "context": e.context}
            for r in list(vol.requirements.values()) + list(vol.credentials.values())
            for e in r.evidence if r.source != CORRECTED]
    said += [{"quote": e.quote, "context": e.context}
             for p in list(vol.preferences.values()) + list(vol.avoid.values()) for e in p.evidence
             if p.source != CORRECTED]
    interpreted = interpretation_view(vol, include_statements=False)
    record, derived = [], []
    for e in result.evaluations:
        o = e.opportunity
        record.append({"title": o.title, "record": o.record,
                       "transcribed": {k: to_jsonable(a.value) for k, a in o.attributes.items()
                                       if a.provenance == RECORD}})
        derived.append({"title": o.title,
                        "attributes": {k: {"value": to_jsonable(a.value), "from": a.quote,
                                           "note": a.note}
                                       for k, a in o.attributes.items() if a.provenance == DERIVED},
                        "concepts": {label(c): ph for c, ph in e.concepts.items()}})
    return {"labels": LAYERS, "said": {"statements": vol.statements, "quotes": said},
            "interpreted": interpreted, "record": record, "derived": derived}


# ---- the decision trace ------------------------------------------------------------

def trace(result: BrokerageResult) -> Dict:
    evs = result.evaluations
    cands = [e for e in evs if e.candidate]
    return {
        "input": result.needs.statements,
        "interpretation": interpretation_view(result.needs),
        "retrieval": [{"id": e.opportunity.id, "title": e.opportunity.title,
                       "candidate": e.candidate, "method": e.retrieval.method,
                       "reason": e.retrieval.reason,
                       "derived_concepts": {label(c): ph for c, ph in e.concepts.items()}}
                      for e in evs],
        "feasibility": [{"id": e.opportunity.id, "title": e.opportunity.title,
                         "status": FEASIBILITY_LABELS[e.feasibility.status],
                         "checks": [{"check": c.name, "status": c.status, "detail": c.detail}
                                    for c in e.checks]} for e in cands],
        "fit": [{"id": e.opportunity.id, "title": e.opportunity.title,
                 "relevance": e.relevance.level, "score": e.score,
                 "supported": [label(c) for c in e.bridges],
                 "unsupported": [label(c) for c in e.missed],
                 "conflicts": [f"{label(c.preferred)} vs {label(c.found)}" for c in e.conflicts],
                 "match_level": MATCH_LABELS[e.match_level]} for e in cands],
        "uncertainty": [{"id": e.opportunity.id, "title": e.opportunity.title,
                         "items": [to_jsonable(u) for u in e.uncertainties]}
                        for e in cands if e.uncertainties],
        "ranking": {"policy": result.policy, "policy_label": POLICIES[result.policy]["label"],
                    "policy_description": POLICIES[result.policy]["description"],
                    "tie_breaks": [f"{c}: {m}" for c, m in TIE_BREAKS],
                    "order": [{"rank": e.rank, "title": e.opportunity.title,
                               "match_level": MATCH_LABELS[e.match_level], "score": e.score,
                               "reason": e.ranking.reason} for e in result.ranked],
                    "not_ranked": [{"title": e.opportunity.title,
                                    "match_level": MATCH_LABELS[e.match_level]}
                                   for e in evs if e.ranking is None]},
        "explanation": [{"title": r.evaluation.opportunity.title, "headline": r.explanation.headline}
                        for r in result.recommendations],
        "decision_support": [{"title": r.evaluation.opportunity.title, "verdict": r.brief.verdict,
                              "actions": r.brief.actions}
                             for r in result.recommendations],
        "recommended_ids": [r.evaluation.opportunity.id for r in result.recommendations],
    }


# ---- scenario controls ------------------------------------------------------------

def controls_state(vol: VolunteerNeeds) -> Dict[str, Any]:
    """Where each scenario control currently sits, read from the needs."""
    days, periods = vol.requirement("days").value, vol.requirement("periods").value
    preset = next((k for k, p in AVAILABILITY_PRESETS.items()
                   if days is not None and periods is not None
                   and list(days) == p["days"] and list(periods) == p["periods"]), None)
    return {"online": vol.requirement("online").value,
            "max_distance_miles": vol.requirement("max_distance_miles").value,
            "availability": preset or ("custom" if days or periods else None),
            "availability_text": (f"{_value_text('days', days)}; {_value_text('periods', periods)}"
                                  if days is not None or periods is not None else "not stated"),
            "safeguarding_clearance": vol.credential("safeguarding_clearance").value}


# ---- no viable result -------------------------------------------------------------

NO_RESULT = "No suitable confirmed opportunity found."


def no_result_view(result: BrokerageResult):
    """When nothing can be recommended, say so and say why. Never force a recommendation."""
    if result.recommendations:
        return None
    why = [f"{e.opportunity.title} would match {', '.join(label(c) for c in e.bridges)}, but it is "
           f"not possible: {e.failures[0].detail}" for e in result.excluded]
    if not any(is_activity(c) for c in result.needs.preferences):
        why.append("The volunteer has not said what kind of volunteering they would like, so "
                   "there was nothing to match against.")
    elif result.not_relevant:
        names = ", ".join(e.opportunity.title for e in result.not_relevant)
        why.append(f"The other opportunities ({names}) offer nothing the volunteer asked for.")
    return {"message": NO_RESULT, "why": why,
            "next_step": "A coordinator can talk through whether any constraint could change, "
                         "or look for opportunities outside this list."}


# ---- one payload per audience -----------------------------------------------------

def _volunteer_rec(r: Recommendation) -> Dict:
    x = r.explanation
    return {"match_level": x.match_label, "title": r.evaluation.opportunity.title,
            "why": x.why, "when_where": x.when_where,
            "confirmation": "Confirmed" if x.confirmation == "CONFIRMED"
            else "To be confirmed by a coordinator",
            "heading": x.volunteer_heading, "next_step": x.next_step}


def _coordinator_rec(r: Recommendation) -> Dict:
    e = r.evaluation
    return {"id": e.opportunity.id, "rank": r.rank, "title": e.opportunity.title,
            "match_level": e.match_level, "match_label": r.explanation.match_label,
            "confirmation": r.explanation.confirmation, "headline": r.explanation.headline,
            "relevance": e.relevance.level, "brief": to_jsonable(r.brief),
            "volunteer_sees": _volunteer_rec(r)}


def _excluded(e: MatchEvaluation) -> Dict:
    return {"id": e.opportunity.id, "title": e.opportunity.title, "status": "EXCLUDED",
            "reason": " ".join(c.detail for c in e.failures),
            "would_have_matched": [label(c) for c in e.bridges]}


def _not_relevant(e: MatchEvaluation) -> Dict:
    return {"id": e.opportunity.id, "title": e.opportunity.title,
            "about": [label(c) for c in e.concepts], "proposed": e.candidate,
            "feasibility": e.feasibility.status and FEASIBILITY_LABELS[e.feasibility.status]}


def present(result: BrokerageResult, audience: str = "panel") -> Dict:
    if audience not in AUDIENCES:
        raise ValueError(f"Unknown audience {audience!r}; choose from {list(AUDIENCES)}")
    if audience == "volunteer":
        recs = [_volunteer_rec(r) for r in result.recommendations]
        nr = no_result_view(result)
        return {"audience": audience, **volunteer_summary(result.needs), "recommendations": recs,
                "message": nr["message"] if nr else "", "no_result": nr}
    base = {
        "audience": audience,
        "policy": result.policy,
        "decision_note": DECISION_NOTE,
        "needs": interpretation_view(result.needs, include_statements=False),
        "recommendations": [_coordinator_rec(r) for r in result.recommendations],
        "also_viable": [_coordinator_rec(r) for r in result.also_viable],
        "excluded": [_excluded(e) for e in result.excluded],
        "not_relevant": [_not_relevant(e) for e in result.not_relevant],
        "no_result": no_result_view(result),
    }
    if audience == "coordinator":
        return base
    base.update({"interpretation": interpretation_view(result.needs), "trace": trace(result),
                 "layers": layers_view(result), "controls": controls_state(result.needs),
                 "heard": heard_view(result.needs), "story": story_view(result),
                 "design_examples": design_examples(result)})
    return base


# ---- the story: six steps, in plain words for the panel ---------------------------

_PLURAL = {"morning": "mornings", "afternoon": "afternoons", "daytime": "daytimes",
           "evening": "evenings"}


def availability_phrase(days, periods) -> str:
    if days is None and periods is None:
        return "not stated"
    if days is not None and tuple(days) == WEEK[:5]:
        when = "weekday"
    elif days is not None and tuple(days) == WEEK[5:]:
        when = "weekend"
    elif days is not None and tuple(days) == WEEK:
        when = "any day,"
    else:
        when = " and ".join(DAY_NAMES[d] for d in days) if days else "days not stated,"
    if periods is None:
        return f"{when} (times not stated)"
    if tuple(periods) == PERIODS:
        return f"{when} any time".replace(",,", ",")
    return f"{when} " + " and ".join(_PLURAL[p] for p in periods)


def _mode_phrase(vol: VolunteerNeeds) -> Dict[str, str]:
    on, ip = vol.requirement("online"), vol.requirement("in_person")
    words = {(True, True): "online or in person", (True, False): "online only",
             (False, True): "in person only", (False, False): "neither online nor in person",
             (True, None): "online (in person not stated)", (None, True): "in person (online not stated)",
             (False, None): "not online (in person not stated)",
             (None, False): "not in person (online not stated)", (None, None): "not stated"}
    note = "In person is assumed from the travel limit, not stated." if ip.source == INFERRED else ""
    return {"value": words[(on.value, ip.value)], "note": note,
            "kind": "inferred" if ip.source == INFERRED else ("missing" if on.value is None and ip.value is None
                                                              else "supplied")}


def heard_view(vol: VolunteerNeeds) -> Dict[str, List[Dict[str, str]]]:
    """Step 1, 'What we heard': requirements (decide feasibility) vs preferences (rank only)."""
    def quote(r):
        return r.evidence[0].quote if r.evidence and r.evidence[0].quote else ""

    days, periods = vol.requirement("days"), vol.requirement("periods")
    dist = vol.requirement("max_distance_miles")
    mode = _mode_phrase(vol)
    cred = vol.credential("safeguarding_clearance")
    elig = {"unknown": "safeguarding status unknown",
            "claimed": "says they hold safeguarding clearance (not verified)",
            "verified": "safeguarding clearance verified", "not_held": "no safeguarding clearance",
            None: "nothing stated"}[cred.value]
    reqs = [
        {"label": "Availability", "value": availability_phrase(days.value, periods.value),
         "kind": "missing" if not (days.known or periods.known) else "supplied",
         "quote": " / ".join(q for q in (quote(days), quote(periods)) if q), "note": ""},
        {"label": "Mode", **mode, "quote": quote(vol.requirement("online"))},
        {"label": "Maximum travel", "value": format_miles(dist.value) if dist.known else "not stated",
         "kind": "supplied" if dist.known else "missing", "quote": quote(dist), "note": ""},
        {"label": "Eligibility", "value": elig,
         "kind": "missing" if cred.value in (None, "unknown", "claimed") else "supplied",
         "quote": quote(cred), "note": cred.note},
    ]
    reqs += [{"label": "Rules out", "value": label(k), "kind": "supplied", "quote": quote(p),
              "note": ""} for k, p in vol.avoid.items()]
    sources = {"Availability": [days, periods],
               "Mode": [vol.requirement("online"), vol.requirement("in_person")],
               "Maximum travel": [dist], "Eligibility": [cred]}
    for r in reqs:
        r["source"] = _source_text(sources.get(r["label"], []))
    prefs = []
    for k, p in vol.preferences.items():
        kind_label = ("Activity" if p.weight >= 1 else "Interest") if is_activity(k) else "Prefers"
        notes = (["if possible"] if p.weight < 1 else []) + \
                (["a skill they report having"] if any("skill" in e.context.lower()
                                                       for e in p.evidence) else [])
        prefs.append({"label": kind_label, "value": label(k), "kind": "derived", "quote": quote(p),
                      "note": "; ".join(notes), "concept": k, "weight": p.weight,
                      "source": _source_text([p])})
    raw = {"days": list(days.value) if days.known else None,
           "periods": list(periods.value) if periods.known else None,
           "online": vol.requirement("online").value, "in_person": vol.requirement("in_person").value,
           "max_distance_miles": dist.value, "safeguarding_clearance": cred.value}
    return {"requirements": reqs, "preferences": prefs, "not_understood": vol.unused, "raw": raw}


_SOURCE_TEXT = {"stated": "from the volunteer's words", "inferred": "assumed from the volunteer's words",
                "corrected": "set in the controls", "verified": "verified by a coordinator",
                "case_file": "from the supplied case file", "not_stated": "not stated"}


def _source_text(items) -> str:
    """Where a value came from, in words: never implies text extraction it didn't do."""
    srcs = []
    for it in items:
        src = getattr(it, "source", "not_stated") if (getattr(it, "known", True)) else "not_stated"
        if getattr(it, "value", True) is None:
            src = "not_stated"
        txt = _SOURCE_TEXT.get(src, src)
        if txt not in srcs:
            srcs.append(txt)
    return "; ".join(srcs) or "not stated"


STORY_CHECKS = ("availability", "mode", "distance", "eligibility")


def story_view(result: BrokerageResult) -> Dict[str, Any]:
    """Steps 2-6 of the story. Plain words; no concept ids, stems or retriever internals."""
    cands = [e for e in result.evaluations if e.candidate]
    considered = [{"title": e.opportunity.title,
                   "because": [{"need": label(c), "you_said": e.bridges[c].volunteer_said,
                                "from_words": e.bridges[c].from_words,
                                "listing_says": e.bridges[c].listing_says}
                               for c in e.retrieval.shared if c in e.bridges]} for e in cands]
    not_considered = [{"title": e.opportunity.title,
                       "about": [label(c) for c in e.concepts] or ["nothing recognised"]}
                      for e in result.evaluations if not e.candidate]
    feasibility = []
    for e in result.evaluations:
        cells = {n: None for n in STORY_CHECKS}
        for c in e.checks:
            if c.name in cells and (cells[c.name] is None or c.status != "pass"):
                shown = c.status.upper()
                if c.basis == "not_listed":
                    shown = "NONE LISTED"
                elif c.basis == "verified":
                    shown = "VERIFIED"
                cells[c.name] = {"status": c.status.upper(), "shown": shown, "detail": c.detail}
        extra = [{"check": c.name, "status": c.status.upper(), "detail": c.detail}
                 for c in e.checks if c.name not in STORY_CHECKS and (c.status != "pass" or result.needs.avoid)]
        feasibility.append({"title": e.opportunity.title, "checks": cells, "extra": extra,
                            "result": STATUS_LABELS[e.feasibility.status],
                            "fit": FIT_LABELS[e.relevance.level], "considered": e.candidate})
    reasoning = [{"title": e.opportunity.title, "fit": FIT_LABELS[e.relevance.level],
                  "supported": [label(c) for c in e.bridges],
                  "not_supported": [label(c) for c in e.missed],
                  "conflicts": [f"wants {label(c.preferred)}, but the role involves {label(c.found)} "
                                f"(\"{c.listing_says}\")" for c in e.conflicts],
                  "evidence": [f"\"{b.listing_says}\"" for b in e.bridges.values()],
                  "unknowns": [u.detail for u in e.uncertainties if u.blocks_referral],
                  "assumptions": e.assumptions,
                  "outcome": MATCH_LABELS[e.match_level]} for e in cands]
    recs = [_story_rec(r) for r in result.recommendations]
    rec_ids = {r.evaluation.opportunity.id for r in result.recommendations}
    excluded = [{"title": e.opportunity.title, "fit": FIT_LABELS[e.relevance.level],
                 "reason": " ".join(c.detail for c in e.failures),
                 "would_match": [label(c) for c in e.bridges]}
                for e in result.evaluations if e.feasibility.status == "excluded"]
    feasible_rest = [{"title": e.opportunity.title, "fit": FIT_LABELS[e.relevance.level],
                      "status": STATUS_LABELS[e.feasibility.status],
                      "why_not": (f"ranked #{e.rank}, beyond the top three" if e.rank
                                  else "feasible, but it offers nothing the volunteer asked for"),
                      "evidence": [f"\"{b.listing_says}\"" for b in e.bridges.values()],
                      "open": [u.detail for u in e.uncertainties if u.blocks_referral]}
                     for e in result.evaluations
                     if e.feasibility.status != "excluded" and e.opportunity.id not in rec_ids]
    actions = [{"title": r.evaluation.opportunity.title, "status": r.explanation.status_label,
                "confirm": r.brief.confirm_before_referral}
               for r in result.recommendations if r.brief.confirm_before_referral]
    return {"considered": considered, "not_considered": not_considered,
            "feasibility": feasibility, "reasoning": reasoning, "recommendations": recs,
            "coordinator_actions": actions, "excluded": excluded, "feasible_not_recommended": feasible_rest}


def _story_rec(r: Recommendation) -> Dict[str, Any]:
    e, x, b = r.evaluation, r.explanation, r.brief
    by = {c.name: c for c in e.checks}
    return {"rank": r.rank, "title": e.opportunity.title, "fit": x.fit_label, "status": x.status_label,
            "evidence": x.evidence, "evidence_phrases": [f"\"{q.listing_says}\"" for q in e.bridges.values()],
            "when_where": x.when_where,
            "practical": [{"check": n, "status": by[n].status.upper(), "detail": by[n].detail}
                          for n in ("availability", "mode", "distance") if n in by],
            "reason": x.why, "next_step": x.next_step,
            "open": [u.detail for u in e.uncertainties if u.blocks_referral],
            "conflicts": b.conflicts,
            "check_with_organisation": b.check_with_organisation,
            "ask_the_volunteer": b.ask_the_volunteer, "worth_confirming": b.worth_confirming,
            "why_considered": b.why_considered, "rank_reason": b.rank_reason,
            "eligibility": b.eligibility, "verdict": b.verdict}


# ---- the transition: previous vs new, and why ----------------------------------------

def _change_sentence(field: str, before, after, policy_labels) -> str:
    if field == "online":
        return {False: "You can no longer volunteer online.", True: "You can now volunteer online.",
                None: "Whether you can volunteer online is no longer known."}[after]
    if field == "in_person":
        return {False: "You can no longer volunteer in person.",
                True: "You can now volunteer in person.",
                None: "Whether you can volunteer in person is no longer known."}[after]
    if field == "max_distance_miles":
        return (f"You can now travel up to {format_miles(after)}." if after is not None
                else "Your travel limit is no longer known.")
    if field in ("days", "periods"):
        return f"Your {'days' if field == 'days' else 'times'} changed to {_value_text(field, after)}."
    if field.startswith("credential."):
        name = label(field.split(".", 1)[1]).lower()
        return (f"Your {name} has been verified by a coordinator." if after == "verified"
                else f"Your {name} is now recorded as {str(after).replace('_', ' ')}.")
    if field.startswith("preference."):
        name = label(field.split(".", 1)[1])
        return f"You now asked for {name}." if after is not None else f"You no longer asked for {name}."
    if field.startswith("avoid."):
        return f"You have ruled out {label(field.split('.', 1)[1])}."
    if field == "policy":
        return f"The coordinator switched the ranking policy to '{policy_labels.get(after, after)}'."
    return f"{field} changed."


def transition_view(before: BrokerageResult, after: BrokerageResult,
                    changes: Dict[str, Any]) -> Dict[str, Any]:
    """The key simulation moment: what changed, previous vs new recommendations, and why."""
    policy_labels = {k: v["label"] for k, v in POLICIES.items()}
    what = [_change_sentence(k, v["before"], v["after"], policy_labels)
            for k, v in changes["fields_changed"].items()]
    if changes.get("policy"):
        what.append(_change_sentence("policy", None, changes["policy"]["after"], policy_labels))

    def rows(res):
        return [{"rank": r.rank, "title": r.evaluation.opportunity.title,
                 "fit": r.explanation.fit_label, "status": r.explanation.status_label}
                for r in res.recommendations]

    why = []
    prev_ids = [r.evaluation.opportunity.id for r in before.recommendations]
    now_ids = [r.evaluation.opportunity.id for r in after.recommendations]
    for i in prev_ids:
        if i in now_ids:
            continue
        b, a = before.by_id(i), after.by_id(i)
        if a.failures:
            why.append(f"{a.opportunity.title} dropped out. It is still relevant "
                       f"({FIT_LABELS[a.relevance.level].lower()}), but it is no longer possible: "
                       f"{a.failures[0].detail}")
        elif a.relevance.level == "none":
            why.append(f"{a.opportunity.title} dropped out: it no longer matches anything asked for.")
        else:
            why.append(f"{a.opportunity.title} moved below the top three (now #{a.rank}).")
    for i in now_ids:
        if i in prev_ids:
            continue
        b, a = before.by_id(i), after.by_id(i)
        if (b.feasibility.status, b.relevance.level) != (a.feasibility.status, a.relevance.level):
            why.append(f"{a.opportunity.title} moved up: it is now "
                       f"{FIT_LABELS[a.relevance.level].lower()}, "
                       f"{STATUS_LABELS[a.feasibility.status].lower()}.")
        else:
            why.append(f"{a.opportunity.title} moved into the top three because a role above it "
                       f"dropped out. Nothing about it changed "
                       f"({FIT_LABELS[a.relevance.level].lower()}, "
                       f"{STATUS_LABELS[a.feasibility.status].lower()}).")
    for i in now_ids:
        if i in prev_ids:
            b, a = before.by_id(i), after.by_id(i)
            if b.rank != a.rank or b.feasibility.status != a.feasibility.status:
                change = (f"now {STATUS_LABELS[a.feasibility.status].lower()}"
                          if b.feasibility.status != a.feasibility.status else "")
                why.append(f"{a.opportunity.title} moved from #{b.rank} to #{a.rank}"
                           + (f" ({change})" if change else "") + ".")
    if not why:
        why.append("The recommendations did not change: no recommended role depended on what "
                   "changed.")
    return {"headline": "Your circumstances changed.", "what_changed": what,
            "previous": rows(before), "now": rows(after), "why": why}


# ---- demonstration: live examples for each design decision ------------------------

def design_examples(result: BrokerageResult) -> Dict[str, List[str]]:
    """Concrete instances, from this run, of each design decision the demo explains."""
    vol, evs = result.needs, result.evaluations
    cands = [e for e in evs if e.candidate]
    heard = heard_view(vol)
    hard = [f"{r['label']}: {r['value']}" for r in heard["requirements"]]
    soft = [f"{r['label']}: {r['value']}" + (f" ({r['note']})" if r["note"] else "")
            for r in heard["preferences"]]
    counts = {s: sum(c.status == s for e in cands for c in e.checks) for s in ("pass", "fail", "unknown")}
    first = {s: next((f"{e.opportunity.title}: {c.detail}" for e in cands for c in e.checks
                      if c.status == s and c.name != "exclusions"), None) for s in ("fail", "unknown")}
    rel_infeasible = [f"{e.opportunity.title}: relevant ({FIT_LABELS[e.relevance.level].lower()}), but not "
                      f"possible ({e.failures[0].detail})" for e in result.excluded]
    rel_uncertain = [f"{e.opportunity.title}: {FIT_LABELS[e.relevance.level].lower()}, but needs confirmation "
                     f"({e.unknowns[0].detail})" for e in cands if e.match_level == "relevant_but_uncertain"]
    inferred = [f"Volunteer side: {FIELD_LABELS[k].lower()} = {_value_text(k, r.value)}, inferred from "
                f"\"{r.evidence[0].quote}\" (not stated)" for k, r in vol.requirements.items()
                if r.source == INFERRED]
    derived = [f"Listing side: {e.opportunity.title} mode = in person, derived from "
               f"\"{e.opportunity.attr('mode').quote}\" (the record never says 'in person')"
               for e in evs if e.opportunity.attr("mode").provenance == DERIVED][:2]
    confirm = [f"{r.evaluation.opportunity.title}: before referral, confirm {c}"
               for r in result.recommendations for c in r.brief.confirm_before_referral]
    return {
        "hard_vs_preferences": [f"Requirements (decide what is possible): {'; '.join(hard)}",
                                f"Preferences (decide what fits best): {'; '.join(soft) or 'none stated'}"],
        "pass_fail_unknown": [f"Across {len(cands)} candidates: {counts['pass']} PASS, {counts['fail']} FAIL, "
                              f"{counts['unknown']} UNKNOWN checks."]
                             + [f"Example {s.upper()}: {first[s]}" for s in ("fail", "unknown") if first[s]],
        "relevance_vs_feasibility": (rel_infeasible + rel_uncertain) or
                                    ["In this run every relevant role is also possible."],
        "evidence_vs_inference": (inferred + derived) or ["Nothing in this run was inferred or derived."],
        "human_confirmation": (confirm or ["Nothing to confirm: every recommendation is confirmed."])
                              + [DECISION_NOTE],
    }
