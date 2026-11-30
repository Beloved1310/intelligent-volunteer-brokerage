"""What the broker heard and understood from the volunteer, and the correction controls."""
from __future__ import annotations

from typing import Any, Dict, List

from .concepts import concept_kind, is_activity, label
from .domain import VolunteerNeeds
from .vocabulary import (CORRECTED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN, CRED_VERIFIED, INFERRED, PERIODS,
                         REQUIREMENT_FIELDS, UNCONFIRMED_CREDENTIALS, VERIFIED, WEEK, evidence_kind)
from .wording import (FIELD_LABELS, availability_phrase, days_text, format_miles, lower_first, said_both, source_text,
                      value_text)


# ---- the correction controls --------------------------------------------------------

# Scenario presets for the panel controls.
AVAILABILITY_PRESETS = {
    "weekday_evenings": {"label": "Weekday evenings", "days": list(WEEK[:5]), "periods": ["evening"]},
    "weekday_daytime": {"label": "Weekday daytime", "days": list(WEEK[:5]), "periods": ["daytime"]},
    "weekends": {"label": "Weekends, any time", "days": list(WEEK[5:]), "periods": list(PERIODS)},
    "any_time": {"label": "Any day, any time", "days": list(WEEK), "periods": list(PERIODS)},
}


DISTANCE_PRESETS = [3, 5, 10]


def controls_state(vol: VolunteerNeeds) -> Dict[str, Any]:
    """Where each scenario control currently sits, read from the needs."""
    days, periods = vol.requirement("days").value, vol.requirement("periods").value
    preset = next((k for k, p in AVAILABILITY_PRESETS.items()
                   if days is not None and periods is not None
                   and list(days) == p["days"] and list(periods) == p["periods"]), None)
    return {"online": vol.requirement("online").value,
            "max_distance_miles": vol.requirement("max_distance_miles").value,
            "availability": preset or ("custom" if days or periods else None),
            "availability_text": (f"{value_text('days', days)}; {value_text('periods', periods)}"
                                  if days is not None or periods is not None else "not stated"),
            "safeguarding_clearance": vol.credential("safeguarding_clearance").value}


# ---- what the broker understood: values, sources and what is still unknown -------------

def interpretation_view(vol: VolunteerNeeds, include_statements: bool = True) -> Dict:

    def row(field, lab, value, text, f):
        return {"field": field, "label": lab, "value": value, "text": text, "source": f.source,
                "kind": evidence_kind(f.source), "quote": f.quote, "note": f.note,
                "carried": f.carried}

    hard = [row(k, FIELD_LABELS[k], vol.requirement(k).value,
                value_text(k, vol.requirement(k).value), vol.requirement(k))
            for k in REQUIREMENT_FIELDS if vol.requirement(k).known]
    for k, f in vol.credentials.items():
        r = row(f"credential.{k}", label(k).capitalize(), f.value, str(f.value).replace("_", " "), f)
        r["credential"] = k
        if f.value in UNCONFIRMED_CREDENTIALS:   # the volunteer spoke, but the fact is still missing
            r["kind"] = "missing"
        hard.append(r)
    hard += [row(f"avoid.{k}", "Rules out", True, label(k), p) for k, p in vol.avoid.items()]
    prefs = [{"field": f"preference.{k}", "label": label(k), "weight": p.weight,
              "source": p.source,
              "kind": "supplied" if p.source in (CORRECTED, VERIFIED) else "derived",
              "quote": p.quote, "note": p.note, "carried": p.carried, "concept_kind": concept_kind(k)}
             for k, p in vol.preferences.items()]
    # A fact can be unknown for a reason ("they said both", "a travel time, not miles"): say it.
    unknown = [{"field": k, "label": FIELD_LABELS[k], "kind": "missing",
                "text": vol.requirement(k).note or "Not stated"}
               for k in REQUIREMENT_FIELDS if not vol.requirement(k).known]
    unknown += [{"field": k, "label": FIELD_LABELS[k], "kind": "inferred",
                 "text": vol.requirement(k).note}
                for k in REQUIREMENT_FIELDS if vol.requirement(k).source == INFERRED]
    unknown += [{"field": f"credential.{k}", "label": label(k).capitalize(), "kind": "missing",
                 "text": f.note} for k, f in vol.credentials.items()
                if f.value in UNCONFIRMED_CREDENTIALS]
    if not any(is_activity(k) for k in vol.preferences):
        unknown.append({"field": "preferences", "label": "Activity", "kind": "missing",
                        "text": "The volunteer has not said what they would like to do."})
    out = {"hard": hard, "preferences": prefs, "unknown": unknown}
    if include_statements:
        out.update({"statements": vol.statements, "not_understood": vol.unused})
    return out


def volunteer_summary(vol: VolunteerNeeds) -> Dict[str, List[str]]:
    """'What we understood' and 'what we're not sure about', in ordinary language."""
    understood: List[str] = []
    unsure: List[str] = []
    days, periods = vol.requirement("days"), vol.requirement("periods")
    if days.known or periods.known:
        when = []
        if days.known:
            when.append(f"on {days_text(days.value)}")
        if periods.known:
            when.append("in the " + " and ".join(periods.value) if periods.value else "at no time")
        understood.append("You are free " + ", ".join(when) + ".")
    for f, silent in ((days, "You didn't say which days you are free."),
                      (periods, "You didn't say what time of day suits you.")):
        if f.conflict:
            unsure.append(said_both(f, "volunteer"))
        elif not f.known:
            unsure.append(silent)
    for key, can, cannot in (("online", "You can volunteer online.", "You can't volunteer online."),
                             ("in_person", "You can volunteer in person.",
                              "You can't volunteer in person.")):
        f = vol.requirement(key)
        if f.conflict:
            unsure.append(said_both(f, "volunteer"))
        elif f.source == INFERRED:
            unsure.append(f"We assumed {lower_first(can)[:-1]}, because you gave a travel limit. "
                          f"Tell us if that's wrong.")
        elif f.known:
            understood.append(can if f.value else cannot)
        else:
            unsure.append(f"You didn't say whether you can volunteer "
                          f"{'online' if key == 'online' else 'in person'}.")
    dist = vol.requirement("max_distance_miles")
    if dist.known:
        understood.append(f"You can travel up to {format_miles(dist.value)}.")
    elif dist.evidence:
        unsure.append(f"You said \"{dist.quote}\". We can't turn a travel time into "
                      f"miles, so a coordinator will check which places are close enough.")
    elif vol.requirement("in_person").value is not False:
        unsure.append("You didn't say how far you can travel.")
    if vol.preferences:
        wishes = [label(c) + (" (if possible)" if p.weight < 1 else "")
                  for c, p in vol.preferences.items()]
        understood.append("You'd like: " + ", ".join(wishes) + ".")
    if not any(is_activity(c) for c in vol.preferences):
        unsure.append("You didn't say what kind of volunteering you'd like to do.")
    if vol.avoid:
        understood.append("You don't want: " + ", ".join(label(c) for c in vol.avoid) + ".")
    for name, f in vol.credentials.items():
        thing = label(name).lower()
        if f.conflict:
            unsure.append(said_both(f, "volunteer") + " A coordinator will check it.")
        elif f.value == CRED_VERIFIED:
            understood.append(f"Your {thing} has been confirmed by a coordinator.")
        elif f.value == CRED_NOT_HELD:
            understood.append(f"You don't currently hold a {thing}.")
        elif f.value == CRED_CLAIMED:
            unsure.append(f"You said you have a {thing}; a coordinator will check it.")
        else:
            unsure.append(f"You weren't sure whether your {thing} is still valid; a coordinator "
                          f"will check it.")
    unsure += [f"We didn't use this part: \"{s}\"" for s in vol.unused]
    return {"understood": understood, "unsure": unsure}


# ---- what the broker heard (step 2), and when it heard nothing -------------------------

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
         "quote": " / ".join(q for q in (days.quote, periods.quote) if q),
         "note": " ".join(f.note for f in (days, periods) if f.conflict)},
        {"id": "mode", "label": "Mode", **mode, "quote": vol.requirement("online").quote},
        {"id": "distance", "label": "Maximum travel",
         "value": format_miles(dist.value) if dist.known
         else ("a travel time, not miles" if dist.evidence else "not stated"),
         "kind": "supplied" if dist.known else "missing", "quote": dist.quote, "note": dist.note},
        {"id": "eligibility", "label": "Eligibility", "value": elig,
         "kind": "missing" if cred.value is None or cred.value in UNCONFIRMED_CREDENTIALS else "supplied",
         "quote": cred.quote, "note": cred.note},
    ]
    reqs += [{"id": f"avoid.{k}", "label": "Rules out", "value": label(k), "kind": "supplied",
              "quote": p.quote, "note": ""} for k, p in vol.avoid.items()]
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
        prefs.append({"label": kind_label, "value": label(k), "kind": "derived", "quote": p.quote,
                      "note": "; ".join(notes), "concept": k, "weight": p.weight,
                      "source": source_text([p])})
    raw = {"days": list(days.value) if days.known else None,
           "periods": list(periods.value) if periods.known else None,
           "online": vol.requirement("online").value, "in_person": vol.requirement("in_person").value,
           "max_distance_miles": dist.value, "safeguarding_clearance": cred.value}
    return {"requirements": reqs, "preferences": prefs, "not_understood": vol.unused,
            "nothing_heard": nothing_heard(vol), "raw": raw}
