"""Parse volunteer statements into requirements and preferences."""
from __future__ import annotations

import copy
import re
from typing import Dict, List, Optional, Set, Tuple

from .concepts import AVOID, DEFAULT_MAP, ConceptMap, phrase_polarity
from .domain import Evidence, Preference, Requirement, VolunteerNeeds
from .vocabulary import (CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN, HEDGED_WEIGHT, INFERRED, PERIODS, STATED, WEEK,
                         in_order)
from .wording import said_both

# ---- vocabulary ----------------------------------------------------------

NEGATION = re.compile(r"\b(?:can't|cannot|can not|can no longer|no longer|not|except|unable|"
                      r"won't|never)\b", re.I)
ADDITIVE = re.compile(r"\b(?:too|as well|also|additionally)\b", re.I)
# Words that mark a change over time: "Online is fine ... I can no longer volunteer online" is an
# update, so the later words win. Without one, saying both is a conflict.
CHANGED = re.compile(r"\b(?:no longer|any ?more|now|actually|instead|these days|since)\b", re.I)
CARRY_OVER = re.compile(r"\b(?:everything|all) else (?:stays|is|remains) the same\b|"
                        r"\bnothing else (?:has )?changed\b", re.I)

_DAY_FULL = {"monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu",
             "friday": "Fri", "saturday": "Sat", "sunday": "Sun"}
# "Monday to Friday", "Mon-Fri", "Tuesday through Thursday": every day in the range.
_DAY_WORD = r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday|mon|tues?|wed|thur?s?|fri|sat|sun)"
DAY_RANGE = re.compile(rf"\b{_DAY_WORD}s?\s*(?:to|till|until|through|thru|-|\u2013)\s*{_DAY_WORD}s?\b", re.I)


def _day_range(m: "re.Match") -> Tuple[str, ...]:
    start, end = (WEEK.index(g[:3].title()) for g in (m.group(1), m.group(2)))
    return tuple(WEEK[(start + k) % 7] for k in range((end - start) % 7 + 1))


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
# Up to two words between a verb and its mode ("happy to do it remotely"), but never across a
# conjunction or a negation: "can't travel so online works" must not read as "can't ... online".
_GAP = r"(?:(?!(?:so|but|and|or|then|not|never)\b)\w+\s+){0,2}"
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
                       + _NEG_VERB + r"\s+" + _GAP + r"(?:online|remotely|from home)" + _NOT_ACTIVITY
                       + r")", re.I)
ONLINE_YES = re.compile(r"\b(?:online (?:is|would be|works|is also) (?:fine|ok|okay|good|great)|"
                        r"(?:happy|able|willing|can|could) (?:to )?" + _GAP + r"(?:online|remotely|"
                        r"from home)" + _NOT_ACTIVITY + r"|remote (?:is|would be) (?:fine|ok))", re.I)
IN_PERSON_NO = re.compile(r"\b" + _NEG_VERB + r"\s+(?:\w+\s+)?(?:in person|face to face)", re.I)
IN_PERSON_YES = re.compile(r"\b(?:in person|face to face|happy to travel|can travel|able to travel)\b",
                           re.I)

_NUMBERS = {"half a": 0.5, "a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
            "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
            "fifteen": 15, "twenty": 20}
DISTANCE = re.compile(r"\b(\d+(?:\.\d+)?|" + "|".join(_NUMBERS) + r")\s*-?\s*miles?\b", re.I)
# A travel time ("a 10 minute drive", "twenty minutes away"). It is a travel limit, but not in
# miles, and converting it would invent a fact, so the limit stays unknown (decision 03).
TRAVEL_TIME = re.compile(r"\b(?:(?:\d+|" + "|".join(_NUMBERS) + r")\s*-?\s*(?:minutes?|mins?)|"
                         r"half an hour|an hour)(?:'s)?\s+(?:drive|walk|bus ride|journey|ride|away|"
                         r"by (?:car|bus|train|bike))\b", re.I)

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
# "Verified" or "cleared" in the volunteer's own words is still only a claim: a coordinator verifies.
CRED_HAVE = re.compile(r"\b(?:have|got|hold|holding|done|valid|up to date|current|verified|cleared)\b", re.I)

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


# ---- rules ---------------------------------------------------------------

def _said_both(yes: Evidence, no: Evidence, value=None) -> Requirement:
    """One statement said a thing and its opposite. Neither wins: the fact stays unknown, both
    quotes are kept, and the volunteer is asked which is right (decision 03)."""
    fact = Requirement(value, STATED, [yes, no], conflict=True)
    fact.note = said_both(fact)
    return fact


def _availability(segs, prior: Optional[Requirement], terms, universe, rule) -> Tuple[Optional[Requirement], Set[int]]:
    pos: Set[str] = set()
    neg: Set[str] = set()
    evidence, used, additive = [], set(), False
    yes_ev, no_ev = [], []
    for i, seg in segs:
        spans = []
        if terms is DAY_TERMS:
            for m in DAY_RANGE.finditer(seg):
                negated = bool(NEGATION.search(seg[:m.start()]))
                (neg if negated else pos).update(_day_range(m))
                evidence.append(Evidence(m.group(0), "day range", seg))
                (no_ev if negated else yes_ev).append(evidence[-1])
                spans.append(m.span())
                used.add(i)
                additive = additive or bool(ADDITIVE.search(seg))
        for pat, values in terms:
            for m in pat.finditer(seg):
                if any(a <= m.start() < b for a, b in spans):
                    continue
                negated = bool(NEGATION.search(seg[:m.start()]))
                (neg if negated else pos).update(values)
                evidence.append(Evidence(m.group(0), rule, seg))
                (no_ev if negated else yes_ev).append(evidence[-1])
                used.add(i)
                additive = additive or bool(ADDITIVE.search(seg))
    if not used:
        return None, used
    # "weekdays but not Wednesday" is an exception; "weekdays ... not weekdays" is a contradiction.
    if pos and not pos - neg and not any(CHANGED.search(e.context) for e in no_ev):
        return _said_both(yes_ev[0], no_ev[0]), used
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
    return Requirement(in_order(value - neg, universe), STATED, evidence, note), used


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
    heard: Dict[str, List[Tuple[bool, Evidence]]] = {"online": [], "in person": []}
    for i, seg in segs:
        m = ONLINE_ONLY.search(seg)
        if m:
            heard["online"].append((True, Evidence(m.group(0), "online only", seg)))
            heard["in person"].append((False, Evidence(m.group(0), "online only", seg)))
            used.add(i)
            continue
        m = NO_TRAVEL.search(seg)
        if m:
            heard["in person"].append((False, Evidence(m.group(0), "cannot travel", seg)))
            used.add(i)
        for pat_no, pat_yes, key in ((ONLINE_NO, ONLINE_YES, "online"),
                                     (IN_PERSON_NO, IN_PERSON_YES, "in person")):
            m_no = pat_no.search(seg)
            m = m_no or pat_yes.search(seg)
            if not m:
                continue
            used.add(i)
            heard[key].append((m_no is None, Evidence(m.group(0), ("accepts " if m_no is None
                                                                  else "rules out ") + key, seg)))
    return tuple(_one_reading(heard[k]) for k in ("online", "in person"))


def _one_reading(found: List[Tuple[bool, Evidence]]):
    """The statement's reading of one mode: (value, evidence), a conflict, or None if not mentioned."""
    if not found:
        return None
    yes = [e for v, e in found if v]
    no = [e for v, e in found if not v]
    if yes and no and not CHANGED.search(found[-1][1].context):
        return _said_both(yes[0], no[0])
    return found[-1]


def _read_distance(segs, used: Set[int]) -> Optional[Requirement]:
    for i, seg in segs:
        m = DISTANCE.search(seg)
        if m:
            used.add(i)
            return Requirement(_number(m.group(1)), STATED, [Evidence(m.group(0), "travel limit", seg)])
    for i, seg in segs:
        m = TRAVEL_TIME.search(seg)
        if m:
            used.add(i)
            return Requirement(None, STATED, [Evidence(m.group(0), "travel time", seg)],
                               note="They gave a travel time, not a distance in miles.")
    return None


def _read_credentials(sentences: List[str], profile: VolunteerNeeds, used: Set[int]) -> None:
    said: Dict[str, Dict[str, Evidence]] = {}   # credential -> status -> first words for it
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
                status, note = CRED_CLAIMED, "The volunteer says they hold it. It is not yet verified."
            else:
                status, note = CRED_UNKNOWN, "Mentioned, but its status is unclear."
            ev = Evidence(m.group(0), "credential", s)
            said.setdefault(cred, {}).setdefault(status, ev)
            both = said[cred]
            if CRED_CLAIMED in both and CRED_NOT_HELD in both and not CHANGED.search(s):
                profile.credentials[cred] = _said_both(both[CRED_CLAIMED], both[CRED_NOT_HELD],
                                                       CRED_UNKNOWN)
            else:
                profile.credentials[cred] = Requirement(status, STATED, [ev], note)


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
            for concept, phrases in found.items():
                ev = Evidence(phrases[0], "concept map", clause)
                kind, cue = phrase_polarity(clause, phrases[0])
                if kind == "refused":
                    profile.avoid[concept] = Preference(concept, 1.0, STATED, [ev],
                                                        note=f"Ruled out: \"{cue}\".")
                    profile.preferences.pop(concept, None)
                elif kind == "contrasted":
                    new_prefs.pop(concept, None)   # "one to one rather than in a group": not a wish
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
        # A travel limit suggests in person, but never replaces what the volunteer said earlier.
        earlier = profile.requirements.get("in_person")
        if in_person is None and not (earlier and earlier.known and earlier.source != INFERRED):
            profile.requirements["in_person"] = Requirement(
                True, INFERRED,
                [Evidence(distance.quote, "travel limit implies in person",
                          distance.evidence[0].context)],
                note="Assumed from their travel limit. They didn't say it.")
    for key, reading in (("online", online), ("in_person", in_person)):
        if isinstance(reading, Requirement):   # said both
            profile.requirements[key] = reading
        elif reading:
            profile.requirements[key] = Requirement(reading[0], STATED, [reading[1]])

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

    # "Everything else stays the same" is understood, but says nothing new on its own.
    profile.heard_nothing = not used
    for i, s in enumerate(sentences):
        if CARRY_OVER.search(s):
            used.add(i)
    profile.unused = [s for i, s in enumerate(sentences) if i not in used]
    return profile
