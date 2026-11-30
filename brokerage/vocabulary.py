"""The engine's shared codes: check outcomes, statuses, match levels, evidence sources and the days and
times of day. Every stage agrees on these. How they read on a page is in wording.py; the data types that
carry them are in domain.py."""
from __future__ import annotations

from typing import Iterable, Optional, Tuple


# ---- check outcomes and feasibility ----------------------------------------

PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"

CONFIRMED, NEEDS_CHECKING, INFEASIBLE = "confirmed", "needs_checking", "excluded"

# ---- relevance ---------------------------------------------------------------

STRONG_REL, WEAK_REL, NO_REL = "strong", "weak", "none"
# Links only on how the work is done or who it is for, when the volunteer asked for an activity.
# Never ranked or recommended: it matches how, not what.
FORMAT_ONLY_REL = "format_only"

# ---- match levels: relevance x feasibility -------------------------------------

STRONG_AND_FEASIBLE = "strong_and_feasible"
WEAK_AND_FEASIBLE = "feasible_but_weakly_relevant"
RELEVANT_UNCERTAIN = "relevant_but_uncertain"
RELEVANT_INFEASIBLE = "relevant_but_infeasible"
NOT_RELEVANT = "not_relevant"


def match_level_of(candidate: bool, relevance: str, feasibility: Optional[str]) -> str:
    """The match level, from relevance and feasibility alone. Ranking plays no part."""
    if not candidate or relevance in (NO_REL, FORMAT_ONLY_REL):
        return NOT_RELEVANT
    if feasibility == INFEASIBLE:
        return RELEVANT_INFEASIBLE
    if feasibility == NEEDS_CHECKING:
        return RELEVANT_UNCERTAIN
    return STRONG_AND_FEASIBLE if relevance == STRONG_REL else WEAK_AND_FEASIBLE


# ---- the four information layers -----------------------------------------------

VOLUNTEER_SAID = "volunteer_said"   # Evidence origin: the volunteer's own words
RECORD_SAYS = "record_says"         # Evidence origin: the provider's record
SCENARIO_CONTROL = "scenario_control"   # Evidence origin: set by the panel, not said by anyone
CASE_FILE = "case_file"                 # Evidence origin and source: the supplied structured case file

# How an interpreted volunteer value was reached
STATED = "stated"            # read directly from the volunteer's words
INFERRED = "inferred"        # concluded from their words (always surfaced as an assumption)
CORRECTED = "corrected"      # edited in the simulation's scenario controls
VERIFIED = "verified"        # a coordinator confirmed it (credentials only)
NOT_STATED = "not_stated"    # nothing said: UNKNOWN

# How an opportunity attribute was reached
RECORD = "record"                  # the record states it. The attribute only transcribes it
DERIVED = "derived"                # the system derived it from the record's wording
NOT_RECORDED = "not_recorded"      # the record does not say: UNKNOWN
NOT_APPLICABLE = "not_applicable"  # e.g. travel distance for an online role

# NFR2: one evidence vocabulary across both sides
SUPPLIED, DERIVED_KIND, INFERRED_KIND, MISSING, NOT_APPLICABLE_KIND = (
    "supplied", "derived", "inferred", "missing", "not applicable")
EVIDENCE_KIND = {
    STATED: SUPPLIED, CORRECTED: SUPPLIED, VERIFIED: SUPPLIED, CASE_FILE: SUPPLIED,
    INFERRED: INFERRED_KIND,
    NOT_STATED: MISSING, RECORD: SUPPLIED, DERIVED: DERIVED_KIND, NOT_RECORDED: MISSING,
    NOT_APPLICABLE: NOT_APPLICABLE_KIND,
}


def evidence_kind(source: str) -> str:
    return EVIDENCE_KIND.get(source, MISSING)


# ---- credentials, uncertainty and check bases -------------------------------------

# What the volunteer holds. None means nothing has been said about it.
CRED_VERIFIED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN = "verified", "claimed", "not_held", "unknown"
CREDENTIAL_STATUSES = (CRED_VERIFIED, CRED_CLAIMED, CRED_NOT_HELD, CRED_UNKNOWN)
UNCONFIRMED_CREDENTIALS = (CRED_UNKNOWN, CRED_CLAIMED)   # the volunteer spoke. The fact is still missing

# The weight of a hedged wish ("ideally", "if possible"); a plain wish weighs 1.0
HEDGED_WEIGHT = 0.5

# Uncertainty.kind
MISSING_FACT = "missing_fact"   # a hard check came out UNKNOWN; blocks referral
ASSUMPTION = "assumption"       # a check passed on something nobody stated. Worth confirming

# Uncertainty.side: who can resolve it
SIDE_VOLUNTEER, SIDE_LISTING = "volunteer", "listing"

# ConstraintCheck.basis, for a PASS that must not be read as an ordinary pass
BASIS_NOT_LISTED = "not_listed"   # the listing states no requirement (not proof that none exists)
BASIS_VERIFIED = "verified"       # a coordinator verified the credential

# A role requirement the concept map does not recognise is kept, with this prefix
UNRECOGNISED = "unrecognised:"

# Field names: plain requirements ("days") vs prefixed ones ("credential.x", "preference.x")
CREDENTIAL_PREFIX, PREFERENCE_PREFIX, AVOID_PREFIX = "credential.", "preference.", "avoid."


def is_requirement_field(name: str) -> bool:
    """True for a plain volunteer requirement such as "days", false for "credential.x"."""
    return "." not in name


# ---- days and times of day---------------------------------------------------------

WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_NAMES = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday",
             "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}
PERIODS = ("morning", "afternoon", "daytime", "evening")
REQUIREMENT_FIELDS = ("days", "periods", "online", "in_person", "max_distance_miles")


def in_order(values: Iterable[str], universe: Tuple[str, ...]) -> Tuple[str, ...]:
    """The values that appear in `universe` (such as WEEK or PERIODS), in its order."""
    chosen = set(values)
    return tuple(v for v in universe if v in chosen)
