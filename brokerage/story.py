"""How roles were found, checked and recommended, as plain-language rows, and why, when nothing could be."""
from __future__ import annotations

from typing import Any, Dict, List

from .concepts import is_activity, label
from .domain import BrokerageResult, MatchEvaluation, Recommendation
from .vocabulary import BASIS_NOT_LISTED, BASIS_VERIFIED, CONFIRMED, FORMAT_ONLY_REL, INFEASIBLE, NEEDS_CHECKING, PASS
from .wording import FIT_LABELS, MATCH_LABELS, STATUS_LABELS, ordinal


STORY_CHECKS = ("availability", "mode", "distance", "eligibility")
# What a check cell shows instead of PASS when the listing asks nothing, or a coordinator verified it.
CHECK_SHOWN = {BASIS_NOT_LISTED: "NONE LISTED", BASIS_VERIFIED: "VERIFIED"}
PRACTICAL_CHECKS = ("availability", "mode", "distance")


def _open_items(e: MatchEvaluation) -> List[str]:
    """What still blocks referral for this role, in words."""
    return [u.detail for u in e.uncertainties if u.blocks_referral]


def _quoted_evidence(e: MatchEvaluation) -> List[str]:
    return [f"\"{b.listing_says}\"" for b in e.bridges.values()]


# ---- how roles were found, checked and recommended ----------------------------------

def story_view(result: BrokerageResult) -> Dict[str, Any]:
    """Steps 2-6 of the story. Plain words, with no concept ids, stems or retriever internals."""
    cands = [e for e in result.evaluations if e.candidate]
    considered = [{"title": e.opportunity.title,
                   "because": [{"need": label(c), "you_said": e.bridges[c].volunteer_said,
                                "from_words": e.bridges[c].from_words,
                                "listing_says": e.bridges[c].listing_says}
                               for c in e.retrieval.shared if c in e.bridges]} for e in cands]
    not_considered = [{"title": e.opportunity.title,
                       "about": [label(c) for c in e.concepts] or ["nothing recognised"]}
                      for e in result.evaluations if not e.candidate]
    feasibility = [_feasibility_row(e, show_exclusions=bool(result.needs.avoid))
                   for e in result.evaluations]
    reasoning = [{"title": e.opportunity.title, "fit": FIT_LABELS[e.relevance.level],
                  "supported": [label(c) for c in e.bridges],
                  "not_supported": [label(c) for c in e.missed],
                  "conflicts": [f"wants {label(c.preferred)}, but the role involves {label(c.found)} "
                                f"(\"{c.listing_says}\")" for c in e.conflicts],
                  "evidence": _quoted_evidence(e),
                  "unknowns": _open_items(e),
                  "assumptions": e.assumptions,
                  "outcome": MATCH_LABELS[e.match_level]} for e in cands]
    recs = [_story_rec(r) for r in result.recommendations]
    excluded = ruled_out_rows(result)
    feasible_rest = not_recommended_rows(result)
    actions = [{"title": r.evaluation.opportunity.title, "status": r.explanation.status_label,
                "confirm": r.brief.confirm_before_referral}
               for r in result.recommendations if r.brief.confirm_before_referral]
    return {"considered": considered, "not_considered": not_considered,
            "feasibility": feasibility, "checks_outcome": checks_outcome(feasibility),
            "reasoning": reasoning, "recommendations": recs,
            "coordinator_actions": actions, "excluded": excluded, "feasible_not_recommended": feasible_rest}


def _story_rec(r: Recommendation) -> Dict[str, Any]:
    e, x, b = r.evaluation, r.explanation, r.brief
    by = {c.name: c for c in e.checks}
    return {"rank": r.rank, "title": e.opportunity.title, "fit": x.fit_label, "status": x.status_label,
            "evidence": x.evidence, "evidence_phrases": _quoted_evidence(e),
            "when_where": x.when_where,
            "practical": [{"check": n, "status": by[n].status.upper(), "detail": by[n].detail}
                          for n in PRACTICAL_CHECKS if n in by],
            "reason": x.why, "next_step": x.next_step,
            "open": _open_items(e),
            "conflicts": b.conflicts,
            "check_with_organisation": b.check_with_organisation,
            "ask_the_volunteer": b.ask_the_volunteer, "worth_confirming": b.worth_confirming,
            "why_considered": b.why_considered, "rank_reason": b.rank_reason,
            "eligibility": b.eligibility, "verdict": b.verdict}

def format_only_reason(e: MatchEvaluation) -> str:
    """Why a role that matches only format or audience is not recommended (the minimum bar)."""
    how = " and ".join(label(c) for c in e.bridges)
    return f"it matches how the volunteer wants to help ({how}), not what they asked to do"


def _why_not_recommended(e: MatchEvaluation) -> str:
    if e.relevance.level == FORMAT_ONLY_REL:
        return format_only_reason(e)
    if e.rank:
        return f"ranked {ordinal(e.rank)}, beyond the top three"
    return "feasible, but it offers nothing the volunteer asked for"


def ruled_out_rows(result: BrokerageResult) -> List[Dict[str, Any]]:
    """Every opportunity a hard requirement rules out, with the real reason (panel and coordinator)."""
    return [{"title": e.opportunity.title, "fit": FIT_LABELS[e.relevance.level],
             "status": STATUS_LABELS[e.feasibility.status],
             "reason": " ".join(c.detail for c in e.failures),
             "would_match": [label(c) for c in e.bridges]}
            for e in result.infeasible]


def not_recommended_rows(result: BrokerageResult) -> List[Dict[str, Any]]:
    """Possible, but outside the top recommendations, and why (panel and coordinator)."""
    return [{"title": e.opportunity.title, "fit": FIT_LABELS[e.relevance.level],
             "status": STATUS_LABELS[e.feasibility.status],
             "why_not": _why_not_recommended(e),
             "evidence": _quoted_evidence(e), "open": _open_items(e)}
            for e in result.feasible_not_recommended]


# The outcome of the checks, counted, in the order a reader wants it: what can go ahead first.
CHECK_OUTCOMES = ((CONFIRMED, "confirmed", "confirmed"), (NEEDS_CHECKING, "needs checking", "need checking"),
                  (INFEASIBLE, "ruled out", "ruled out"))


def checks_outcome(feasibility: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """"3 confirmed · 2 need checking · 2 ruled out": each status, how many roles have it, and those
    roles (title, result, and only what failed or is unknown), already in the order to show them."""
    out = []
    for code, one, many in CHECK_OUTCOMES:
        rows = [r for r in feasibility if r["status"] == code]
        if rows:
            out.append({"status": code, "count": len(rows), "label": one if len(rows) == 1 else many,
                        "roles": [{"title": r["title"], "result": r["result"], "problems": r["problems"]}
                                  for r in rows]})
    return out


def _feasibility_row(e: MatchEvaluation, show_exclusions: bool) -> Dict[str, Any]:
    """One role's row in "How each role was checked": the four checks, worst result shown."""
    cells: Dict[str, Any] = {n: None for n in STORY_CHECKS}
    for c in e.checks:
        if c.name in cells and (cells[c.name] is None or c.status != PASS):
            shown = CHECK_SHOWN.get(c.basis, c.status.upper())
            cells[c.name] = {"status": c.status.upper(), "shown": shown, "detail": c.detail}
    extra = [{"check": c.name, "status": c.status.upper(), "detail": c.detail}
             for c in e.checks if c.name not in STORY_CHECKS and (c.status != PASS or show_exclusions)]
    # Only what stopped or held up the role: a failed or unknown check, with its reason.
    problems = [{"check": n, "status": c["status"].lower(), "detail": c["detail"]}
                for n, c in cells.items() if c and c["status"] != PASS.upper()]
    problems += [{"check": x["check"], "status": x["status"].lower(), "detail": x["detail"]}
                 for x in extra if x["status"] != PASS.upper()]
    return {"title": e.opportunity.title, "checks": cells, "extra": extra, "problems": problems,
            "status": e.feasibility.status, "result": STATUS_LABELS[e.feasibility.status],
            "fit": FIT_LABELS[e.relevance.level], "considered": e.candidate}


# ---- when nothing can be recommended ----------------------------------------------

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
