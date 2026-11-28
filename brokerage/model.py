"""Domain model for the brokerage system.

Everything the pipeline produces is one of these plain dataclasses, so every
stage can be inspected, serialised to JSON for the interface, and compared
between simulation steps.

Ideas that run through the model:
- A volunteer fact is never a bare value. A Fact records where the value came
  from (stated, inferred, corrected, verified) and the exact words behind it.
  A value of None means UNKNOWN, never "assume yes".
- An opportunity has two layers: the provider's record, verbatim, and
  Attributes derived from it. Each Attribute says whether the record states it
  explicitly (RECORD) or the system derived it (DERIVED), so derived concepts
  cannot masquerade as provider facts.
- A hard check is three-valued: PASS, FAIL or UNKNOWN.
- A recommendation is RELEVANT + FEASIBLE + SUFFICIENTLY EVIDENCED.
"""
from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from typing import Any, Dict, List, Optional, Tuple

# Check outcomes
PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"

# Feasibility of a candidate (FR9)
CONFIRMED, NEEDS_CHECKING, EXCLUDED_FEAS = "confirmed", "needs_checking", "excluded"
FEASIBILITY_LABELS = {CONFIRMED: "CONFIRMED", NEEDS_CHECKING: "NEEDS CHECKING",
                      EXCLUDED_FEAS: "EXCLUDED"}

# Where a volunteer fact came from
STATED = "stated"            # the volunteer's own words say it
INFERRED = "inferred"        # follows from what they said (always surfaced as an assumption)
CORRECTED = "corrected"      # the panel edited the interpretation
VERIFIED = "verified"        # a coordinator confirmed it (credentials only)
NOT_STATED = "not_stated"    # nothing said: the value is UNKNOWN

# Where an opportunity attribute came from
RECORD = "record"                  # the provider's record says this explicitly
DERIVED = "derived"                # the system derived it from the record's wording
NOT_RECORDED = "not_recorded"      # the record does not say
NOT_APPLICABLE = "not_applicable"  # e.g. travel distance for an online role

# NFR2: the four kinds of evidence, used on both sides of every match.
SUPPLIED, DERIVED_KIND, INFERRED_KIND, MISSING, NOT_APPLICABLE_KIND = (
    "supplied", "derived", "inferred", "missing", "not applicable")
EVIDENCE_KIND = {
    STATED: SUPPLIED, CORRECTED: SUPPLIED, VERIFIED: SUPPLIED,   # the volunteer or a person said so
    INFERRED: INFERRED_KIND,                                      # the system concluded it
    NOT_STATED: MISSING,
    RECORD: SUPPLIED,                                             # the provider's record says so
    DERIVED: DERIVED_KIND,                                        # the system derived it from the record
    NOT_RECORDED: MISSING,
    NOT_APPLICABLE: NOT_APPLICABLE_KIND,
}


def evidence_kind(source: str) -> str:
    return EVIDENCE_KIND.get(source, MISSING)


def format_miles(n: float) -> str:
    return f"{n:g} mile" + ("" if n == 1 else "s")


WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_NAMES = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday",
             "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}
PERIODS = ("morning", "afternoon", "daytime", "evening")

# The hard-constraint fields of a volunteer profile
FACT_FIELDS = ("days", "periods", "online", "in_person", "max_distance_miles")

# Categories
STRONG = "strong_fit"
VIABLE = "weaker_viable_fit"
UNCONFIRMED = "relevant_needs_checking"
EXCLUDED = "excluded"
NOT_CANDIDATE = "not_candidate"
UNSUPPORTED = "proposed_without_evidence"   # retrieval proposed it, but no preference is supported

CATEGORY_LABELS = {
    STRONG: "Strong fit",
    VIABLE: "Weaker but viable fit",
    UNCONFIRMED: "Relevant, needs checking",
    EXCLUDED: "Excluded",
    NOT_CANDIDATE: "Not a candidate",
    UNSUPPORTED: "Proposed, but no supporting evidence",
}


@dataclass
class Evidence:
    quote: str          # the exact words the rule matched
    rule: str           # which interpretation rule fired
    context: str = ""   # the surrounding sentence or clause


@dataclass
class Fact:
    value: Any = None
    source: str = NOT_STATED
    evidence: List[Evidence] = field(default_factory=list)
    note: str = ""
    carried: bool = False   # True if it came from an earlier step of the journey

    @property
    def known(self) -> bool:
        return self.value is not None


@dataclass
class Preference:
    concept: str        # an activity concept, or a delivery-mode preference
    weight: float
    source: str
    evidence: List[Evidence] = field(default_factory=list)
    note: str = ""
    carried: bool = False


@dataclass
class VolunteerProfile:
    """The structured representation of a volunteer, built from their words."""
    facts: Dict[str, Fact] = field(default_factory=dict)        # hard constraints
    credentials: Dict[str, Fact] = field(default_factory=dict)  # verified/claimed/not_held/unknown
    preferences: Dict[str, Preference] = field(default_factory=dict)  # soft, weighted
    avoid: Dict[str, Preference] = field(default_factory=dict)  # activities ruled out (hard)
    statements: List[str] = field(default_factory=list)
    unused: List[str] = field(default_factory=list)  # sentences no rule could use

    def fact(self, name: str) -> Fact:
        return self.facts.get(name) or Fact()

    def credential(self, name: str) -> Fact:
        return self.credentials.get(name) or Fact()

    def flat(self) -> Dict[str, Any]:
        """Field -> value, used to diff two profiles."""
        out: Dict[str, Any] = {k: self.fact(k).value for k in FACT_FIELDS}
        out.update({f"credential.{k}": f.value for k, f in self.credentials.items()})
        out.update({f"preference.{k}": p.weight for k, p in self.preferences.items()})
        out.update({f"avoid.{k}": True for k in self.avoid})
        return out


@dataclass(frozen=True)
class Attribute:
    """One structured attribute of an opportunity, with its provenance."""
    value: Any
    provenance: str     # RECORD / DERIVED / NOT_RECORDED / NOT_APPLICABLE
    quote: str = ""     # the record's words it rests on
    note: str = ""


@dataclass(frozen=True)
class Opportunity:
    id: str
    title: str
    record: Dict[str, str]            # layer 1: the provider's words, verbatim
    attributes: Dict[str, Attribute]  # layer 2: structured, each with provenance

    def attr(self, name: str) -> Attribute:
        return self.attributes.get(name) or Attribute(None, NOT_RECORDED)

    @property
    def involves(self) -> str:
        return self.record.get("involves", "")

    @property
    def day(self) -> Optional[str]:
        return self.attr("day").value

    @property
    def period(self) -> Optional[str]:
        return self.attr("period").value

    @property
    def mode(self) -> Optional[str]:
        return self.attr("mode").value

    @property
    def distance_miles(self) -> Optional[float]:
        return self.attr("distance_miles").value

    @property
    def requirements(self) -> Tuple[str, ...]:
        return self.attr("requirements").value or ()


@dataclass
class Check:
    name: str
    status: str
    detail: str
    uses: Tuple[str, ...] = ()       # volunteer profile fields this check depended on
    opp_uses: Tuple[str, ...] = ()   # opportunity attributes it depended on
    action: str = ""                 # what a coordinator must do if this is UNKNOWN


@dataclass
class Bridge:
    """How different wording on each side was linked to one concept."""
    concept: str
    volunteer_said: str
    listing_says: str


@dataclass
class Conflict:
    preferred: str
    found: str
    listing_says: str


@dataclass
class Assessment:
    opportunity: Opportunity
    concepts: Dict[str, List[str]]        # derived from the record's activity text
    candidate: bool                       # did retrieval put it forward?
    checks: List[Check]                   # empty when not a candidate
    feasibility: Optional[str]            # confirmed / needs_checking / excluded / None
    bridges: Dict[str, Bridge]            # supported preferences
    missed: List[str]                     # unsupported preferences
    conflicts: List[Conflict]
    score: float
    fit: str                              # strong / partial / none
    category: str
    assumptions: List[str] = field(default_factory=list)  # inferred/derived facts relied on
    band: Optional[int] = None
    rank: Optional[int] = None

    @property
    def unknowns(self) -> List[Check]:
        return [c for c in self.checks if c.status == UNKNOWN]

    @property
    def failures(self) -> List[Check]:
        return [c for c in self.checks if c.status == FAIL]


@dataclass
class BrokerageResult:
    profile: VolunteerProfile
    policy: str
    assessments: List[Assessment]
    recommended: List[Assessment]
    also_viable: List[Assessment]
    excluded: List[Assessment]
    not_candidates: List[Assessment]

    def by_id(self, opp_id: str) -> Assessment:
        return next(a for a in self.assessments if a.opportunity.id == opp_id)

    @property
    def ranked(self) -> List[Assessment]:
        return self.recommended + self.also_viable


def to_jsonable(obj: Any) -> Any:
    """Recursively convert dataclasses, tuples and dicts into JSON-ready values."""
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: to_jsonable(v) for k, v in vars(obj).items()}
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_jsonable(v) for v in obj]
    return obj
