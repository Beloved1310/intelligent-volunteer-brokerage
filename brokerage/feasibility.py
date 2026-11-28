"""Stages 5-7: hard feasibility checks, run before any fit ranking.

Each check returns PASS, FAIL or UNKNOWN and names the profile fields it used,
so a change between simulation steps can be traced back to its cause.
A missing fact on either side (the listing or the volunteer) is UNKNOWN,
never a pass.
"""
from __future__ import annotations

from typing import Dict, List

from .knowledge import label
from .model import DAY_NAMES, FAIL, PASS, UNKNOWN, Check, Opportunity, VolunteerProfile

# Which time-of-day slots a volunteer's stated period covers.
PERIOD_COVERS = {"daytime": {"morning", "afternoon", "daytime"}, "morning": {"morning"},
                 "afternoon": {"afternoon"}, "evening": {"evening"}}

# Which volunteer credential satisfies which role requirement.
REQUIREMENT_TO_CREDENTIAL = {
    "verified_safeguarding_clearance": ("safeguarding_clearance", "verified safeguarding clearance"),
}


def miles(n: float) -> str:
    return f"{n:g} mile" + ("" if n == 1 else "s")


def _when(opp: Opportunity) -> str:
    return f"{DAY_NAMES.get(opp.day, opp.day)} {opp.period}"


def check_availability(opp: Opportunity, vol: VolunteerProfile) -> Check:
    uses = ("days", "periods")
    if not opp.day or not opp.period:
        return Check("availability", UNKNOWN, "The listing does not record the day or time.", uses)
    days, periods = vol.fact("days"), vol.fact("periods")
    missing = [n for n, f in (("days", days), ("times of day", periods)) if not f.known]
    if missing:
        return Check("availability", UNKNOWN,
                     f"{_when(opp)}; the volunteer has not said which {' or '.join(missing)} "
                     f"they are free.", uses)
    if opp.day not in days.value:
        return Check("availability", FAIL,
                     f"{_when(opp)}: the volunteer is not free on {DAY_NAMES[opp.day]}s.", uses)
    covered = set().union(*(PERIOD_COVERS[p] for p in periods.value)) if periods.value else set()
    if opp.period in covered:
        return Check("availability", PASS, f"{_when(opp)} is within the volunteer's availability.",
                     uses)
    if opp.period == "daytime" and covered & {"morning", "afternoon"}:
        return Check("availability", UNKNOWN,
                     f"{_when(opp)}: the volunteer is free only in the "
                     f"{' and '.join(sorted(covered))}; confirm the session time.", uses)
    return Check("availability", FAIL,
                 f"{_when(opp)} is outside the volunteer's availability "
                 f"({', '.join(periods.value) or 'no times'}).", uses)


def check_mode(opp: Opportunity, vol: VolunteerProfile) -> Check:
    if not opp.mode:
        return Check("mode", UNKNOWN, "The listing does not say whether it is online or in person.",
                     ("online", "in_person"))
    text = "Online" if opp.mode == "online" else "In person"
    fact = vol.fact(opp.mode)
    if fact.value is True:
        return Check("mode", PASS, f"{text}, which the volunteer can do.", (opp.mode,))
    if fact.value is False:
        return Check("mode", FAIL, f"{text}, which the volunteer cannot do.", (opp.mode,))
    return Check("mode", UNKNOWN,
                 f"{text}; the volunteer has not said whether they can volunteer "
                 f"{text.lower()}.", (opp.mode,))


def check_distance(opp: Opportunity, vol: VolunteerProfile) -> Check:
    uses = ("max_distance_miles",)
    if opp.mode == "online":
        return Check("distance", PASS, "Online, so travel distance does not apply.", ())
    limit = vol.fact("max_distance_miles")
    if opp.distance_miles is None:
        tail = f"; confirm the venue is within {miles(limit.value)}" if limit.known else ""
        return Check("distance", UNKNOWN, f"The listing does not record the distance{tail}.", uses)
    if not limit.known:
        return Check("distance", UNKNOWN,
                     f"{miles(opp.distance_miles)} away; the volunteer has not given a travel "
                     f"limit.", uses)
    if opp.distance_miles <= limit.value:
        return Check("distance", PASS,
                     f"{miles(opp.distance_miles)}, within the {limit.value:g}-mile limit.", uses)
    return Check("distance", FAIL,
                 f"{miles(opp.distance_miles)}, beyond the {limit.value:g}-mile limit.", uses)


def check_eligibility(opp: Opportunity, vol: VolunteerProfile) -> List[Check]:
    if not opp.requirements:
        return [Check("eligibility", PASS,
                      "The listing states no extra requirement (this is not proof that none "
                      "exists).")]
    checks = []
    for r in opp.requirements:
        cred, text = REQUIREMENT_TO_CREDENTIAL.get(r, (r, r.replace("_", " ")))
        uses = (f"credential.{cred}",)
        status = vol.credential(cred).value
        if status == "verified":
            checks.append(Check("eligibility", PASS,
                                f"Role requires {text}; a coordinator has verified it.", uses))
        elif status == "not_held":
            checks.append(Check("eligibility", FAIL,
                                f"Role requires {text}; the volunteer does not hold it.", uses))
        elif status == "claimed":
            checks.append(Check("eligibility", UNKNOWN,
                                f"Role requires {text}; the volunteer says they hold it, but it "
                                f"has not been verified. Verify before referral.", uses))
        elif status == "unknown":
            checks.append(Check("eligibility", UNKNOWN,
                                f"Role requires {text}; the volunteer does not know whether "
                                f"theirs is valid for this role. Confirm before referral.", uses))
        else:
            checks.append(Check("eligibility", UNKNOWN,
                                f"Role requires {text}; the volunteer has not mentioned it. "
                                f"Confirm before referral.", uses))
    return checks


def check_exclusions(opp: Opportunity, vol: VolunteerProfile,
                     concepts: Dict[str, List[str]]) -> Check:
    uses = tuple(f"avoid.{c}" for c in vol.avoid)
    for concept, pref in vol.avoid.items():
        if concept in concepts:
            return Check("exclusions", FAIL,
                         f"The volunteer ruled out {label(concept)} (\"{pref.evidence[0].quote}\"); "
                         f"the listing says \"{concepts[concept][0]}\".", uses)
    if not vol.avoid:
        return Check("exclusions", PASS, "The volunteer has not ruled out any kind of activity.",
                     uses)
    return Check("exclusions", PASS, "Involves nothing the volunteer ruled out.", uses)


def run_checks(opp: Opportunity, vol: VolunteerProfile, concepts: Dict[str, List[str]]) -> List[Check]:
    return [check_availability(opp, vol), check_mode(opp, vol), check_distance(opp, vol),
            *check_eligibility(opp, vol), check_exclusions(opp, vol, concepts)]


def feasibility(checks: List[Check]) -> str:
    statuses = {c.status for c in checks}
    if FAIL in statuses:
        return "excluded"
    return "unconfirmed" if UNKNOWN in statuses else "confirmed"
