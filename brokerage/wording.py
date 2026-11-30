"""Shared plain-language labels for volunteer values and where each value came from."""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

from .vocabulary import (CASE_FILE, CONFIRMED, CORRECTED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN, CRED_VERIFIED,
                         DAY_NAMES, FORMAT_ONLY_REL, INFEASIBLE, INFERRED, NEEDS_CHECKING, NO_REL, NOT_RELEVANT,
                         NOT_STATED, PERIODS, RELEVANT_INFEASIBLE, RELEVANT_UNCERTAIN, STATED, STRONG_AND_FEASIBLE,
                         STRONG_REL, VERIFIED, WEAK_AND_FEASIBLE, WEAK_REL, WEEK)

if TYPE_CHECKING:   # for type hints only: domain.py does not need this module at run time
    from .domain import Evidence, Requirement

# ---- the engine's codes as they read on a page ----------------------------------

FEASIBILITY_LABELS = {CONFIRMED: "CONFIRMED", NEEDS_CHECKING: "NEEDS CONFIRMATION",
                      INFEASIBLE: "EXCLUDED"}

# Plain-language labels for each dimension on its own
FIT_LABELS = {STRONG_REL: "Strong fit", WEAK_REL: "Partial fit", NO_REL: "No preference match",
              FORMAT_ONLY_REL: "Matches how, not what"}
STATUS_LABELS = {CONFIRMED: "Confirmed", NEEDS_CHECKING: "Needs confirmation",
                 INFEASIBLE: "Excluded"}

MATCH_LABELS = {
    STRONG_AND_FEASIBLE: "Strong match",
    WEAK_AND_FEASIBLE: "Feasible, weaker match",
    RELEVANT_UNCERTAIN: "Relevant, needs confirmation",
    RELEVANT_INFEASIBLE: "Relevant, but not possible",
    NOT_RELEVANT: "Not relevant",
}

LAYERS = {
    "said": "What the volunteer said",
    "interpreted": "What the system interpreted",
    "record": "What the opportunity record says",
    "derived": "What the system derived",
}


def fit_text(level: str) -> str:
    """A fit label as it reads mid-sentence: "strong fit"."""
    return FIT_LABELS[level].lower()


def status_text(status: str) -> str:
    """A status label as it reads mid-sentence: "needs confirmation"."""
    return STATUS_LABELS[status].lower()


def format_miles(n: float) -> str:
    return f"{n:g} mile" + ("" if n == 1 else "s")


def ordinal(n: int) -> str:
    """A place on the shortlist in words people use: 1st, 2nd, 3rd, 4th, 11th, 21st."""
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]


# ---- a volunteer who said both ---------------------------------------------------

# Who the sentence is for: a note about the volunteer, the coordinator's check, or the volunteer.
SAID_BOTH_SUBJECT = {"note": "They", "coordinator": "the volunteer", "volunteer": "You"}


def _words(e: Evidence) -> str:
    return (e.context or e.quote).strip(" .!?;,")


def said_both(fact: Requirement, reader: str = "note") -> str:
    """'They said both "a" and "b".', worded for its reader. The volunteer is also asked which."""
    yes, no = fact.evidence[0], fact.evidence[1]
    sentence = f"{SAID_BOTH_SUBJECT[reader]} said both \"{_words(yes)}\" and \"{_words(no)}\"."
    return sentence + (" Which is right?" if reader == "volunteer" else "")


# ---- volunteer values ------------------------------------------------------------

# How each credential status reads on the page.
CREDENTIAL_TEXT = {CRED_VERIFIED: "verified", CRED_CLAIMED: "says they hold it",
                   CRED_NOT_HELD: "not held", CRED_UNKNOWN: "not sure"}

FIELD_LABELS = {"days": "Days available", "periods": "Times of day", "online": "Can volunteer online",
                "in_person": "Can volunteer in person", "max_distance_miles": "Travel limit"}


def value_text(field: str, value) -> str:
    if value is None:
        return "unknown"
    if field == "days":
        return ", ".join(DAY_NAMES[d] for d in value) or "none"
    if field == "periods":
        return ", ".join(value) or "none"
    if field == "max_distance_miles":
        return format_miles(value)
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def days_text(days) -> str:
    if tuple(days) == WEEK[:5]:
        return "weekdays"
    if tuple(days) == WEEK:
        return "any day"
    return ", ".join(DAY_NAMES[d] for d in days) or "no days"


_PLURAL = {"morning": "mornings", "afternoon": "afternoons", "daytime": "daytimes",
           "evening": "evenings"}


def availability_phrase(days, periods) -> str:
    if days is None and periods is None:
        return "not stated"
    if days is not None and tuple(days) == WEEK[:5]:
        when = "weekday"
    elif days is not None and tuple(days) == WEEK[5:]:
        when = "weekend"
    elif days is not None and tuple(days) == WEEK:
        when = "any day,"
    else:
        when = " and ".join(DAY_NAMES[d] for d in days) if days else "days not stated,"
    if periods is None:
        return f"{when} (times not stated)"
    if tuple(periods) == PERIODS:
        return f"{when} any time".replace(",,", ",")
    return f"{when} " + " and ".join(_PLURAL[p] for p in periods)


SOURCE_TEXT = {STATED: "from the volunteer's words", INFERRED: "assumed from the volunteer's words",
               CORRECTED: "set in the controls", VERIFIED: "verified by a coordinator",
               CASE_FILE: "from the supplied case file", NOT_STATED: "not stated"}


def source_text(items: Iterable) -> str:
    """Where a value came from, in words: never implies text extraction it didn't do."""
    srcs = []
    for it in items:
        known = getattr(it, "known", True) and getattr(it, "value", True) is not None
        src = getattr(it, "source", NOT_STATED) if known else NOT_STATED
        txt = SOURCE_TEXT.get(src, src)
        if txt not in srcs:
            srcs.append(txt)
    return " · ".join(srcs) or "not stated"
