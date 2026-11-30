"""The data types the pipeline passes along: a volunteer's needs, a role, each stage's output and the
final result. The codes they carry are in vocabulary.py; how those codes read on a page is in wording.py."""
from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from typing import Any, Dict, List, Optional, Tuple

from .vocabulary import (ASSUMPTION, AVOID_PREFIX, CASE_FILE, CREDENTIAL_PREFIX, DAY_NAMES, FAIL, INFEASIBLE,
                         NOT_RECORDED, NOT_STATED, PREFERENCE_PREFIX, RECORD_SAYS, REQUIREMENT_FIELDS, UNKNOWN,
                         VOLUNTEER_SAID)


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
    """An interpreted hard requirement. Its source and evidence show how it was set."""
    value: Any = None
    source: str = NOT_STATED
    evidence: List[Evidence] = field(default_factory=list)
    note: str = ""
    carried: bool = False   # came from an earlier step of the journey
    conflict: bool = False  # one statement said both: unknown until the volunteer says which (decision 03)

    @property
    def known(self) -> bool:
        return self.value is not None

    @property
    def quote(self) -> str:
        """The first words this was read from, or "" if it was not read from words."""
        return self.evidence[0].quote if self.evidence else ""


@dataclass
class Preference:
    """An interpreted soft preference: affects ranking, never feasibility."""
    concept: str
    weight: float
    source: str
    evidence: List[Evidence] = field(default_factory=list)
    note: str = ""
    carried: bool = False

    @property
    def quote(self) -> str:
        """The first words this was read from, or "" if it was set another way."""
        return self.evidence[0].quote if self.evidence else ""


@dataclass
class VolunteerNeeds:
    """The structured representation of a volunteer, built from what they said."""
    requirements: Dict[str, Requirement] = field(default_factory=dict)   # hard
    credentials: Dict[str, Requirement] = field(default_factory=dict)    # verified/claimed/not_held/unknown
    preferences: Dict[str, Preference] = field(default_factory=dict)     # soft, weighted
    avoid: Dict[str, Preference] = field(default_factory=dict)           # activities ruled out (hard)
    statements: List[str] = field(default_factory=list)                  # what the volunteer said, verbatim
    unused: List[str] = field(default_factory=list)                      # sentences no rule could use
    heard_nothing: bool = False   # the latest statement had words, but no rule recognised any of them

    def requirement(self, name: str) -> Requirement:
        return self.requirements.get(name) or Requirement()

    def credential(self, name: str) -> Requirement:
        return self.credentials.get(name) or Requirement()

    def flat(self) -> Dict[str, Any]:
        """Field -> value, used to diff two versions of the needs."""
        out: Dict[str, Any] = {k: self.requirement(k).value for k in REQUIREMENT_FIELDS}
        out.update({CREDENTIAL_PREFIX + k: f.value for k, f in self.credentials.items()})
        out.update({PREFERENCE_PREFIX + k: p.weight for k, p in self.preferences.items()})
        out.update({AVOID_PREFIX + k: True for k in self.avoid})
        return out


# ---- opportunity side ------------------------------------------------------------

@dataclass(frozen=True)
class Attribute:
    """One structured attribute of an opportunity. `provenance` says record vs derived."""
    value: Any
    provenance: str
    quote: str = ""     # the record's words it rests on
    note: str = ""
    conflict: bool = False   # the record says two things that cannot both hold: unknown, never a guess (decision 03)

    @property
    def evidence(self) -> Optional[Evidence]:
        return Evidence(self.quote, "record parser", origin=RECORD_SAYS) if self.quote else None


@dataclass(frozen=True)
class Opportunity:
    id: str
    title: str
    record: Dict[str, str]            # what the record says, verbatim
    attributes: Dict[str, Attribute]  # structured, each with provenance
    # Organisational details for coordinators only (venue address, contact, internal notes). Kept out of
    # the record, so no rule, volunteer view or open-data export can read them (decision 08).
    restricted: Dict[str, str] = field(default_factory=dict)

    def attr(self, name: str) -> Attribute:
        return self.attributes.get(name) or Attribute(None, NOT_RECORDED)

    @property
    def involves(self) -> str:
        return self.record.get("involves", "")

    @property
    def day(self) -> Optional[str]:
        """The day, when the record gives exactly one."""
        return self.attr("day").value

    @property
    def days(self) -> Tuple[str, ...]:
        """Every day the record names, in order: one, several, or none."""
        return tuple(self.attr("days").value or ())

    @property
    def schedule(self) -> str:
        """The days and time of day in words: "Wednesday and Thursday evening"."""
        names = " and ".join(DAY_NAMES.get(d, d) for d in self.days)
        return f"{names} {self.period}" if names and self.period else ""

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
    basis: str = ""                  # BASIS_NOT_LISTED or BASIS_VERIFIED; "" for an ordinary result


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
    kind: str            # MISSING_FACT (an UNKNOWN check) or ASSUMPTION (inferred/derived)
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
        return [u.detail for u in self.uncertainties if u.kind == ASSUMPTION]

    @property
    def rank(self) -> Optional[int]:
        return self.ranking.rank if self.ranking else None


@dataclass
class Explanation:
    """Stage: explanation. Evidence-based reasons, in ordinary language."""
    headline: str                 # one grounded sentence, e.g. "Strong fit because ..."
    match_label: str              # e.g. "Strong match" (relevance x feasibility)
    confirmation: str             # FEASIBILITY_LABELS: CONFIRMED / NEEDS CONFIRMATION / EXCLUDED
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
    def infeasible(self) -> List[MatchEvaluation]:
        """Every opportunity that fails a hard check, relevant or not, with its real reason."""
        return [e for e in self.evaluations if e.feasibility.status == INFEASIBLE]

    @property
    def feasible_not_recommended(self) -> List[MatchEvaluation]:
        """Possible, but outside the top recommendations: first those ranked lower (in rank
        order), then those with no preference match (in catalogue order)."""
        ranked_lower = [r.evaluation for r in self.also_viable]
        unranked = [e for e in self.not_relevant if e.feasibility.status != INFEASIBLE]
        return ranked_lower + unranked


def to_jsonable(obj: Any) -> Any:
    """Recursively convert dataclasses, tuples and dicts into JSON-ready values."""
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: to_jsonable(v) for k, v in vars(obj).items()}
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_jsonable(v) for v in obj]
    return obj
