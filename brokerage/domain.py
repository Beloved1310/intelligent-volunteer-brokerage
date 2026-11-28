"""Domain model for the brokerage system.

The model is organised around two separations that everything else depends on.

1. RELEVANCE, FEASIBILITY and RANKING are separate objects.
   A MatchEvaluation holds a Relevance (does it offer what the volunteer wants?),
   a Feasibility (can the volunteer actually take it up?) and, only for viable
   roles, a RankingDecision. The match level is a pure function of the first
   two (match_level_of), so an opportunity can be:
       strongly relevant and feasible        -> strong_and_feasible
       feasible but weakly relevant          -> feasible_but_weakly_relevant
       relevant but uncertain                -> relevant_but_uncertain
       relevant but infeasible               -> relevant_but_infeasible
       not relevant (however feasible)       -> not_relevant

2. Four layers of information are never mixed.
       what the volunteer said        Evidence(origin=VOLUNTEER_SAID)   quotes from their statement
       what the system interpreted    Requirement / Preference          values, each citing that evidence
       what the opportunity record says  Opportunity.record and Attribute(provenance=RECORD)
       what the system derived        Attribute(provenance=DERIVED) and derived activity concepts
   A value of None always means UNKNOWN, never "assume yes".

Every object is a plain dataclass, serialisable with to_jsonable().
"""
from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from typing import Any, Dict, List, Optional, Tuple

# ---- check outcomes and feasibility ----------------------------------------

PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"

CONFIRMED, NEEDS_CHECKING, INFEASIBLE = "confirmed", "needs_checking", "excluded"
FEASIBILITY_LABELS = {CONFIRMED: "CONFIRMED", NEEDS_CHECKING: "NEEDS CONFIRMATION",
                      INFEASIBLE: "EXCLUDED"}

# ---- relevance ---------------------------------------------------------------

STRONG_REL, WEAK_REL, NO_REL = "strong", "weak", "none"

# Plain-language labels for each dimension on its own
FIT_LABELS = {STRONG_REL: "Strong fit", WEAK_REL: "Partial fit", NO_REL: "No preference match"}
STATUS_LABELS = {"confirmed": "Confirmed", "needs_checking": "Needs confirmation",
                 "excluded": "Excluded"}

# ---- match levels: relevance x feasibility -------------------------------------

STRONG_AND_FEASIBLE = "strong_and_feasible"
WEAK_AND_FEASIBLE = "feasible_but_weakly_relevant"
RELEVANT_UNCERTAIN = "relevant_but_uncertain"
RELEVANT_INFEASIBLE = "relevant_but_infeasible"
NOT_RELEVANT = "not_relevant"

MATCH_LABELS = {
    STRONG_AND_FEASIBLE: "Strong match",
    WEAK_AND_FEASIBLE: "Feasible, weaker match",
    RELEVANT_UNCERTAIN: "Relevant, needs confirmation",
    RELEVANT_INFEASIBLE: "Relevant, but not possible",
    NOT_RELEVANT: "Not relevant",
}


def match_level_of(candidate: bool, relevance: str, feasibility: Optional[str]) -> str:
    """The match level, from relevance and feasibility alone. Ranking plays no part."""
    if not candidate or relevance == NO_REL:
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

LAYERS = {
    "said": "What the volunteer said",
    "interpreted": "What the system interpreted",
    "record": "What the opportunity record says",
    "derived": "What the system derived",
}

# How an interpreted volunteer value was reached
STATED = "stated"            # read directly from the volunteer's words
INFERRED = "inferred"        # concluded from their words (always surfaced as an assumption)
CORRECTED = "corrected"      # edited in the simulation's scenario controls
VERIFIED = "verified"        # a coordinator confirmed it (credentials only)
NOT_STATED = "not_stated"    # nothing said: UNKNOWN

# How an opportunity attribute was reached
RECORD = "record"                  # the record states it; the attribute only transcribes it
DERIVED = "derived"                # the system derived it from the record's wording
NOT_RECORDED = "not_recorded"      # the record does not say: UNKNOWN
NOT_APPLICABLE = "not_applicable"  # e.g. travel distance for an online role

# NFR2: one evidence vocabulary across both sides
SUPPLIED, DERIVED_KIND, INFERRED_KIND, MISSING, NOT_APPLICABLE_KIND = (
    "supplied", "derived", "inferred", "missing", "not applicable")
EVIDENCE_KIND = {
    STATED: SUPPLIED, CORRECTED: SUPPLIED, VERIFIED: SUPPLIED, "case_file": SUPPLIED,
    INFERRED: INFERRED_KIND,
    NOT_STATED: MISSING, RECORD: SUPPLIED, DERIVED: DERIVED_KIND, NOT_RECORDED: MISSING,
    NOT_APPLICABLE: NOT_APPLICABLE_KIND,
}


def evidence_kind(source: str) -> str:
    return EVIDENCE_KIND.get(source, MISSING)


# ---- vocabulary ------------------------------------------------------------------

WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_NAMES = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday",
             "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}
PERIODS = ("morning", "afternoon", "daytime", "evening")
REQUIREMENT_FIELDS = ("days", "periods", "online", "in_person", "max_distance_miles")


def format_miles(n: float) -> str:
    return f"{n:g} mile" + ("" if n == 1 else "s")


# ---- volunteer side --------------------------------------------------------------

@dataclass
class Evidence:
    """A piece of source text. `origin` says whose words they are."""
    quote: str
    rule: str = ""
    context: str = ""
    origin: str = VOLUNTEER_SAID


@dataclass
class Requirement:
    """An interpreted hard requirement of the volunteer (or a credential it depends on).

    `value` is the system's interpretation; `evidence` is what the volunteer said.
    """
    value: Any = None
    source: str = NOT_STATED
    evidence: List[Evidence] = field(default_factory=list)
    note: str = ""
    carried: bool = False   # came from an earlier step of the journey

    @property
    def known(self) -> bool:
        return self.value is not None


@dataclass
class Preference:
    """An interpreted soft preference: affects ranking, never feasibility."""
    concept: str
    weight: float
    source: str
    evidence: List[Evidence] = field(default_factory=list)
    note: str = ""
    carried: bool = False


@dataclass
class VolunteerNeeds:
    """The structured representation of a volunteer, built from what they said."""
    requirements: Dict[str, Requirement] = field(default_factory=dict)   # hard
    credentials: Dict[str, Requirement] = field(default_factory=dict)    # verified/claimed/not_held/unknown
    preferences: Dict[str, Preference] = field(default_factory=dict)     # soft, weighted
    avoid: Dict[str, Preference] = field(default_factory=dict)           # activities ruled out (hard)
    statements: List[str] = field(default_factory=list)                  # what the volunteer said, verbatim
    unused: List[str] = field(default_factory=list)                      # sentences no rule could use

    def requirement(self, name: str) -> Requirement:
        return self.requirements.get(name) or Requirement()

    def credential(self, name: str) -> Requirement:
        return self.credentials.get(name) or Requirement()

    def flat(self) -> Dict[str, Any]:
        """Field -> value, used to diff two versions of the needs."""
        out: Dict[str, Any] = {k: self.requirement(k).value for k in REQUIREMENT_FIELDS}
        out.update({f"credential.{k}": f.value for k, f in self.credentials.items()})
        out.update({f"preference.{k}": p.weight for k, p in self.preferences.items()})
        out.update({f"avoid.{k}": True for k in self.avoid})
        return out


# ---- opportunity side ------------------------------------------------------------

@dataclass(frozen=True)
class Attribute:
    """One structured attribute of an opportunity. `provenance` says record vs derived."""
    value: Any
    provenance: str
    quote: str = ""     # the record's words it rests on
    note: str = ""

    @property
    def evidence(self) -> Optional[Evidence]:
        return Evidence(self.quote, "record parser", origin=RECORD_SAYS) if self.quote else None


@dataclass(frozen=True)
class Opportunity:
    id: str
    title: str
    record: Dict[str, str]            # what the record says, verbatim
    attributes: Dict[str, Attribute]  # structured, each with provenance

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
        """The role's eligibility requirements (codes), as transcribed from the record."""
        return self.attr("requirements").value or ()


# ---- pipeline stage outputs --------------------------------------------------------

@dataclass
class Retrieval:
    """Stage: retrieval. A proposal, not a decision."""
    opportunity: Opportunity
    concepts: Dict[str, List[str]]   # activity concepts derived from the record
    shared: List[str]                # activity concepts the volunteer also asked for
    candidate: bool                  # proposed for checking?
    reason: str
    method: str = "concept"


@dataclass
class ConstraintCheck:
    """Stage: feasibility. One deterministic hard check."""
    name: str
    status: str                      # PASS / FAIL / UNKNOWN
    detail: str
    uses: Tuple[str, ...] = ()       # volunteer needs it relied on
    opp_uses: Tuple[str, ...] = ()   # opportunity attributes it relied on
    action: str = ""                 # what a coordinator must do if UNKNOWN
    confirm: str = ""                # completes "Before referral, confirm ..." if UNKNOWN
    basis: str = ""                  # "not_listed" (no requirement stated) or "verified" (by a coordinator)


@dataclass
class Feasibility:
    status: Optional[str]            # confirmed / needs_checking / excluded; None if not checked
    checks: List[ConstraintCheck] = field(default_factory=list)

    @property
    def unknowns(self) -> List[ConstraintCheck]:
        return [c for c in self.checks if c.status == UNKNOWN]

    @property
    def failures(self) -> List[ConstraintCheck]:
        return [c for c in self.checks if c.status == FAIL]


@dataclass
class Bridge:
    """How different wording on each side was linked to one concept."""
    concept: str
    volunteer_said: str
    listing_says: str
    said_by: str = VOLUNTEER_SAID   # where the volunteer side came from: their words, a case file, a control

    @property
    def from_words(self) -> bool:
        return self.said_by == VOLUNTEER_SAID and bool(self.volunteer_said)

    def volunteer_side(self, who: str = "the volunteer") -> str:
        """'the volunteer said "x"', or the honest alternative when nobody said it."""
        if self.from_words:
            return f"{who} said \"{self.volunteer_said}\""
        if self.said_by == CASE_FILE:
            return "the supplied case file lists it"
        return "it was set in the scenario controls"


@dataclass
class Conflict:
    preferred: str
    found: str
    listing_says: str


@dataclass
class Relevance:
    """Stage: preference fit. Does the role offer what the volunteer wants?"""
    level: str                                    # strong / weak / none
    supported: Dict[str, Bridge] = field(default_factory=dict)
    unsupported: List[str] = field(default_factory=list)
    conflicts: List[Conflict] = field(default_factory=list)
    score: float = 0.0                            # weighted share of preferences supported


@dataclass
class Uncertainty:
    """Stage: uncertainty assessment. Something the system could not establish."""
    kind: str            # "missing_fact" (an UNKNOWN check) or "assumption" (inferred/derived)
    about: str           # check name, or the field the assumption concerns
    side: str            # "volunteer" or "listing"
    detail: str
    action: str = ""
    blocks_referral: bool = True
    confirm: str = ""    # completes "Before referral, confirm ..."


@dataclass
class RankingDecision:
    """Stage: ranking. Only viable roles are ranked."""
    policy: str
    band: int
    rank: int = 0
    reason: str = ""


@dataclass
class MatchEvaluation:
    """Everything the pipeline concluded about one opportunity, kept in separate parts."""
    opportunity: Opportunity
    retrieval: Retrieval
    relevance: Relevance
    feasibility: Feasibility
    uncertainties: List[Uncertainty]
    match_level: str
    ranking: Optional[RankingDecision] = None

    # convenience accessors (read-only views of the parts)
    @property
    def candidate(self) -> bool:
        return self.retrieval.candidate

    @property
    def concepts(self) -> Dict[str, List[str]]:
        return self.retrieval.concepts

    @property
    def checks(self) -> List[ConstraintCheck]:
        return self.feasibility.checks

    @property
    def unknowns(self) -> List[ConstraintCheck]:
        return self.feasibility.unknowns

    @property
    def failures(self) -> List[ConstraintCheck]:
        return self.feasibility.failures

    @property
    def bridges(self) -> Dict[str, Bridge]:
        return self.relevance.supported

    @property
    def missed(self) -> List[str]:
        return self.relevance.unsupported

    @property
    def conflicts(self) -> List[Conflict]:
        return self.relevance.conflicts

    @property
    def score(self) -> float:
        return self.relevance.score

    @property
    def assumptions(self) -> List[str]:
        return [u.detail for u in self.uncertainties if u.kind == "assumption"]

    @property
    def rank(self) -> Optional[int]:
        return self.ranking.rank if self.ranking else None


@dataclass
class Explanation:
    """Stage: explanation. Evidence-based reasons, in ordinary language."""
    headline: str                 # one grounded sentence, e.g. "Strong fit because ..."
    match_label: str              # e.g. "Strong match" (relevance x feasibility)
    confirmation: str             # CONFIRMED / NEEDS CHECKING
    fit_label: str                # relevance only: "Strong fit" / "Partial fit"
    status_label: str             # feasibility only: "Confirmed" / "Needs confirmation" / "Excluded"
    evidence: str                 # one short, quoted, evidence-based sentence
    why: List[str]                # bridges between the volunteer's and the listing's words
    when_where: str               # only what the record supports
    next_step: str
    volunteer_heading: str


@dataclass
class CoordinatorBrief:
    """Stage: coordinator decision support. What must I know before acting?"""
    verdict: str
    eligibility: str
    why_matched: List[str]
    preferences_satisfied: List[str]
    preferences_not_satisfied: List[str]
    checks: List[Dict[str, str]]
    outstanding: List[str]        # uncertain facts
    conflicts: List[str]
    assumptions: List[str]
    actions: List[str]            # what to do before referral
    score_explained: str
    rank_reason: str
    resolvable_credentials: List[str]
    confirm_before_referral: List[str]   # each completes "Before referral, confirm ..."
    check_with_organisation: List[str]   # facts the listing doesn't establish
    ask_the_volunteer: List[str]         # facts or flexibility only the volunteer can confirm
    worth_confirming: List[str]          # assumptions that don't block referral
    why_considered: str
    record_says: Dict[str, str]
    system_derived: List[str]
    decision_note: str


@dataclass
class Recommendation:
    rank: int
    evaluation: MatchEvaluation
    explanation: Explanation
    brief: CoordinatorBrief


@dataclass
class BrokerageResult:
    needs: VolunteerNeeds
    policy: str
    evaluations: List[MatchEvaluation]
    recommendations: List[Recommendation]     # at most three, never padded
    also_viable: List[Recommendation]
    excluded: List[MatchEvaluation]           # relevant but infeasible
    not_relevant: List[MatchEvaluation]

    def by_id(self, opp_id: str) -> MatchEvaluation:
        return next(e for e in self.evaluations if e.opportunity.id == opp_id)

    @property
    def ranked(self) -> List[MatchEvaluation]:
        return [r.evaluation for r in self.recommendations + self.also_viable]

    @property
    def recommended(self) -> List[MatchEvaluation]:
        return [r.evaluation for r in self.recommendations]

    @property
    def profile(self) -> VolunteerNeeds:   # older name, kept for the scenario tools
        return self.needs


def to_jsonable(obj: Any) -> Any:
    """Recursively convert dataclasses, tuples and dicts into JSON-ready values."""
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: to_jsonable(v) for k, v in vars(obj).items()}
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_jsonable(v) for v in obj]
    return obj
