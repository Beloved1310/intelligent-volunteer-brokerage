"""Shared plain-language labels for volunteer values and where each value came from."""
from __future__ import annotations

from typing import Iterable

from .domain import (CASE_FILE, CORRECTED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN, CRED_VERIFIED, DAY_NAMES,
                     INFERRED, NOT_STATED, PERIODS, STATED, VERIFIED, WEEK, format_miles)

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
    return "; ".join(srcs) or "not stated"
