"""Data models for volunteer needs, roles, checks and recommendations."""
from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

# ---- check outcomes and feasibility ----------------------------------------

PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"

CONFIRMED, NEEDS_CHECKING, INFEASIBLE = "confirmed", "needs_checking", "excluded"
FEASIBILITY_LABELS = {CONFIRMED: "CONFIRMED", NEEDS_CHECKING: "NEEDS CONFIRMATION",
                      INFEASIBLE: "EXCLUDED"}

# ---- relevance ---------------------------------------------------------------

STRONG_REL, WEAK_REL, NO_REL = "strong", "weak", "none"
# Links only on how the work is done or who it is for, when the volunteer asked for an activity.
# Never ranked or recommended: it matches how, not what.
FORMAT_ONLY_REL = "format_only"

# Plain-language labels for each dimension on its own
FIT_LABELS = {STRONG_REL: "Strong fit", WEAK_REL: "Partial fit", NO_REL: "No preference match",
              FORMAT_ONLY_REL: "Matches how, not what"}
STATUS_LABELS = {CONFIRMED: "Confirmed", NEEDS_CHECKING: "Needs confirmation",
                 INFEASIBLE: "Excluded"}


def fit_text(level: str) -> str:
    """A fit label as it reads mid-sentence: "strong fit"."""
    return FIT_LABELS[level].lower()


def status_text(status: str) -> str:
    """A status label as it reads mid-sentence: "needs confirmation"."""
    return STATUS_LABELS[status].lower()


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
UNCONFIRMED_CREDENTIALS = (CRED_UNKNOWN, CRED_CLAIMED)   # the volunteer spoke; the fact is still missing

# The weight of a hedged wish ("ideally", "if possible"); a plain wish weighs 1.0
HEDGED_WEIGHT = 0.5

# Uncertainty.kind
MISSING_FACT = "missing_fact"   # a hard check came out UNKNOWN; blocks referral
ASSUMPTION = "assumption"       # a check passed on something nobody stated; worth confirming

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


# ---- vocabulary ------------------------------------------------------------------

WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_NAMES = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday",
             "Fri": "Friday", "Sat": "Saturday", "Sun": "Sunday"}
PERIODS = ("morning", "afternoon", "daytime", "evening")
REQUIREMENT_FIELDS = ("days", "periods", "online", "in_person", "max_distance_miles")


def in_order(values: Iterable[str], universe: Tuple[str, ...]) -> Tuple[str, ...]:
    """The values that appear in `universe` (such as WEEK or PERIODS), in its order."""
    chosen = set(values)
    return tuple(v for v in universe if v in chosen)


def format_miles(n: float) -> str:
    return f"{n:g} mile" + ("" if n == 1 else "s")


def ordinal(n: int) -> str:
    """A place on the shortlist in words people use: 1st, 2nd, 3rd, 4th, 11th, 21st."""
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]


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
