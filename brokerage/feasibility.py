"""Check availability, delivery mode, distance, eligibility and exclusions."""
from __future__ import annotations

from typing import Dict, List

from .knowledge import label
from .domain import (BASIS_NOT_LISTED, BASIS_VERIFIED, CONFIRMED, CRED_CLAIMED, CRED_NOT_HELD,
                     CRED_UNKNOWN, CRED_VERIFIED, CREDENTIAL_PREFIX, DAY_NAMES, DERIVED, FAIL,
                     INFEASIBLE, NEEDS_CHECKING, PASS, UNKNOWN, UNRECOGNISED, ConstraintCheck,
                     Feasibility, Opportunity, VolunteerNeeds, format_miles)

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


# ---- availability ------------------------------------------------------------------

def check_availability(opp: Opportunity, vol: VolunteerNeeds) -> ConstraintCheck:
    def result(status, detail, action="", confirm=""):
        return ConstraintCheck("availability", status, detail, ("days", "periods"), ("day", "period"),
                               action, confirm)

    if not opp.day or not opp.period:
        return result(UNKNOWN, "The listing does not record the day or time.",
                      "Ask the provider when the role takes place.", "when the role takes place")
    days, periods = vol.requirement("days"), vol.requirement("periods")
    missing = [n for n, f in (("days", days), ("times of day", periods)) if not f.known]
    if missing:
        what = " or ".join(missing)
        return result(UNKNOWN, f"{_when(opp)}; the volunteer has not said which {what} they are free.",
                      f"Ask the volunteer which {what} they are free.",
                      f"which {what} the volunteer is free")
    if opp.day not in days.value:
        return result(FAIL, f"{_when(opp)}: the volunteer is not free on {DAY_NAMES[opp.day]}s.")
    covered = set().union(*(PERIOD_COVERS[p] for p in periods.value)) if periods.value else set()
    if opp.period in covered:
        return result(PASS, f"{_when(opp)} is within the volunteer's availability.")
    if opp.period == "daytime" and covered & {"morning", "afternoon"}:
        return result(UNKNOWN, f"{_when(opp)}: the volunteer is free only in the "
                               f"{' and '.join(sorted(covered))}.",
                      "Confirm the session time with the provider.",
                      "the session time with the provider")
    return result(FAIL, f"{_when(opp)} is outside the volunteer's availability "
                        f"({', '.join(periods.value) or 'no times'}).")


# ---- delivery mode -----------------------------------------------------------------

def check_mode(opp: Opportunity, vol: VolunteerNeeds) -> ConstraintCheck:
    if not opp.mode:
        return ConstraintCheck("mode", UNKNOWN,
                               "The listing does not say whether it is online or in person.",
                               ("online", "in_person"), ("mode",),
                               "Ask the provider whether the role is online or in person.",
                               confirm="whether the role is online or in person")
    text = "Online" if opp.mode == "online" else "In person"
    if opp.attr("mode").provenance == DERIVED:   # NFR2: never state a derived fact as the provider's
        text = (f"In person (derived from \"{opp.attr('mode').quote}\"; the listing does not "
                f"say so)")
    mode_word = "online" if opp.mode == "online" else "in person"

    def result(status, detail, action="", confirm=""):
        return ConstraintCheck("mode", status, detail, (opp.mode,), ("mode",), action, confirm)

    can = vol.requirement(opp.mode).value
    if can is True:
        return result(PASS, f"{text}, which the volunteer can do.")
    if can is False:
        return result(FAIL, f"{text}, which the volunteer cannot do.")
    return result(UNKNOWN, f"{text}; the volunteer has not said whether they can volunteer {mode_word}.",
                  f"Ask the volunteer whether they can volunteer {mode_word}.",
                  f"that the volunteer can volunteer {mode_word}")


# ---- travel distance ---------------------------------------------------------------

def check_distance(opp: Opportunity, vol: VolunteerNeeds) -> ConstraintCheck:
    if opp.mode == "online":
        return ConstraintCheck("distance", PASS, "Online, so travel distance does not apply.",
                               (), ("mode",))

    def result(status, detail, action="", confirm=""):
        return ConstraintCheck("distance", status, detail, ("max_distance_miles",),
                               ("distance_miles",), action, confirm)

    limit = vol.requirement("max_distance_miles")
    if opp.distance_miles is None:
        if limit.known:
            return result(UNKNOWN, "The listing does not record the distance.",
                          f"Confirm the venue is within the volunteer's {limit.value:g}-mile limit.",
                          f"the venue is within the volunteer's {limit.value:g}-mile limit")
        return result(UNKNOWN, "Neither the listing's distance nor the volunteer's travel limit is known.",
                      "Find out the venue's distance and how far the volunteer can travel.",
                      "the venue's distance and how far the volunteer can travel")
    if not limit.known:
        return result(UNKNOWN,
                      f"{miles(opp.distance_miles)} away; the volunteer has not given a travel limit.",
                      "Ask the volunteer how far they can travel.", "how far the volunteer can travel")
    if opp.distance_miles <= limit.value:
        return result(PASS, f"{miles(opp.distance_miles)}, within the {limit.value:g}-mile limit.")
    return result(FAIL, f"{miles(opp.distance_miles)}, beyond the {limit.value:g}-mile limit.")


# ---- eligibility -------------------------------------------------------------------

def _credential_check(code: str, vol: VolunteerNeeds) -> ConstraintCheck:
    """One role requirement against the volunteer's credential. Only a verified one passes."""
    cred, text = REQUIREMENT_TO_CREDENTIAL.get(code, (code, code.replace("_", " ")))
    plain = text.replace("verified ", "")

    def result(status, detail, action="", confirm="", basis=""):
        return ConstraintCheck("eligibility", status, f"Role requires {text}; {detail}",
                               (CREDENTIAL_PREFIX + cred,), ("requirements",), action, confirm, basis)

    status = vol.credential(cred).value
    if status == CRED_VERIFIED:
        return result(PASS, "a coordinator has verified it.", basis=BASIS_VERIFIED)
    if status == CRED_NOT_HELD:
        return result(FAIL, "the volunteer does not hold it.")
    if status == CRED_CLAIMED:
        return result(UNKNOWN, "the volunteer says they hold it, but it has not been verified.",
                      f"Verify the volunteer's {text} before referral.",
                      f"the volunteer's claimed {plain} is valid")
    if status == CRED_UNKNOWN:
        return result(UNKNOWN, "the volunteer does not know whether theirs is valid for this role. "
                               "This needs confirmation; it does not mean they lack valid clearance.",
                      "Check whether the volunteer's existing clearance covers this role, or start "
                      "a new check, before referral.",
                      f"the volunteer's {plain} is valid for this role")
    return result(UNKNOWN, "the volunteer has not mentioned it. That does not mean they lack it.",
                  f"Ask the volunteer whether they hold {text}.",
                  f"whether the volunteer holds {text}")


def check_eligibility(opp: Opportunity, vol: VolunteerNeeds) -> List[ConstraintCheck]:
    ou = ("requirements",)
    if not opp.requirements:
        return [ConstraintCheck("eligibility", PASS,
                                "None listed: the listing states no additional requirement. This is "
                                "not proof that the organisation has no other checks.", (), ou,
                                basis=BASIS_NOT_LISTED)]
    checks = []
    for code in opp.requirements:
        if code.startswith(UNRECOGNISED):
            text = code[len(UNRECOGNISED):]
            checks.append(ConstraintCheck("eligibility", UNKNOWN,
                                          f"The listing requires \"{text}\", which the system cannot "
                                          f"check.", (), ou,
                                          f"Check \"{text}\" with the provider and the volunteer.",
                                          confirm=f"\"{text}\" with the provider and the volunteer"))
        else:
            checks.append(_credential_check(code, vol))
    return checks


# ---- ruled-out activities ----------------------------------------------------------

def check_exclusions(vol: VolunteerNeeds, concepts: Dict[str, List[str]]) -> ConstraintCheck:
    uses = tuple(f"avoid.{c}" for c in vol.avoid)
    for concept, pref in vol.avoid.items():
        if concept in concepts:
            return ConstraintCheck("exclusions", FAIL,
                                   f"The volunteer ruled out {label(concept)} "
                                   f"(\"{pref.evidence[0].quote}\"); the listing says "
                                   f"\"{concepts[concept][0]}\".", uses)
    if not vol.avoid:
        return ConstraintCheck("exclusions", PASS,
                               "The volunteer has not ruled out any kind of activity.", uses)
    return ConstraintCheck("exclusions", PASS, "Involves nothing the volunteer ruled out.", uses)


# ---- the stage ---------------------------------------------------------------------

def run_checks(opp: Opportunity, vol: VolunteerNeeds,
               concepts: Dict[str, List[str]]) -> List[ConstraintCheck]:
    return [check_availability(opp, vol), check_mode(opp, vol), check_distance(opp, vol),
            *check_eligibility(opp, vol), check_exclusions(vol, concepts)]


def feasibility(checks: List[ConstraintCheck]) -> str:
    """Any FAIL excludes; otherwise any UNKNOWN needs confirmation; otherwise confirmed."""
    statuses = {c.status for c in checks}
    if FAIL in statuses:
        return INFEASIBLE
    return NEEDS_CHECKING if UNKNOWN in statuses else CONFIRMED


def check_feasibility(opp: Opportunity, vol: VolunteerNeeds,
                      concepts: Dict[str, List[str]]) -> Feasibility:
    """Stage: feasibility. Deterministic; knows nothing about relevance or ranking."""
    checks = run_checks(opp, vol, concepts)
    return Feasibility(feasibility(checks), checks)
