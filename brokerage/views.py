"""Format results for volunteers, coordinators and the demo panel."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .decision_support import DECISION_NOTE
from .domain import (said_both, CONFIRMED, FORMAT_ONLY_REL, CORRECTED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN,
                     CRED_VERIFIED, DERIVED, FAIL, FEASIBILITY_LABELS, FIT_LABELS, INFEASIBLE, INFERRED,
                     LAYERS, MATCH_LABELS, NEEDS_CHECKING, NO_REL, NOT_RELEVANT, NOT_STATED, PASS,
                     PERIODS, RECORD, RELEVANT_UNCERTAIN, STATUS_LABELS, STRONG_REL, UNKNOWN,
                     WEAK_AND_FEASIBLE, WEAK_REL,
                     REQUIREMENT_FIELDS, UNCONFIRMED_CREDENTIALS, VERIFIED, WEEK, BrokerageResult,
                     MatchEvaluation, Opportunity, Recommendation, VolunteerNeeds, evidence_kind,
                     format_miles, lower_first, to_jsonable)
from .concepts import ACTIVITY, AUDIENCE, FORMAT, concept_kind, is_activity, label, opportunity_concepts
from .ranking import POLICIES, TIE_BREAKS
from .story import (CHECK_SHOWN, STORY_CHECKS, design_examples, format_only_reason, heard_view,
                    not_recommended_rows, ruled_out_rows, story_view)
from .wording import FIELD_LABELS, days_text, value_text

AUDIENCES = ("volunteer", "coordinator", "panel")

# Scenario presets for the panel controls.
AVAILABILITY_PRESETS = {
    "weekday_evenings": {"label": "Weekday evenings", "days": list(WEEK[:5]), "periods": ["evening"]},
    "weekday_daytime": {"label": "Weekday daytime", "days": list(WEEK[:5]), "periods": ["daytime"]},
    "weekends": {"label": "Weekends, any time", "days": list(WEEK[5:]), "periods": list(PERIODS)},
    "any_time": {"label": "Any day, any time", "days": list(WEEK), "periods": list(PERIODS)},
}
DISTANCE_PRESETS = [3, 5, 10]


# ---- what the system interpreted -------------------------------------------------

def interpretation_view(vol: VolunteerNeeds, include_statements: bool = True) -> Dict:

    def row(field, lab, value, text, f):
        return {"field": field, "label": lab, "value": value, "text": text, "source": f.source,
                "kind": evidence_kind(f.source), "quote": f.quote, "note": f.note,
                "carried": f.carried}

    hard = [row(k, FIELD_LABELS[k], vol.requirement(k).value,
                value_text(k, vol.requirement(k).value), vol.requirement(k))
            for k in REQUIREMENT_FIELDS if vol.requirement(k).known]
    for k, f in vol.credentials.items():
        r = row(f"credential.{k}", label(k).capitalize(), f.value, str(f.value).replace("_", " "), f)
        r["credential"] = k
        if f.value in UNCONFIRMED_CREDENTIALS:   # the volunteer spoke, but the fact is still missing
            r["kind"] = "missing"
        hard.append(r)
    hard += [row(f"avoid.{k}", "Rules out", True, label(k), p) for k, p in vol.avoid.items()]
    prefs = [{"field": f"preference.{k}", "label": label(k), "weight": p.weight,
              "source": p.source,
              "kind": "supplied" if p.source in (CORRECTED, VERIFIED) else "derived",
              "quote": p.quote, "note": p.note, "carried": p.carried, "concept_kind": concept_kind(k)}
             for k, p in vol.preferences.items()]
    # A fact can be unknown for a reason ("they said both", "a travel time, not miles"): say it.
    unknown = [{"field": k, "label": FIELD_LABELS[k], "kind": "missing",
                "text": vol.requirement(k).note or "Not stated"}
               for k in REQUIREMENT_FIELDS if not vol.requirement(k).known]
    unknown += [{"field": k, "label": FIELD_LABELS[k], "kind": "inferred",
                 "text": vol.requirement(k).note}
                for k in REQUIREMENT_FIELDS if vol.requirement(k).source == INFERRED]
    unknown += [{"field": f"credential.{k}", "label": label(k).capitalize(), "kind": "missing",
                 "text": f.note} for k, f in vol.credentials.items()
                if f.value in UNCONFIRMED_CREDENTIALS]
    if not any(is_activity(k) for k in vol.preferences):
        unknown.append({"field": "preferences", "label": "Activity", "kind": "missing",
                        "text": "The volunteer has not said what they would like to do."})
    out = {"hard": hard, "preferences": prefs, "unknown": unknown}
    if include_statements:
        out.update({"statements": vol.statements, "not_understood": vol.unused})
    return out


def volunteer_summary(vol: VolunteerNeeds) -> Dict[str, List[str]]:
    """'What we understood' and 'what we're not sure about', in ordinary language."""
    understood: List[str] = []
    unsure: List[str] = []
    days, periods = vol.requirement("days"), vol.requirement("periods")
    if days.known or periods.known:
        when = []
        if days.known:
            when.append(f"on {days_text(days.value)}")
        if periods.known:
            when.append("in the " + " and ".join(periods.value) if periods.value else "at no time")
        understood.append("You are free " + ", ".join(when) + ".")
    for f, silent in ((days, "You didn't say which days you are free."),
                      (periods, "You didn't say what time of day suits you.")):
        if f.conflict:
            unsure.append(said_both(f, "volunteer"))
        elif not f.known:
            unsure.append(silent)
    for key, can, cannot in (("online", "You can volunteer online.", "You can't volunteer online."),
                             ("in_person", "You can volunteer in person.",
                              "You can't volunteer in person.")):
        f = vol.requirement(key)
        if f.conflict:
            unsure.append(said_both(f, "volunteer"))
        elif f.source == INFERRED:
            unsure.append(f"We assumed {lower_first(can)[:-1]}, because you gave a travel limit. "
                          f"Tell us if that's wrong.")
        elif f.known:
            understood.append(can if f.value else cannot)
        else:
            unsure.append(f"You didn't say whether you can volunteer "
                          f"{'online' if key == 'online' else 'in person'}.")
    dist = vol.requirement("max_distance_miles")
    if dist.known:
        understood.append(f"You can travel up to {format_miles(dist.value)}.")
    elif dist.evidence:
        unsure.append(f"You said \"{dist.quote}\". We can't turn a travel time into "
                      f"miles, so a coordinator will check which places are close enough.")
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
        if f.conflict:
            unsure.append(said_both(f, "volunteer") + " A coordinator will check it.")
        elif f.value == CRED_VERIFIED:
            understood.append(f"Your {thing} has been confirmed by a coordinator.")
        elif f.value == CRED_NOT_HELD:
            understood.append(f"You don't currently hold a {thing}.")
        elif f.value == CRED_CLAIMED:
            unsure.append(f"You said you have a {thing}; a coordinator will check it.")
        else:
            unsure.append(f"You weren't sure whether your {thing} is still valid; a coordinator "
                          f"will check it.")
    unsure += [f"We didn't use this part: \"{s}\"" for s in vol.unused]
    return {"understood": understood, "unsure": unsure}


# ---- the same needs in other words ------------------------------------------------

READING_LABELS = {"understood": "Understood", "missed": "Missed", "misread": "Misread"}
NOT_HEARD = "not heard"
_CREDENTIAL_TEXT = {CRED_VERIFIED: "verified", CRED_CLAIMED: "says they hold it",
                    CRED_NOT_HELD: "not held", CRED_UNKNOWN: "not sure"}


def _fact_text(field: str, value) -> str:
    """A case-file field's value in words, whether it came from the case file or from a reading."""
    kind = field.partition(".")[0]
    if kind == "preference":
        return "wanted" if value >= 1 else "if possible"
    if kind == "credential":
        return _CREDENTIAL_TEXT.get(value, value)
    return value_text(field, value)


def _fact_label(field: str) -> str:
    kind, _, name = field.partition(".")
    return label(name).capitalize() if kind in ("preference", "credential") else FIELD_LABELS[field]


def _verdict(row: Dict, heard: bool) -> str:
    if row["agrees"] and heard:
        return "understood"
    if not heard:
        return "missed"
    # A wish heard at another strength is still heard; the strength shows in the text.
    if row["field"].startswith("preference.") and row["case_file"] is not None:
        return "understood"
    return "misread"


def _reading(vol: VolunteerNeeds, row: Optional[Dict]) -> Dict:
    """One case-file field as this wording was read: the value in words, and the words behind it."""
    heard = bool(row) and row["how"] != NOT_STATED and row["interpreted"] is not None
    if not heard:
        # Heard, but not as a value the checks can use (a travel time, not miles): still missed.
        f = vol.requirement(row["field"]) if row and row["field"] in REQUIREMENT_FIELDS else None
        quote = f.quote if f else ""
        return {"text": "not as a value the checks can use" if quote else NOT_HEARD, "quote": quote,
                "how": row["how"] if quote else NOT_STATED, "verdict": "missed",
                "verdict_label": READING_LABELS["missed"]}
    field = row["field"]
    kind, _, name = field.partition(".")
    if kind == "preference":
        f = vol.preferences.get(name)
    elif kind == "credential":
        f = vol.credential(name)
    else:
        f = vol.requirement(field)
    verdict = _verdict(row, heard)
    return {"text": _fact_text(field, row["interpreted"]),
            "quote": f.quote if f else "",
            "how": row["how"], "verdict": verdict, "verdict_label": READING_LABELS[verdict]}


def _outcome(result: BrokerageResult) -> Dict:
    return {"recommended": [{"title": r.evaluation.opportunity.title,
                             "status": FEASIBILITY_LABELS[r.evaluation.feasibility.status]}
                            for r in result.recommendations],
            "excluded": [e.opportunity.title for e in result.excluded]}


def rephrasing_view(title: str, wordings: Dict[str, Dict]) -> Dict:
    """Two wordings of one case, each compared field by field with the case file (decision 01).

    `wordings` maps "original" and "rephrased" to {statement, result, check}, where `check` is the
    case-file comparison for that result's needs. Rows are matched by field, not position: a
    wording can hear a wish the other does not."""
    by_field = {k: {r["field"]: r for r in w["check"]["rows"]} for k, w in wordings.items()}
    fields = list(dict.fromkeys(f for rows in by_field.values() for f in rows))
    rows = []
    for field in fields:
        case_value = next(r[field]["case_file"] for r in by_field.values() if field in r)
        readings = {k: _reading(w["result"].needs, by_field[k].get(field)) for k, w in wordings.items()}
        if case_value is None and all(r["text"] == NOT_HEARD for r in readings.values()):
            continue
        rows.append({"field": field, "label": _fact_label(field),
                     "case_file": "not in the case file" if case_value is None
                     else _fact_text(field, case_value), **readings})
    return {"case": title, "rows": rows,
            "wordings": {k: {"statement": w["statement"],
                             "not_understood": w["result"].needs.unused,
                             "outcome": _outcome(w["result"])} for k, w in wordings.items()},
            "counts": {k: {v: sum(r[k]["verdict"] == v for r in rows) for v in READING_LABELS}
                       for k in wordings},
            "verdict_labels": READING_LABELS}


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
                        "concepts": {label(c): ph for c, ph in e.concepts.items()},
                        "concept_kinds": {label(c): concept_kind(c) for c in e.concepts}})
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
            "availability_text": (f"{value_text('days', days)}; {value_text('periods', periods)}"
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
        format_only = [e for e in result.not_relevant if e.relevance.level == FORMAT_ONLY_REL]
        nothing = [e for e in result.not_relevant if e.relevance.level != FORMAT_ONLY_REL]
        why += [f"{e.opportunity.title}: {format_only_reason(e)}." for e in format_only]
        if nothing:
            names = ", ".join(e.opportunity.title for e in nothing)
            why.append(f"The other opportunities ({names}) offer nothing the volunteer asked for.")
    return {"message": NO_RESULT, "why": why,
            "next_step": "A coordinator can talk through whether any constraint could change, "
                         "or look for opportunities outside this list."}


# ---- one payload per audience -----------------------------------------------------

# Short names for the four checks, in the order every table shows them.
CHECK_NAMES = dict(zip(STORY_CHECKS, ("Time", "Mode", "Distance", "Eligibility")))
# The practical checks a volunteer sees, in their words (decision 08). Eligibility is the coordinator's.
VOLUNTEER_CHECKS = {n: w for n, w in CHECK_NAMES.items() if n != "eligibility"}


def badge_tones() -> Dict[str, str]:
    """The tone of every badge label the server sends, built from the label constants themselves,
    so rewording a label on the server cannot leave its badge without a colour on the page."""
    by_status = {CONFIRMED: PASS, NEEDS_CHECKING: UNKNOWN, INFEASIBLE: FAIL}
    tones = {STATUS_LABELS[k]: t for k, t in by_status.items()}
    tones.update({FEASIBILITY_LABELS[k]: t for k, t in by_status.items()})
    tones.update({s.upper(): s for s in (PASS, FAIL, UNKNOWN)})
    tones.update({CHECK_SHOWN[k]: t for k, t in zip(CHECK_SHOWN, ("notlisted", PASS))})
    tones.update({FIT_LABELS[STRONG_REL]: "strong", FIT_LABELS[WEAK_REL]: "partial",
                  FIT_LABELS[NO_REL]: "nofit", FIT_LABELS[FORMAT_ONLY_REL]: "nofit",
                  MATCH_LABELS[NOT_RELEVANT]: "nofit"})
    tones.update({READING_LABELS[k]: t for k, t in
                  {"understood": PASS, "missed": UNKNOWN, "misread": FAIL}.items()})
    return tones


# What each kind of concept is called on the page, and each field of a listing's record.
CONCEPT_KIND_NAMES = {ACTIVITY: "Activity", FORMAT: "Format", AUDIENCE: "Who it supports"}
RECORD_FIELD_NAMES = {"involves": "Activity", "when_where": "When and where", "requirement": "Requirement"}


def display_labels() -> Dict[str, Any]:
    """Words the page shows beside server data, defined here once instead of again on the page."""
    return {"checks": CHECK_NAMES, "credentials": _CREDENTIAL_TEXT, "tones": badge_tones(),
            "concept_kinds": CONCEPT_KIND_NAMES, "record_fields": RECORD_FIELD_NAMES}


def kind_of_match(e: MatchEvaluation) -> str:
    """The brief's three kinds of result, in one sentence a volunteer can read: a strong fit, a weaker but
    viable option, or an unconfirmed role. Written from the match level, so it cannot disagree with it."""
    if e.match_level == RELEVANT_UNCERTAIN:
        names = [CHECK_NAMES.get(c.name, c.name).lower() for c in e.unknowns]
        return f"An unconfirmed role: it fits, but a coordinator must check the {' and '.join(names)} first."
    if e.match_level == WEAK_AND_FEASIBLE:
        missing = " or ".join(label(c) for c in e.missed)
        return ("A weaker but viable option: every check passed, but "
                + (f"it doesn't offer {missing}." if missing else "it matches less of what you asked for."))
    return "A strong fit: it matches what you asked for, and every check passed."


def _volunteer_rec(r: Recommendation) -> Dict:
    x = r.explanation
    by_name = {c.name: c for c in r.evaluation.checks}
    return {"rank": r.rank, "match_level": x.match_label, "title": r.evaluation.opportunity.title,
            "fit": x.fit_label, "status": x.status_label, "kind": kind_of_match(r.evaluation),
            "why": x.why, "when_where": x.when_where,
            # The same evidence as "why", as pairs the page can show compactly: their words and the
            # listing's, and what both mean. Labels only: no concept ids (NFR13).
            "links": [{"said": b.volunteer_said if b.from_words else "", "listing": b.listing_says,
                       "meaning": label(b.concept)} for b in r.evaluation.bridges.values()],
            "missing": [label(c) for c in r.evaluation.missed],
            "checks": [{"name": words, "result": by_name[n].status, "detail": by_name[n].detail}
                       for n, words in VOLUNTEER_CHECKS.items() if n in by_name],
            "confirmed": r.evaluation.feasibility.status == CONFIRMED,
            "confirmation": STATUS_LABELS[CONFIRMED] if r.evaluation.feasibility.status == CONFIRMED
            else "To be confirmed by a coordinator",
            "heading": x.volunteer_heading, "next_step": x.next_step}


def _coordinator_rec(r: Recommendation) -> Dict:
    e = r.evaluation
    return {"id": e.opportunity.id, "rank": r.rank, "title": e.opportunity.title,
            "match_level": e.match_level, "match_label": r.explanation.match_label,
            "confirmation": r.explanation.confirmation, "headline": r.explanation.headline,
            "fit": r.explanation.fit_label, "status": r.explanation.status_label,
            "relevance": e.relevance.level, "brief": to_jsonable(r.brief),
            "volunteer_sees": _volunteer_rec(r)}


def _excluded(e: MatchEvaluation) -> Dict:
    return {"id": e.opportunity.id, "title": e.opportunity.title, "status": FEASIBILITY_LABELS[INFEASIBLE],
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
        # The coordinator's "possible" and "ruled out" (infeasible) lists, the same rows the story shows (decision 08).
        "feasible_not_recommended": not_recommended_rows(result),
        "infeasible": ruled_out_rows(result),
    }
    if audience == "coordinator":
        # Organisational details only coordinators see, by role title. No other audience gets them (decision 08).
        base["restricted"] = {e.opportunity.title: dict(e.opportunity.restricted)
                              for e in result.evaluations if e.opportunity.restricted}
        return base
    base.update({"interpretation": interpretation_view(result.needs), "trace": trace(result),
                 "layers": layers_view(result), "controls": controls_state(result.needs),
                 "heard": heard_view(result.needs), "story": story_view(result),
                 "design_examples": design_examples(result)})
    return base
