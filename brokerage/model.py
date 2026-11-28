"""Domain model for the brokerage system.

Everything the pipeline produces is one of these plain dataclasses, so every
stage can be inspected, serialised to JSON for an interface, and compared
between simulation steps.

Three ideas run through the model:
- A volunteer fact is never a bare value. It is a Fact that records where the
  value came from (stated, inferred, corrected, verified) and the exact words
  that support it. A value of None means UNKNOWN, never "assume yes".
- A hard check is three-valued: PASS, FAIL or UNKNOWN.
- A recommendation is RELEVANT + FEASIBLE + SUFFICIENTLY EVIDENCED, so each
  opportunity lands in exactly one category (see CATEGORY_LABELS).
"""
from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from typing import Any, Dict, List, Optional, Tuple

# Check outcomes
PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"

# Where a volunteer fact came from
STATED = "stated"            # the volunteer's own words say it
INFERRED = "inferred"        # follows from what they said (shown as an assumption)
CORRECTED = "corrected"      # the panel/coordinator edited the interpretation
VERIFIED = "verified"        # a coordinator confirmed it (credentials only)
NOT_STATED = "not_stated"    # nothing said: the value is UNKNOWN

WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_NAMES = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday",
             "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}
PERIODS = ("morning", "afternoon", "daytime", "evening")

# The hard-constraint fields of a volunteer profile
FACT_FIELDS = ("days", "periods", "online", "in_person", "max_distance_miles")

# Recommendation categories
STRONG = "strong_fit"
VIABLE = "weaker_viable_fit"
UNCONFIRMED = "relevant_unconfirmed"
NOT_RELEVANT = "feasible_not_relevant"
EXCLUDED = "excluded"

CATEGORY_LABELS = {
    STRONG: "Strong fit",
    VIABLE: "Weaker but viable fit",
    UNCONFIRMED: "Relevant but unconfirmed",
    NOT_RELEVANT: "Feasible but not relevant",
    EXCLUDED: "Excluded",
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
    concept: str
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
class Opportunity:
    id: str
    title: str
    involves: str
    when_where: str
    requirement_text: str
    day: Optional[str]
    period: Optional[str]
    mode: Optional[str]
    distance_miles: Optional[float]
    requirements: Tuple[str, ...] = ()

    @classmethod
    def from_record(cls, d: dict) -> "Opportunity":
        r, s = d["record"], d["structured"]
        return cls(d["id"], d["title"], r["involves"], r["when_where"], r.get("requirement", ""),
                   s.get("day"), s.get("period"), s.get("mode"), s.get("distance_miles"),
                   tuple(s.get("requirements", [])))


@dataclass
class Check:
    name: str
    status: str
    detail: str
    uses: Tuple[str, ...] = ()   # profile fields this check depended on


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
    concepts: Dict[str, List[str]]
    checks: List[Check]
    feasibility: str            # confirmed / unconfirmed / excluded
    bridges: Dict[str, Bridge]
    missed: List[str]
    conflicts: List[Conflict]
    score: float
    fit: str                    # strong / partial / none
    category: str
    band: Optional[int] = None  # position of the category under the ranking policy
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
    not_relevant: List[Assessment]
    excluded: List[Assessment]

    def by_id(self, opp_id: str) -> Assessment:
        return next(a for a in self.assessments if a.opportunity.id == opp_id)


def to_jsonable(obj: Any) -> Any:
    """Recursively convert dataclasses, tuples and dicts into JSON-ready values."""
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: to_jsonable(v) for k, v in vars(obj).items()}
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_jsonable(v) for v in obj]
    return obj
