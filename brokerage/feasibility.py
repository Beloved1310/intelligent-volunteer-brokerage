"""Stage 5: deterministic hard feasibility checks on every candidate (FR5).

Each check returns PASS, FAIL or UNKNOWN, names the volunteer fields and the
opportunity attributes it relied on (so a change between simulation steps can
be traced to its cause), and, when UNKNOWN, states the action a coordinator
must take before referral (FR10).

A missing fact on either side (the listing or the volunteer) is UNKNOWN,
never a pass.
"""
from __future__ import annotations

from typing import Dict, List

from .knowledge import label
from .domain import (CONFIRMED, DAY_NAMES, DERIVED, INFEASIBLE, FAIL, NEEDS_CHECKING, PASS, UNKNOWN,
                    ConstraintCheck, Feasibility, Opportunity, VolunteerNeeds, format_miles)

# Which time-of-day slots a volunteer's stated period covers.
PERIOD_COVERS = {"daytime": {"morning", "afternoon", "daytime"}, "morning": {"morning"},
                 "afternoon": {"afternoon"}, "evening": {"evening"}}

# Which volunteer credential satisfies which role requirement.
REQUIREMENT_TO_CREDENTIAL = {
    "verified_safeguarding_clearance": ("safeguarding_clearance", "verified safeguarding clearance"),
}


miles = format_miles


def _when(opp: Opportunity) -> str:
    day = opp.day or ""
    return f"{DAY_NAMES.get(day, day)} {opp.period}"


def check_availability(opp: Opportunity, vol: VolunteerNeeds) -> ConstraintCheck:
    uses, ou = ("days", "periods"), ("day", "period")
    if not opp.day or not opp.period:
        return ConstraintCheck("availability", UNKNOWN, "The listing does not record the day or time.",
                     uses, ou, "Ask the provider when the role takes place.",
                     confirm="when the role takes place")
    days, periods = vol.requirement("days"), vol.requirement("periods")
    missing = [n for n, f in (("days", days), ("times of day", periods)) if not f.known]
    if missing:
        what = " or ".join(missing)
        return ConstraintCheck("availability", UNKNOWN,
                     f"{_when(opp)}; the volunteer has not said which {what} they are free.",
                     uses, ou, f"Ask the volunteer which {what} they are free.",
                     confirm=f"which {what} the volunteer is free")
    if opp.day not in days.value:
        return ConstraintCheck("availability", FAIL,
                     f"{_when(opp)}: the volunteer is not free on {DAY_NAMES[opp.day]}s.", uses, ou)
    covered = set().union(*(PERIOD_COVERS[p] for p in periods.value)) if periods.value else set()
    if opp.period in covered:
        return ConstraintCheck("availability", PASS, f"{_when(opp)} is within the volunteer's availability.",
                     uses, ou)
    if opp.period == "daytime" and covered & {"morning", "afternoon"}:
        return ConstraintCheck("availability", UNKNOWN,
                     f"{_when(opp)}: the volunteer is free only in the "
                     f"{' and '.join(sorted(covered))}.", uses, ou,
                     "Confirm the session time with the provider.",
                     confirm="the session time with the provider")
    return ConstraintCheck("availability", FAIL,
                 f"{_when(opp)} is outside the volunteer's availability "
                 f"({', '.join(periods.value) or 'no times'}).", uses, ou)


def check_mode(opp: Opportunity, vol: VolunteerNeeds) -> ConstraintCheck:
    if not opp.mode:
        return ConstraintCheck("mode", UNKNOWN, "The listing does not say whether it is online or in person.",
                     ("online", "in_person"), ("mode",),
                     "Ask the provider whether the role is online or in person.",
                     confirm="whether the role is online or in person")
    text = "Online" if opp.mode == "online" else "In person"
    if opp.attr("mode").provenance == DERIVED:   # NFR2: never state a derived fact as the provider's
        text = (f"In person (derived from \"{opp.attr('mode').quote}\"; the listing does not "
                f"say so)")
    fact = vol.requirement(opp.mode)
    uses, ou = (opp.mode,), ("mode",)
    mode_word = "online" if opp.mode == "online" else "in person"
    if fact.value is True:
        return ConstraintCheck("mode", PASS, f"{text}, which the volunteer can do.", uses, ou)
    if fact.value is False:
        return ConstraintCheck("mode", FAIL, f"{text}, which the volunteer cannot do.", uses, ou)
    return ConstraintCheck("mode", UNKNOWN,
                 f"{text}; the volunteer has not said whether they can volunteer {mode_word}.",
                 uses, ou, f"Ask the volunteer whether they can volunteer {mode_word}.",
                 confirm=f"that the volunteer can volunteer {mode_word}")


def check_distance(opp: Opportunity, vol: VolunteerNeeds) -> ConstraintCheck:
    uses, ou = ("max_distance_miles",), ("distance_miles",)
    if opp.mode == "online":
        return ConstraintCheck("distance", PASS, "Online, so travel distance does not apply.", (), ("mode",))
    limit = vol.requirement("max_distance_miles")
    if opp.distance_miles is None:
        if limit.known:
            return ConstraintCheck("distance", UNKNOWN, "The listing does not record the distance.", uses, ou,
                         f"Confirm the venue is within the volunteer's {limit.value:g}-mile limit.",
                         confirm=f"the venue is within the volunteer's {limit.value:g}-mile limit")
        return ConstraintCheck("distance", UNKNOWN,
                     "Neither the listing's distance nor the volunteer's travel limit is known.",
                     uses, ou, "Find out the venue's distance and how far the volunteer can travel.",
                     confirm="the venue's distance and how far the volunteer can travel")
    if not limit.known:
        return ConstraintCheck("distance", UNKNOWN,
                     f"{miles(opp.distance_miles)} away; the volunteer has not given a travel limit.",
                     uses, ou, "Ask the volunteer how far they can travel.",
                     confirm="how far the volunteer can travel")
    if opp.distance_miles <= limit.value:
        return ConstraintCheck("distance", PASS,
                     f"{miles(opp.distance_miles)}, within the {limit.value:g}-mile limit.", uses, ou)
    return ConstraintCheck("distance", FAIL,
                 f"{miles(opp.distance_miles)}, beyond the {limit.value:g}-mile limit.", uses, ou)


def check_eligibility(opp: Opportunity, vol: VolunteerNeeds) -> List[ConstraintCheck]:
    ou = ("requirements",)
    if not opp.requirements:
        return [ConstraintCheck("eligibility", PASS,
                      "None listed: the listing states no additional requirement. This is not "
                      "proof that the organisation has no other checks.", (), ou,
                      basis="not_listed")]
    checks = []
    for r in opp.requirements:
        if r.startswith("unrecognised:"):
            text = r.split(":", 1)[1]
            checks.append(ConstraintCheck("eligibility", UNKNOWN,
                                f"The listing requires \"{text}\", which the system cannot check.",
                                (), ou, f"Check \"{text}\" with the provider and the volunteer.",
                                confirm=f"\"{text}\" with the provider and the volunteer"))
            continue
        cred, text = REQUIREMENT_TO_CREDENTIAL.get(r, (r, r.replace("_", " ")))
        uses = (f"credential.{cred}",)
        status = vol.credential(cred).value
        if status == "verified":
            checks.append(ConstraintCheck("eligibility", PASS,
                                f"Role requires {text}; a coordinator has verified it.", uses, ou,
                                basis="verified"))
        elif status == "not_held":
            checks.append(ConstraintCheck("eligibility", FAIL,
                                f"Role requires {text}; the volunteer does not hold it.", uses, ou))
        elif status == "claimed":
            checks.append(ConstraintCheck("eligibility", UNKNOWN,
                                f"Role requires {text}; the volunteer says they hold it, but it "
                                f"has not been verified.", uses, ou,
                                f"Verify the volunteer's {text} before referral.",
                                confirm=f"the volunteer's claimed {text.replace('verified ', '')} is valid"))
        elif status == "unknown":
            checks.append(ConstraintCheck("eligibility", UNKNOWN,
                                f"Role requires {text}; the volunteer does not know whether "
                                f"theirs is valid for this role. This needs confirmation; it "
                                f"does not mean they lack valid clearance.", uses, ou,
                                "Check whether the volunteer's existing clearance covers this "
                                "role, or start a new check, before referral.",
                                confirm=f"the volunteer's {text.replace('verified ', '')} is valid "
                                        f"for this role"))
        else:
            checks.append(ConstraintCheck("eligibility", UNKNOWN,
                                f"Role requires {text}; the volunteer has not mentioned it. "
                                f"That does not mean they lack it.", uses,
                                ou, f"Ask the volunteer whether they hold {text}.",
                                confirm=f"whether the volunteer holds {text}"))
    return checks


def check_exclusions(vol: VolunteerNeeds, concepts: Dict[str, List[str]]) -> ConstraintCheck:
    uses = tuple(f"avoid.{c}" for c in vol.avoid)
    for concept, pref in vol.avoid.items():
        if concept in concepts:
            return ConstraintCheck("exclusions", FAIL,
                         f"The volunteer ruled out {label(concept)} (\"{pref.evidence[0].quote}\"); "
                         f"the listing says \"{concepts[concept][0]}\".", uses)
    if not vol.avoid:
        return ConstraintCheck("exclusions", PASS, "The volunteer has not ruled out any kind of activity.",
                     uses)
    return ConstraintCheck("exclusions", PASS, "Involves nothing the volunteer ruled out.", uses)


def run_checks(opp: Opportunity, vol: VolunteerNeeds, concepts: Dict[str, List[str]]) -> List[ConstraintCheck]:
    return [check_availability(opp, vol), check_mode(opp, vol), check_distance(opp, vol),
            *check_eligibility(opp, vol), check_exclusions(vol, concepts)]


def feasibility(checks: List[ConstraintCheck]) -> str:
    statuses = {c.status for c in checks}
    if FAIL in statuses:
        return INFEASIBLE
    return NEEDS_CHECKING if UNKNOWN in statuses else CONFIRMED


def check_feasibility(opp: Opportunity, vol: VolunteerNeeds,
                      concepts: Dict[str, List[str]]) -> Feasibility:
    """Stage: feasibility. Deterministic; knows nothing about relevance or ranking."""
    checks = run_checks(opp, vol, concepts)
    return Feasibility(feasibility(checks), checks)
