"""Format results for volunteers, coordinators and the demo panel."""
from __future__ import annotations

from typing import Any, Dict

from .concepts import ACTIVITY, AUDIENCE, FORMAT, label
from .decision_support import DECISION_NOTE
from .domain import (CONFIRMED, FAIL, FEASIBILITY_LABELS, FIT_LABELS, FORMAT_ONLY_REL, INFEASIBLE,
                     MATCH_LABELS, NEEDS_CHECKING, NO_REL, NOT_RELEVANT, PASS, RELEVANT_UNCERTAIN,
                     STATUS_LABELS, STRONG_REL, UNKNOWN, WEAK_AND_FEASIBLE, WEAK_REL, BrokerageResult,
                     MatchEvaluation, Recommendation, to_jsonable)
from .heard import controls_state, heard_view, interpretation_view, volunteer_summary
from .inspection import design_examples, layers_view, trace
from .rephrasing import READING_LABELS
from .story import CHECK_SHOWN, STORY_CHECKS, no_result_view, not_recommended_rows, ruled_out_rows, story_view
from .wording import CREDENTIAL_TEXT


AUDIENCES = ("volunteer", "coordinator", "panel")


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
    return {"checks": CHECK_NAMES, "credentials": CREDENTIAL_TEXT, "tones": badge_tones(),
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
