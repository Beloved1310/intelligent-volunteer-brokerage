"""What changed between two steps: for the volunteer, the panel and the coordinator."""
from __future__ import annotations

from typing import Any, Dict

from .concepts import label
from .domain import (AVOID_PREFIX, CRED_VERIFIED, CREDENTIAL_PREFIX, FORMAT_ONLY_REL, NO_REL,
                     PREFERENCE_PREFIX, BrokerageResult, fit_text, format_miles, ordinal, status_text)
from .ranking import MAX_RECOMMENDATIONS, POLICIES
from .story import format_only_reason
from .wording import value_text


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
                       f"{fit_text(a.relevance.level)}, "
                       f"{status_text(a.feasibility.status)}.")
        else:
            why.append(f"{a.opportunity.title} moved into the top three because a role above it "
                       f"dropped out. Nothing about it changed "
                       f"({fit_text(a.relevance.level)}, "
                       f"{status_text(a.feasibility.status)}).")
    for i in now_ids:
        if i in prev_ids:
            b, a = before.by_id(i), after.by_id(i)
            if b.rank != a.rank or b.feasibility.status != a.feasibility.status:
                change = (f"now {status_text(a.feasibility.status)}"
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
