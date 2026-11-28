"""Stage: coordinator decision support. "What do I need to know before I act?"

Builds a CoordinatorBrief for each recommendation from the separate parts of
its MatchEvaluation:
- relevance       why it matched, which preferences it satisfies, conflicts
- feasibility     every check with PASS / FAIL / UNKNOWN (UNKNOWN shown as "Needs confirmation")
- uncertainty     outstanding facts, assumptions, and the action that resolves each
- ranking         why it sits above the next role
- evidence        what the record says, kept apart from what the system derived

It suggests; it does not decide. The verdicts and the decision note leave the
referral to the coordinator (NFR10).
"""
from __future__ import annotations

from typing import Dict, List

from .domain import (CONFIRMED, DERIVED, FAIL, INFEASIBLE, UNKNOWN, CoordinatorBrief,
                     MatchEvaluation, VolunteerNeeds)
from .knowledge import label

DECISION_NOTE = ("This is decision support. The coordinator decides whether to refer, after "
                 "completing the actions listed.")
NEEDS_CONFIRMATION = "Needs confirmation"


def score_breakdown(e: MatchEvaluation, vol: VolunteerNeeds) -> Dict:
    """The fit score is never shown without its parts (NFR1)."""
    total = sum(p.weight for p in vol.preferences.values()) or 1.0
    parts = [{"preference": label(c), "weight": p.weight, "supported": c in e.bridges,
              "contributes": round(p.weight / total, 2) if c in e.bridges else 0.0}
             for c, p in vol.preferences.items()]
    sentence = " + ".join(f"{x['preference']} {x['weight']:g}/{total:g}" for x in parts
                          if x["supported"]) or "no preference supported"
    return {"score": e.score, "total_weight": total, "parts": parts,
            "explained": f"{e.score:.2f} = {sentence}"}


def eligibility_status(e: MatchEvaluation) -> str:
    checks = [c for c in e.checks if c.name == "eligibility"]
    if any(c.status == FAIL for c in checks):
        return "Not eligible"
    if any(c.status == UNKNOWN for c in checks):
        return NEEDS_CONFIRMATION
    if e.opportunity.requirements:
        return "Confirmed by a coordinator"
    return "No requirement listed (not proof that none exists)"


def verdict(e: MatchEvaluation) -> str:
    if e.feasibility.status == INFEASIBLE:
        return "Not suitable: a hard requirement is not met"
    if e.feasibility.status == CONFIRMED:
        return ("Discuss with the volunteer before referring" if e.conflicts
                else "No checks outstanding: ready for the coordinator to refer")
    return "Needs confirmation before referral"


def why_considered(e: MatchEvaluation, vol: VolunteerNeeds) -> str:
    """Why retrieval put it forward, in the words of both sides (not the volunteer's summary)."""
    parts = []
    for c in e.retrieval.shared:
        b = e.bridges.get(c)
        if b:
            parts.append(f"{label(c)} ({b.volunteer_side()}; the activity "
                         f"description says \"{b.listing_says}\")")
    if not parts:
        return e.retrieval.reason
    return "Considered because it offers " + " and ".join(parts) + ". The title alone was not used."


def confirm_list(e: MatchEvaluation) -> List[str]:
    out = [u.confirm for u in e.uncertainties if u.blocks_referral and u.confirm]
    out += [f"with the volunteer that {label(c.found)} is acceptable, since they asked for "
            f"{label(c.preferred)}" for c in e.conflicts]
    return out


def _as_instruction(confirm: str, for_volunteer: bool) -> str:
    text = confirm
    if for_volunteer:
        text = text.replace("that the volunteer ", "that they ").replace("the volunteer's ", "their ")
        text = text.replace("whether the volunteer ", "whether they ")
    return f"Confirm {text}."


def who_to_ask(e: MatchEvaluation) -> Dict[str, List[str]]:
    """Split what must happen before referral by who can resolve it, as complete instructions."""
    org = [_as_instruction(u.confirm, False) for u in e.uncertainties
           if u.blocks_referral and u.confirm and u.side == "listing"]
    vol = [_as_instruction(u.confirm, True) for u in e.uncertainties
           if u.blocks_referral and u.confirm and u.side == "volunteer"]
    vol += [f"Ask whether they are flexible about {label(c.found)}: they asked for "
            f"{label(c.preferred)}, which is a preference, not a requirement." for c in e.conflicts]
    worth = [u.detail for u in e.uncertainties if not u.blocks_referral]
    return {"organisation": org, "volunteer": vol, "worth_confirming": worth}


def brief(e: MatchEvaluation, vol: VolunteerNeeds) -> CoordinatorBrief:
    conflicts = [f"The volunteer prefers {label(c.preferred)}, but the role involves "
                 f"{label(c.found)} (the listing says \"{c.listing_says}\")." for c in e.conflicts]
    actions = [u.action for u in e.uncertainties if u.blocks_referral and u.action]
    actions += [f"Discuss with the volunteer: the role involves {label(c.found)}, not "
                f"{label(c.preferred)}." for c in e.conflicts]
    derived = [f"{k} = {a.value} (from \"{a.quote}\")" for k, a in e.opportunity.attributes.items()
               if a.provenance == DERIVED]
    derived += [f"{label(c)} (from \"{ph[0]}\")" for c, ph in e.concepts.items()]
    return CoordinatorBrief(
        verdict=verdict(e),
        eligibility=eligibility_status(e),
        why_matched=[f"{label(b.concept)}: {b.volunteer_side()}, the listing "
                     f"says \"{b.listing_says}\"" for b in e.bridges.values()],
        preferences_satisfied=[label(c) for c in e.bridges],
        preferences_not_satisfied=[label(c) for c in e.missed],
        checks=[{"check": c.name, "status": c.status, "detail": c.detail,
                 "display": NEEDS_CONFIRMATION if c.status == UNKNOWN else c.status.upper()}
                for c in e.checks],
        outstanding=[u.detail for u in e.uncertainties if u.blocks_referral],
        conflicts=conflicts,
        assumptions=e.assumptions,
        actions=actions,
        score_explained=score_breakdown(e, vol)["explained"],
        rank_reason=e.ranking.reason if e.ranking else "",
        confirm_before_referral=confirm_list(e),
        check_with_organisation=who_to_ask(e)["organisation"],
        ask_the_volunteer=who_to_ask(e)["volunteer"],
        worth_confirming=who_to_ask(e)["worth_confirming"],
        why_considered=why_considered(e, vol),
        resolvable_credentials=sorted({u.split(".", 1)[1] for c in e.unknowns for u in c.uses
                                       if u.startswith("credential.")}),
        record_says=dict(e.opportunity.record),
        system_derived=derived,
        decision_note=DECISION_NOTE,
    )
