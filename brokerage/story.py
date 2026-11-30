"""Format a brokerage run as a plain-language walk-through for the demo."""
from __future__ import annotations

from typing import Any, Dict, List

from .decision_support import DECISION_NOTE
from .domain import (CONFIRMED, NEEDS_CHECKING, INFEASIBLE, ordinal, BASIS_NOT_LISTED, BASIS_VERIFIED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN,
                     CRED_VERIFIED, CREDENTIAL_PREFIX, DERIVED, FAIL, FIT_LABELS, INFERRED, MATCH_LABELS,
                     FORMAT_ONLY_REL, NO_REL, PASS, PREFERENCE_PREFIX, AVOID_PREFIX, RELEVANT_UNCERTAIN, STATUS_LABELS, UNCONFIRMED_CREDENTIALS,
                     UNKNOWN, BrokerageResult, MatchEvaluation, Recommendation, VolunteerNeeds, format_miles)
from .concepts import is_activity, label
from .ranking import MAX_RECOMMENDATIONS, POLICIES
from .wording import FIELD_LABELS, availability_phrase, source_text, value_text

STORY_CHECKS = ("availability", "mode", "distance", "eligibility")
# What a check cell shows instead of PASS when the listing asks nothing, or a coordinator verified it.
CHECK_SHOWN = {BASIS_NOT_LISTED: "NONE LISTED", BASIS_VERIFIED: "VERIFIED"}
PRACTICAL_CHECKS = ("availability", "mode", "distance")


def _open_items(e: MatchEvaluation) -> List[str]:
    """What still blocks referral for this role, in words."""
    return [u.detail for u in e.uncertainties if u.blocks_referral]


def _quoted_evidence(e: MatchEvaluation) -> List[str]:
    return [f"\"{b.listing_says}\"" for b in e.bridges.values()]


# ---- what the broker heard ---------------------------------------------------------

def _mode_phrase(vol: VolunteerNeeds) -> Dict[str, str]:
    on, ip = vol.requirement("online"), vol.requirement("in_person")
    words = {(True, True): "online or in person", (True, False): "online only",
             (False, True): "in person only", (False, False): "neither online nor in person",
             (True, None): "online (in person not stated)", (None, True): "in person (online not stated)",
             (False, None): "not online (in person not stated)",
             (None, False): "not in person (online not stated)", (None, None): "not stated"}
    note = "In person is assumed from the travel limit." if ip.source == INFERRED else ""
    note = " ".join(f.note for f in (on, ip) if f.conflict) or note
    return {"value": words[(on.value, ip.value)].replace("not stated", "unclear")
            if on.conflict or ip.conflict else words[(on.value, ip.value)], "note": note,
            "kind": "inferred" if ip.source == INFERRED else ("missing" if on.value is None and ip.value is None
                                                              else "supplied")}


# When a statement has words but none the broker recognises: say so, and say what it can read.
HEARD_NOTHING = ("We couldn't find anything we recognise in this. Try saying when you're free, whether you "
                 "can volunteer online or in person, how far you can travel, and what you'd like to do.")
HEARD_NO_CHANGE = ("We couldn't find a change we recognise in this, so nothing changed. Try saying what is "
                   "different, for example \"I can no longer volunteer online\".")


def nothing_heard(vol: VolunteerNeeds) -> str:
    """The message for a statement no rule could read, or "" when something was understood."""
    if not vol.heard_nothing:
        return ""
    return HEARD_NO_CHANGE if len(vol.statements) > 1 else HEARD_NOTHING


def heard_view(vol: VolunteerNeeds) -> Dict[str, List[Dict[str, str]]]:
    """Step 1, 'What we heard': requirements (decide feasibility) vs preferences (rank only)."""
    def quote(r):
        return r.evidence[0].quote if r.evidence and r.evidence[0].quote else ""

    days, periods = vol.requirement("days"), vol.requirement("periods")
    dist = vol.requirement("max_distance_miles")
    mode = _mode_phrase(vol)
    cred = vol.credential("safeguarding_clearance")
    elig = {CRED_UNKNOWN: "safeguarding status unknown",
            CRED_CLAIMED: "says they hold safeguarding clearance (not verified)",
            CRED_VERIFIED: "safeguarding clearance verified", CRED_NOT_HELD: "no safeguarding clearance",
            None: "nothing stated"}[cred.value]
    reqs = [
        {"id": "availability", "label": "Availability", "value": availability_phrase(days.value, periods.value),
         "kind": "missing" if not (days.known or periods.known) else "supplied",
         "quote": " / ".join(q for q in (quote(days), quote(periods)) if q),
         "note": " ".join(f.note for f in (days, periods) if f.conflict)},
        {"id": "mode", "label": "Mode", **mode, "quote": quote(vol.requirement("online"))},
        {"id": "distance", "label": "Maximum travel",
         "value": format_miles(dist.value) if dist.known
         else ("a travel time, not miles" if dist.evidence else "not stated"),
         "kind": "supplied" if dist.known else "missing", "quote": quote(dist), "note": dist.note},
        {"id": "eligibility", "label": "Eligibility", "value": elig,
         "kind": "missing" if cred.value is None or cred.value in UNCONFIRMED_CREDENTIALS else "supplied",
         "quote": quote(cred), "note": cred.note},
    ]
    reqs += [{"id": f"avoid.{k}", "label": "Rules out", "value": label(k), "kind": "supplied",
              "quote": quote(p), "note": ""} for k, p in vol.avoid.items()]
    sources = {"availability": [days, periods],
               "mode": [vol.requirement("online"), vol.requirement("in_person")],
               "distance": [dist], "eligibility": [cred]}
    for r in reqs:   # "id" is stable for the interface; "label" is wording and may change
        r["source"] = source_text(sources.get(r["id"], []))
    prefs = []
    for k, p in vol.preferences.items():
        kind_label = ("Activity" if p.weight >= 1 else "Interest") if is_activity(k) else "Prefers"
        notes = (["if possible"] if p.weight < 1 else []) + \
                (["a skill they report having"] if any("skill" in e.context.lower()
                                                       for e in p.evidence) else [])
        prefs.append({"label": kind_label, "value": label(k), "kind": "derived", "quote": quote(p),
                      "note": "; ".join(notes), "concept": k, "weight": p.weight,
                      "source": source_text([p])})
    raw = {"days": list(days.value) if days.known else None,
           "periods": list(periods.value) if periods.known else None,
           "online": vol.requirement("online").value, "in_person": vol.requirement("in_person").value,
           "max_distance_miles": dist.value, "safeguarding_clearance": cred.value}
    return {"requirements": reqs, "preferences": prefs, "not_understood": vol.unused,
            "nothing_heard": nothing_heard(vol), "raw": raw}


# ---- how roles were found, checked and recommended ----------------------------------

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
            "feasibility": feasibility, "checks_outcome": checks_outcome(feasibility), "reasoning": reasoning, "recommendations": recs,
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


# ---- the transition: previous vs new, and why ----------------------------------------

def _change_sentence(field: str, before, after, policy_labels, you: bool = True) -> str:
    """One changed fact as a sentence, to the volunteer ("You can…") or about them ("The volunteer can…")."""
    sub, poss = ("You", "Your") if you else ("The volunteer", "The volunteer's")
    if field in ("online", "in_person"):
        how = "online" if field == "online" else "in person"
        return {False: f"{sub} can no longer volunteer {how}.", True: f"{sub} can now volunteer {how}.",
                None: f"Whether {'you' if you else 'the volunteer'} can volunteer {how} "
                      f"is no longer known."}[after]
    if field == "max_distance_miles":
        return (f"{sub} can now travel up to {format_miles(after)}." if after is not None
                else f"{poss} travel limit is no longer known.")
    if field in ("days", "periods"):
        return f"{poss} {'days' if field == 'days' else 'times'} changed to {value_text(field, after)}."
    if field.startswith(CREDENTIAL_PREFIX):
        name = label(field[len(CREDENTIAL_PREFIX):]).lower()
        return (f"{poss} {name} has been verified by a coordinator." if after == CRED_VERIFIED
                else f"{poss} {name} is now recorded as {str(after).replace('_', ' ')}.")
    if field.startswith(PREFERENCE_PREFIX):
        name = label(field[len(PREFERENCE_PREFIX):])
        return (f"{sub} now asked for {name}." if after is not None
                else f"{sub} no longer asked for {name}.")
    if field.startswith(AVOID_PREFIX):
        return f"{sub} {'have' if you else 'has'} ruled out {label(field[len(AVOID_PREFIX):])}."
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
        a = after.by_id(i)
        if a.failures:
            why.append(f"{a.opportunity.title} dropped out. It is still relevant, but no longer possible. "
                       f"{a.failures[0].detail}")
        elif a.relevance.level == NO_REL:
            why.append(f"{a.opportunity.title} dropped out: it no longer matches anything asked for.")
        elif a.relevance.level == FORMAT_ONLY_REL:
            why.append(f"{a.opportunity.title} dropped out: {format_only_reason(a)}.")
        else:
            why.append(f"{a.opportunity.title} moved below the top three (now {ordinal(a.rank)}).")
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
                why.append(f"{a.opportunity.title} moved from {ordinal(b.rank)} to {ordinal(a.rank)}"
                           + (f" ({change})" if change else "") + ".")
    if not why:
        why.append("The recommendations did not change: no recommended role depended on what "
                   "changed.")
    return {"headline": "Your circumstances changed.", "what_changed": what,
            "previous": rows(before), "now": rows(after), "why": why}


# One line for the coordinator when the request changes after a step (decision 08).
UPDATE_HEADLINES = {"describe": "Updated request:", "correct": "Corrected:",
                    "verify_credential": "Clearance recorded:", "set_availability": "Availability changed:",
                    "set_policy": "Ranking changed:"}


def _place(e) -> str:
    """Where a role stood: its place on the shortlist, ruled out, or neither."""
    if e.rank and e.rank <= MAX_RECOMMENDATIONS:
        return ordinal(e.rank)
    if e.failures:
        return "ruled out"
    return "possible" if e.rank else "not matched"


def coordinator_update(before: BrokerageResult, after: BrokerageResult, changes: Dict[str, Any],
                       action: str) -> Dict[str, Any]:
    """The change in one line for the coordinator, about the volunteer rather than to them, and where
    each moved role stood before. The list itself shows the new order and the reasons."""
    policy_labels = {k: v["label"] for k, v in POLICIES.items()}
    what = [_change_sentence(k, v["before"], v["after"], policy_labels, you=False)
            for k, v in changes["fields_changed"].items()]
    if changes.get("policy"):
        what.append(_change_sentence("policy", None, changes["policy"]["after"], policy_labels))
    was = {}
    for role in changes["roles"]:
        b, a = before.by_id(role["id"]), after.by_id(role["id"])
        if _place(b) != _place(a):
            was[a.opportunity.title] = f"was {_place(b)}"
    return {"headline": UPDATE_HEADLINES.get(action, "Changed:"), "what_changed": what, "was": was}


# ---- demonstration: live examples for each design decision ------------------------

def design_examples(result: BrokerageResult) -> Dict[str, List[str]]:
    """Concrete instances, from this run, of each design decision the demo explains."""
    vol, evs = result.needs, result.evaluations
    cands = [e for e in evs if e.candidate]
    heard = heard_view(vol)
    hard = [f"{r['label']}: {r['value']}" for r in heard["requirements"]]
    soft = [f"{r['label']}: {r['value']}" + (f" ({r['note']})" if r["note"] else "")
            for r in heard["preferences"]]
    counts = {s: sum(c.status == s for e in cands for c in e.checks) for s in (PASS, FAIL, UNKNOWN)}
    first = {s: next((f"{e.opportunity.title}: {c.detail}" for e in cands for c in e.checks
                      if c.status == s and c.name != "exclusions"), None) for s in (FAIL, UNKNOWN)}
    rel_infeasible = [f"{e.opportunity.title}: relevant ({FIT_LABELS[e.relevance.level].lower()}), but not "
                      f"possible ({e.failures[0].detail})" for e in result.excluded]
    rel_uncertain = [f"{e.opportunity.title}: {FIT_LABELS[e.relevance.level].lower()}, but needs confirmation "
                     f"({e.unknowns[0].detail})" for e in cands if e.match_level == RELEVANT_UNCERTAIN]
    inferred = [f"Volunteer: {FIELD_LABELS[k].lower()} ({value_text(k, r.value)}) was inferred from "
                f"\"{r.evidence[0].quote}\", not said" for k, r in vol.requirements.items()
                if r.source == INFERRED]
    derived = [f"Listing: {e.opportunity.title} is assumed in person from "
               f"\"{e.opportunity.attr('mode').quote}\"; the record never says so"
               for e in evs if e.opportunity.attr("mode").provenance == DERIVED][:2]
    confirm = [f"{r.evaluation.opportunity.title}: before referral, confirm {c}"
               for r in result.recommendations for c in r.brief.confirm_before_referral]
    return {
        "hard_vs_preferences": [f"Requirements (decide what is possible): {'; '.join(hard)}",
                                f"Preferences (decide what fits best): {'; '.join(soft) or 'none stated'}"],
        "pass_fail_unknown": [f"Across {len(cands)} candidates: {counts[PASS]} PASS, {counts[FAIL]} FAIL, "
                              f"{counts[UNKNOWN]} UNKNOWN checks."]
                             + [f"Example {s.upper()}: {first[s]}" for s in (FAIL, UNKNOWN) if first[s]],
        "relevance_vs_feasibility": (rel_infeasible + rel_uncertain) or
                                    ["In this run every relevant role is also possible."],
        "evidence_vs_inference": (inferred + derived) or ["Nothing in this run was inferred or derived."],
        "human_confirmation": (confirm or ["Nothing to confirm: every recommendation is confirmed."])
                              + [DECISION_NOTE],
    }
