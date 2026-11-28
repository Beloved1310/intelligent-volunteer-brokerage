"""Hard constraints. Each check returns PASS, FAIL or UNKNOWN, never a guessed pass.

A role that FAILS any check is excluded before ranking.
A role with any UNKNOWN check can still be shown, but it is labelled
"needs a check" and the coordinator is told exactly what to confirm.
"""
from dataclasses import dataclass

PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"

DAY_NAMES = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday",
             "Thu": "Thursday", "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}

# Which volunteer credential satisfies which role requirement.
REQUIREMENT_TO_CREDENTIAL = {
    "verified_safeguarding_clearance": ("safeguarding_clearance", "verified safeguarding clearance"),
}


def miles(n):
    return f"{n:g} mile" + ("" if n == 1 else "s")


@dataclass
class Check:
    name: str
    status: str
    detail: str


def check_availability(opp, req):
    s = opp["structured"]
    if not s.get("day") or not s.get("period"):
        return Check("availability", UNKNOWN, "Day or time not recorded.")
    when = f"{DAY_NAMES.get(s['day'], s['day'])} {s['period']}"
    if s["day"] in req["days"] and s["period"] in req["periods"]:
        return Check("availability", PASS, f"{when} is within the volunteer's availability.")
    return Check("availability", FAIL, f"{when} is outside the volunteer's availability.")


def check_mode(opp, req):
    mode = opp["structured"].get("mode")
    if not mode:
        return Check("mode", UNKNOWN, "Online or in person not recorded.")
    text = "Online" if mode == "online" else "In person"
    if mode in req["modes"]:
        return Check("mode", PASS, f"{text}, which the volunteer can do.")
    return Check("mode", FAIL, f"{text}, which the volunteer cannot do.")


def check_distance(opp, req):
    s = opp["structured"]
    if s.get("mode") == "online":
        return Check("distance", PASS, "Online, so travel distance does not apply.")
    limit = req.get("max_distance_miles")
    dist = s.get("distance_miles")
    if dist is None:
        return Check("distance", UNKNOWN,
                     f"Distance not recorded; confirm the venue is within {limit} miles.")
    if limit is None or dist <= limit:
        return Check("distance", PASS, f"{miles(dist)}, within the {limit}-mile limit.")
    return Check("distance", FAIL, f"{miles(dist)}, beyond the {limit}-mile limit.")


def check_requirements(opp, vol):
    checks = []
    for r in opp["structured"].get("requirements", []):
        cred_key, text = REQUIREMENT_TO_CREDENTIAL.get(r, (r, r.replace("_", " ")))
        status = vol.get("credentials", {}).get(cred_key, "unknown")
        if status == "verified":
            checks.append(Check("eligibility", PASS, f"Role requires {text}; volunteer holds it."))
        elif status == "not_held":
            checks.append(Check("eligibility", FAIL,
                                f"Role requires {text}; volunteer does not hold it yet."))
        else:
            checks.append(Check("eligibility", UNKNOWN,
                                f"Role requires {text}; the volunteer does not know whether "
                                f"their current clearance is valid for this role. Confirm before referral."))
    if not checks:
        checks.append(Check("eligibility", PASS,
                            "The record lists no extra requirement (this is not proof that none exists)."))
    return checks


def run_checks(opp, vol):
    req = vol["requirements"]
    return [check_availability(opp, req), check_mode(opp, req),
            check_distance(opp, req), *check_requirements(opp, vol)]
