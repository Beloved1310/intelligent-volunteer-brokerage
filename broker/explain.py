"""Turns an Evaluation into two short reasons built only from the logic's own evidence.

- For the volunteer: why this role fits, and when and where it is.
- For the coordinator: what is confirmed, what still needs checking, any clash.
No sentence here states a fact that is not in the record or the volunteer's input.
"""
from . import concepts as C
from .filters import DAY_NAMES, FAIL, UNKNOWN, miles


def when_where(opp):
    s = opp["structured"]
    when = f"{DAY_NAMES.get(s['day'], s['day'])} {s['period']}"
    if s["mode"] == "online":
        return f"{when}, online"
    if s.get("distance_miles") is None:
        return f"{when}, in person (distance not recorded)"
    return f"{when}, in person, {miles(s['distance_miles'])} away"


def volunteer_reason(ev):
    parts = [f"{C.label(p)} (the listing says \"{ev.matched[p][0]}\")" for p in ev.matched]
    reason = "Matches " + " and ".join(parts) + "." if parts else ""
    if ev.missed:
        reason += " Does not offer " + " or ".join(C.label(m) for m in ev.missed) + "."
    return f"{reason} {when_where(ev.opp)}.".strip()


def coordinator_note(ev):
    notes = [c.detail for c in ev.checks if c.status == UNKNOWN]
    for pref, clash, phrases in ev.conflicts:
        notes.append(f"Conflicting signal: volunteer prefers {C.label(pref)}, "
                     f"but the role involves {C.label(clash)} (\"{phrases[0]}\").")
    if not notes:
        notes.append("All hard checks confirmed from the record.")
    return " ".join(notes)


def exclusion_reason(ev):
    return " ".join(c.detail for c in ev.checks if c.status == FAIL)


def no_fit_reason(ev):
    return ("Feasible, but meets none of the stated preferences ("
            + ", ".join(C.label(m) for m in ev.missed) + "). Not recommended; "
            "a coordinator could still offer it if the volunteer is flexible.")
