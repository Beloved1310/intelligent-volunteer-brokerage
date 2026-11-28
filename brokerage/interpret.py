"""Parse volunteer statements into requirements and preferences."""
from __future__ import annotations

import copy
import math
import re
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .knowledge import DEFAULT_MAP, ConceptMap, label
from .domain import (AVOID_PREFIX, CORRECTED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN, CRED_VERIFIED,
                     CREDENTIAL_PREFIX, CREDENTIAL_STATUSES, HEDGED_WEIGHT, INFERRED, PERIODS,
                     PREFERENCE_PREFIX,
                     SCENARIO_CONTROL, STATED, VERIFIED, WEEK, Evidence, Preference, Requirement,
                     VolunteerNeeds)

# ---- vocabulary ----------------------------------------------------------

NEGATION = re.compile(r"\b(?:can't|cannot|can not|can no longer|no longer|not|except|unable|"
                      r"won't|never)\b", re.I)
ADDITIVE = re.compile(r"\b(?:too|as well|also|additionally)\b", re.I)
CARRY_OVER = re.compile(r"\b(?:everything|all) else (?:stays|is|remains) the same\b|"
                        r"\bnothing else (?:has )?changed\b", re.I)

_DAY_FULL = {"monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu",
             "friday": "Fri", "saturday": "Sat", "sunday": "Sun"}
DAY_TERMS = [(re.compile(r"\bweekdays?\b", re.I), WEEK[:5]),
             (re.compile(r"\bweekends?\b", re.I), WEEK[5:]),
             (re.compile(r"\b(?:every ?day|any ?day|all week)\b", re.I), WEEK)] + \
            [(re.compile(rf"\b{name}s?\b", re.I), (code,)) for name, code in _DAY_FULL.items()]

PERIOD_TERMS = [(re.compile(r"\bmornings?\b", re.I), ("morning",)),
                (re.compile(r"\bafternoons?\b", re.I), ("afternoon",)),
                (re.compile(r"\b(?:daytimes?|during the day|in the day)\b", re.I), ("daytime",)),
                (re.compile(r"\b(?:evenings?|nights?|after work)\b", re.I), ("evening",)),
                (re.compile(r"\b(?:any ?time|whenever)\b", re.I), PERIODS)]

_NOT_ACTIVITY = r"(?!\s+(?:forms?|services|safety|banking))"  # "online forms" is an activity
_NEG_VERB = (r"(?:can't|cannot|can not|can no longer|no longer|unable to|not able to|"
             r"don't want to|do not want to|won't|(?:would|'d) rather not|prefer not to)")
# Explicitly online only: online yes, in person no.
ONLINE_ONLY = re.compile(r"\b(?:online only|only online|only (?:\w+\s+)?(?:online|remotely|from home)"
                         + _NOT_ACTIVITY + r")", re.I)
# Cannot travel: rules out in person, but says nothing about online (not inferred).
NO_TRAVEL = re.compile(r"\b(?:(?:can't|cannot|unable to) leave (?:the )?(?:house|home)"
                       r"|(?:can't|cannot|can no longer|unable to|not able to) travel"
                       r"(?!\s+(?:more|further|farther|far|over|beyond|up|much|\d)))", re.I)
ONLINE_NO = re.compile(r"\b(?:in person only|only in person|face to face only|only face to face|"
                       r"online (?:is not|isn't|is no longer|won't be|will not be) (?:possible|an option|"
                       r"available|ok|okay)|"
                       + _NEG_VERB + r"\s+(?:\w+\s+)?(?:online|remotely|from home)" + _NOT_ACTIVITY
                       + r")", re.I)
ONLINE_YES = re.compile(r"\b(?:online (?:is|would be|works|is also) (?:fine|ok|okay|good|great)|"
                        r"(?:happy|able|willing|can|could) (?:to )?(?:\w+\s+)?(?:online|remotely|"
                        r"from home)" + _NOT_ACTIVITY + r"|remote (?:is|would be) (?:fine|ok))", re.I)
IN_PERSON_NO = re.compile(r"\b" + _NEG_VERB + r"\s+(?:\w+\s+)?(?:in person|face to face)", re.I)
IN_PERSON_YES = re.compile(r"\b(?:in person|face to face|happy to travel|can travel|able to travel)\b",
                           re.I)

_NUMBERS = {"half a": 0.5, "a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
            "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
            "fifteen": 15, "twenty": 20}
DISTANCE = re.compile(r"\b(\d+(?:\.\d+)?|" + "|".join(_NUMBERS) + r")\s*-?\s*miles?\b", re.I)

CREDENTIAL_TERMS = {
    "safeguarding_clearance": re.compile(r"\b(?:safeguarding(?: clearance| check)?|dbs(?: check|"
                                         r" certificate)?|background check|pvg|criminal record "
                                         r"check)\b", re.I),
}
CRED_UNSURE = re.compile(r"\b(?:don't know|do not know|not sure|unsure|no idea|wonder(?:ing)?|"
                         r"whether|might|may have|if (?:my|it|the|this)\b)", re.I)
CRED_EXPIRED = re.compile(r"\b(?:has|have|is|was) (?:now )?(?:expired|lapsed|run out|out of date)\b",
                          re.I)
CRED_NONE = re.compile(r"\b(?:don't have|do not have|haven't got|have not got|have no|never had|"
                       r"haven't had|no)\b", re.I)
CRED_HAVE = re.compile(r"\b(?:have|got|hold|holding|done|valid|up to date|current)\b", re.I)

AVOID = re.compile(r"\b(?:don't want|do not want|not interested|rather not|no longer want|avoid|"
                   r"not keen|prefer not|don't like|do not like|not comfortable|can't work with)\b",
                   re.I)
HEDGE = re.compile(r"\b(?:ideally|if possible|maybe|perhaps|would be nice|bonus|not essential|"
                   r"a plus)\b", re.I)

# “I prefer online” is a preference; “online is fine” sets an allowed mode.
PREFER_MODE = re.compile(r"\b(?:prefer(?:ably)?(?! not)|ideally|(?:would|'d) rather(?! not))\b[^,.]*?"
                         r"\b(online|remotely|from home|in person|face to face)\b"
                         r"(?!\s+(?:forms?|services))", re.I)


# ---- splitting -----------------------------------------------------------

def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n+", text.strip()) if s.strip()]


def _segments(sentence: str) -> List[str]:
    parts = re.split(r",?\s+(?:but|however|although|though)\s+", sentence, flags=re.I)
    return [p.strip(" .!?;,") for p in parts if p.strip(" .!?;,")]


def _clauses(segment: str) -> List[str]:
    return [c.strip() for c in re.split(r",\s*", segment) if c.strip()]


def _ordered(values: Iterable[str], universe: Tuple[str, ...]) -> Tuple[str, ...]:
    vs = set(values)
    return tuple(v for v in universe if v in vs)


# ---- rules ---------------------------------------------------------------

def _availability(segs, prior: Optional[Requirement], terms, universe, rule) -> Tuple[Optional[Requirement], Set[int]]:
    pos: Set[str] = set()
    neg: Set[str] = set()
    evidence, used, additive = [], set(), False
    for i, seg in segs:
        for pat, values in terms:
            for m in pat.finditer(seg):
                (neg if NEGATION.search(seg[:m.start()]) else pos).update(values)
                evidence.append(Evidence(m.group(0), rule, seg))
                used.add(i)
                additive = additive or bool(ADDITIVE.search(seg))
    if not used:
        return None, used
    base = set(prior.value) if prior is not None and prior.known else None
    note = ""
    if pos:
        value = (base | pos) if (additive and base is not None) else set(pos)
        if additive and base is not None:
            note = "Added to what they said earlier."
    elif base is not None:
        value = set(base)
        note = "Removed from what they said earlier."
    else:
        return Requirement(None, STATED, evidence,
                    note="They said what they cannot do, but not what they can."), used
    return Requirement(_ordered(value - neg, universe), STATED, evidence, note), used


def _number(word: str) -> float:
    n = _NUMBERS.get(word.lower())
    return float(n if n is not None else word)


def _carry(prior: VolunteerNeeds) -> VolunteerNeeds:
    p = copy.deepcopy(prior)
    for f in list(p.requirements.values()) + list(p.credentials.values()):
        f.carried = True
    for pref in list(p.preferences.values()) + list(p.avoid.values()):
        pref.carried = True
    p.unused = []
    return p


def _read_mode(segs, used: Set[int]):
    """Hard delivery-mode statements: 'online is fine', 'I can no longer volunteer online'."""
    online: Optional[Tuple[bool, Evidence]] = None
    in_person: Optional[Tuple[bool, Evidence]] = None
    for i, seg in segs:
        m = ONLINE_ONLY.search(seg)
        if m:
            online = (True, Evidence(m.group(0), "online only", seg))
            in_person = (False, Evidence(m.group(0), "online only", seg))
            used.add(i)
            continue
        m = NO_TRAVEL.search(seg)
        if m:
            in_person = (False, Evidence(m.group(0), "cannot travel", seg))
            used.add(i)
        for pat_no, pat_yes, key in ((ONLINE_NO, ONLINE_YES, "online"),
                                     (IN_PERSON_NO, IN_PERSON_YES, "in person")):
            m_no = pat_no.search(seg)
            m = m_no or pat_yes.search(seg)
            if not m:
                continue
            used.add(i)
            found = (m_no is None, Evidence(m.group(0), ("accepts " if m_no is None
                                                         else "rules out ") + key, seg))
            if key == "online":
                online = found
            else:
                in_person = found
    return online, in_person


def _read_distance(segs, used: Set[int]) -> Optional[Requirement]:
    for i, seg in segs:
        m = DISTANCE.search(seg)
        if m:
            used.add(i)
            return Requirement(_number(m.group(1)), STATED, [Evidence(m.group(0), "travel limit", seg)])
    return None


def _read_credentials(sentences: List[str], profile: VolunteerNeeds, used: Set[int]) -> None:
    for i, s in enumerate(sentences):
        for cred, pat in CREDENTIAL_TERMS.items():
            m = pat.search(s)
            if not m:
                continue
            used.add(i)
            if CRED_UNSURE.search(s):
                status, note = CRED_UNKNOWN, "The volunteer is unsure whether it is valid."
            elif CRED_EXPIRED.search(s) or CRED_NONE.search(s[:m.start()]):
                status, note = CRED_NOT_HELD, "The volunteer says they do not currently hold it."
            elif CRED_HAVE.search(s):
                status, note = CRED_CLAIMED, "The volunteer says they hold it; not yet verified."
            else:
                status, note = CRED_UNKNOWN, "Mentioned, but its status is unclear."
            profile.credentials[cred] = Requirement(status, STATED,
                                             [Evidence(m.group(0), "credential", s)], note)


def _offer(new_prefs: Dict[str, Preference], concept: str, weight: float, ev: Evidence,
           note: str) -> None:
    if concept in new_prefs and new_prefs[concept].weight >= weight:
        new_prefs[concept].evidence.append(ev)
    else:
        new_prefs[concept] = Preference(concept, weight, STATED, [ev], note)


def _read_preferences(sentences: List[str], profile: VolunteerNeeds, used: Set[int],
                      cmap: ConceptMap) -> Dict[str, Preference]:
    """Activity and delivery-mode preferences (soft); ruled-out activities (hard)."""
    new_prefs: Dict[str, Preference] = {}
    for i, s in enumerate(sentences):
        for clause in (c for seg in _segments(s) for c in _clauses(seg)):
            hedge = HEDGE.search(clause)
            weight = HEDGED_WEIGHT if hedge else 1.0
            note = f"Softened by \"{hedge.group(0)}\"." if hedge else ""
            m = PREFER_MODE.search(clause)
            if m:
                used.add(i)
                concept = ("prefers_online" if m.group(1).lower() in ("online", "remotely",
                                                                      "from home")
                           else "prefers_in_person")
                _offer(new_prefs, concept, weight, Evidence(m.group(0), "mode preference",
                                                            clause), note)
            found = cmap.find(clause)
            if not found:
                continue
            used.add(i)
            avoid = AVOID.search(clause)
            for concept, phrases in found.items():
                ev = Evidence(phrases[0], "concept map", clause)
                if avoid:
                    profile.avoid[concept] = Preference(concept, 1.0, STATED, [ev],
                                                        note=f"Ruled out: \"{avoid.group(0)}\".")
                    profile.preferences.pop(concept, None)
                else:
                    _offer(new_prefs, concept, weight, ev, note)
    return new_prefs


def interpret(statement: str, prior: Optional[VolunteerNeeds] = None,
              cmap: Optional[ConceptMap] = None) -> VolunteerNeeds:
    """Interpret a statement, updating `prior` if this is a later step of the journey."""
    cmap = cmap or DEFAULT_MAP
    prior = prior or VolunteerNeeds()
    profile = _carry(prior)
    profile.statements.append(statement)

    sentences = _sentences(statement.replace("\u2019", "'").replace("\u2018", "'"))
    segs = [(i, seg) for i, s in enumerate(sentences) for seg in _segments(s)]
    used: Set[int] = set()

    # Hard: availability
    for name, terms, universe, rule in (("days", DAY_TERMS, WEEK, "day words"),
                                        ("periods", PERIOD_TERMS, PERIODS, "time-of-day words")):
        fact, hit = _availability(segs, prior.requirements.get(name), terms, universe, rule)
        used |= hit
        if fact:
            profile.requirements[name] = fact

    # Hard: delivery mode and travel limit
    online, in_person = _read_mode(segs, used)
    distance = _read_distance(segs, used)
    if distance:
        profile.requirements["max_distance_miles"] = distance
        if in_person is None:
            profile.requirements["in_person"] = Requirement(
                True, INFERRED,
                [Evidence(distance.evidence[0].quote, "travel limit implies in person",
                          distance.evidence[0].context)],
                note="Inferred, not stated: a travel limit implies they can volunteer in person.")
    if online:
        profile.requirements["online"] = Requirement(online[0], STATED, [online[1]])
    if in_person:
        profile.requirements["in_person"] = Requirement(in_person[0], STATED, [in_person[1]])

    # Hard: credentials
    _read_credentials(sentences, profile, used)

    # Soft: preferences (and hard: ruled-out activities)
    new_prefs = _read_preferences(sentences, profile, used, cmap)
    for concept, pref in new_prefs.items():
        profile.preferences[concept] = pref
        profile.avoid.pop(concept, None)
    # A stated mode preference also means that mode is acceptable.
    for concept, key in (("prefers_online", "online"), ("prefers_in_person", "in_person")):
        if concept in new_prefs and not (online if key == "online" else in_person):
            ev = new_prefs[concept].evidence[0]
            profile.requirements[key] = Requirement(True, STATED, [Evidence(ev.quote, "mode preference",
                                                              ev.context)])

    for i, s in enumerate(sentences):
        if CARRY_OVER.search(s):
            used.add(i)
    profile.unused = [s for i, s in enumerate(sentences) if i not in used]
    return profile


# ---- corrections ---------------------------------------------------------

EDITED = "Set in the scenario controls, not said by the volunteer."


def _in_universe(field_name: str, value, universe: Tuple[str, ...]) -> Tuple[str, ...]:
    """Days or periods, in canonical order. An unknown name is an error, never dropped."""
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        raise ValueError(f"{field_name} must be a list, for example {list(universe[:2])}")
    unknown = [v for v in value if v not in universe]
    if unknown:
        raise ValueError(f"Unknown {field_name} {unknown}; choose from {list(universe)}")
    return _ordered(value, universe)


def _miles(value) -> float:
    miles = float(value)
    if not math.isfinite(miles) or miles < 0:
        raise ValueError(f"max_distance_miles must be zero or more, not {value!r}")
    return miles


def _weight(concept: str, value) -> float:
    weight = float(value)
    if not math.isfinite(weight) or weight <= 0:
        raise ValueError(f"The weight for {concept!r} must be above zero (or null to remove it)")
    return weight


def _known_concept(concept: str, cmap: ConceptMap, activities_only: bool = False) -> str:
    known = cmap.concepts if activities_only else {**cmap.concepts, **cmap.mode_preferences}
    if concept not in known:
        raise ValueError(f"Unknown concept {concept!r}; choose from {sorted(known)}")
    return concept


def apply_correction(profile: VolunteerNeeds, field_name: str, value,
                     cmap: Optional[ConceptMap] = None) -> VolunteerNeeds:
    """Copy the needs and apply one validated correction. Invalid fields or values raise ValueError."""
    cmap = cmap or DEFAULT_MAP
    p = copy.deepcopy(profile)
    # No quote: nobody said this. Keeps "what the volunteer said" clean (four-layer rule).
    ev = [Evidence("", "scenario control", origin=SCENARIO_CONTROL)]
    if field_name.startswith(CREDENTIAL_PREFIX):
        name = field_name[len(CREDENTIAL_PREFIX):]
        if value is not None and value not in CREDENTIAL_STATUSES:
            raise ValueError(f"Unknown credential status {value!r}; choose from "
                             f"{list(CREDENTIAL_STATUSES)} or null")
        source = VERIFIED if value == CRED_VERIFIED else CORRECTED
        note = "Confirmed by a coordinator." if value == CRED_VERIFIED else EDITED
        p.credentials[name] = Requirement(value, source, ev, note)
    elif field_name.startswith(PREFERENCE_PREFIX):
        concept = _known_concept(field_name[len(PREFERENCE_PREFIX):], cmap)
        if value is None:
            p.preferences.pop(concept, None)
        else:
            p.preferences[concept] = Preference(concept, _weight(concept, value), CORRECTED, ev)
            p.avoid.pop(concept, None)
    elif field_name.startswith(AVOID_PREFIX):
        concept = _known_concept(field_name[len(AVOID_PREFIX):], cmap, activities_only=True)
        if value is None:
            p.avoid.pop(concept, None)
        else:
            p.avoid[concept] = Preference(concept, 1.0, CORRECTED, ev,
                                          note=f"Ruled out {label(concept)} (edited).")
            p.preferences.pop(concept, None)
    elif field_name in ("days", "periods"):
        universe = WEEK if field_name == "days" else PERIODS
        days_or_periods = None if value is None else _in_universe(field_name, value, universe)
        p.requirements[field_name] = Requirement(days_or_periods, CORRECTED, ev, EDITED)
    elif field_name in ("online", "in_person"):
        if value is not None and not isinstance(value, bool):
            raise ValueError(f"{field_name} must be true, false or null, not {value!r}")
        p.requirements[field_name] = Requirement(value, CORRECTED, ev, EDITED)
    elif field_name == "max_distance_miles":
        miles = None if value is None else _miles(value)
        p.requirements[field_name] = Requirement(miles, CORRECTED, ev, EDITED)
    else:
        raise ValueError(f"Unknown profile field: {field_name}")
    return p
