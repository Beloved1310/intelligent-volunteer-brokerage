// Types for BrokerageService responses. The engine supplies statuses, reasons and ordering.

export type CheckName = "availability" | "mode" | "distance" | "eligibility";

// ---- /api/meta ---------------------------------------------------------------------

/** `number` is the step in the volunteer's journey; sections outside it (For coordinators) have a `heading` instead. */
export interface GuideSection { id: string; number?: number; heading?: string; title: string; caption?: string }
export interface DesignDecision { id: string; title: string; rule: string; refs: string[] }
export interface Limitation { id: string; title: string; detail: string; fact: string; next: string }

export interface Guide {
  summary: string;
  idea: { personal: string; caveat: string; principle: string; two_sides: string };
  sections: GuideSection[];
  understanding_limits: string;
  rephrasing: { title: string; caption: string; missed: string; misread: string };
  policy_tradeoff: string;
  design_decisions: DesignDecision[];
  limitations: Limitation[];
  /** The limitations in three themes, each with a one-line summary. `shows` names extra detail to fold in. */
  limit_themes: { title: string; summary: string; limits: string[]; shows?: "rephrasing" | "research_before_pilot" }[];
  research_before_pilot: string[];
}

export interface Meta {
  audiences: string[];
  policies: Record<string, { label: string; description: string }>;
  default_policy: string;
  concepts: Record<string, string>;
  vocabulary: {
    days: string[]; periods: string[]; credential_statuses: string[]; hedged_weight: number;
    /** What a volunteer may say about a credential. Only a coordinator can record it as verified. */
    self_reported_credential_statuses: string[];
    /** The longest statement the server accepts, after trimming. */
    max_statement_chars: number;
  };
  guide: Guide;
  facts: Record<string, string | number>;
  cases: Record<"A" | "B", { title: string; statement: string }>;
  /** Case A read in its own words and in other words, each compared with the case file. */
  rephrasing: Rephrasing;
  /** Words shown beside server data (check names, credential wording) and each badge label's tone. */
  labels: {
    checks: Record<CheckName, string>; credentials: Record<string, string>; tones: Record<string, string>;
    /** What each kind of concept is called (activity, format, audience). */
    concept_kinds: Record<ConceptKind, string>;
    /** What each field of a listing's record is called. */
    record_fields: Record<string, string>;
  };
}

export type Wording = "original" | "rephrased";
export type ReadingVerdict = "understood" | "missed" | "misread";
export interface Reading { text: string; quote: string; how: string; verdict: ReadingVerdict; verdict_label: string }
export interface RephrasingRow extends Record<Wording, Reading> { field: string; label: string; case_file: string }
export interface Rephrasing {
  case: string;
  rows: RephrasingRow[];
  wordings: Record<Wording, {
    statement: string;
    not_understood: string[];
    outcome: { recommended: { title: string; status: string }[]; excluded: string[] };
  }>;
  counts: Record<Wording, Record<ReadingVerdict, number>>;
  verdict_labels: Record<ReadingVerdict, string>;
}

// ---- journey actions (what the page sends) -------------------------------------------

export type Action =
  | { action: "describe"; statement: string }
  | { action: "correct"; field: string; value: string | number | boolean | null }
  | { action: "set_availability"; days: string[]; periods: string[] }
  | { action: "verify_credential"; credential: string; status: string }
  | { action: "set_policy"; policy: string };

// ---- /api/run: the panel audience ------------------------------------------------------

export interface HeardRow {
  label: string; value: string; kind: string; quote: string; note: string; source: string;
}
/** A hard requirement. `id` is stable ("availability", "mode", "distance", "eligibility", "avoid.<x>"). */
export interface HeardRequirement extends HeardRow { id: string }
export interface HeardPreference extends HeardRow { concept: string; weight: number }
export interface Heard {
  requirements: HeardRequirement[];
  preferences: HeardPreference[];
  not_understood: string[];
  /** A readable message when no rule recognised anything in the latest statement; otherwise empty. */
  nothing_heard: string;
  raw: {
    days: string[] | null; periods: string[] | null;
    online: boolean | null; in_person: boolean | null;
    max_distance_miles: number | null; safeguarding_clearance: string | null;
  };
}

export interface ShownCheck { status: string; shown: string; detail: string }
/** A concept's kind in data/concepts.json. */
export type ConceptKind = "activity" | "format" | "audience";

export type FeasibilityStatus = "confirmed" | "needs_checking" | "excluded";
export interface FeasibilityRow {
  title: string; checks: Partial<Record<CheckName, ShownCheck>>;
  /** The result as a code (to group and count by) and as a label (to show). */
  status: FeasibilityStatus; result: string; fit: string; considered: boolean;
  /** Only the checks that failed or are unknown, each with its reason. Empty when every check passed. */
  problems: { check: string; status: string; detail: string }[];
}
export interface Considered {
  title: string;
  because: { need: string; you_said: string; from_words: boolean; listing_says: string }[];
}
export interface Recommendation {
  rank: number; title: string; fit: string; status: string;
  evidence_phrases: string[];
  practical: { check: string; status: string; detail: string }[];
  reason: string[]; next_step: string; open: string[]; conflicts: string[];
  check_with_organisation: string[]; ask_the_volunteer: string[]; worth_confirming: string[];
  why_considered: string; rank_reason: string; eligibility: string; verdict: string;
}
export interface Reasoning {
  title: string; fit: string; supported: string[]; not_supported: string[]; conflicts: string[];
  evidence: string[]; unknowns: string[]; assumptions: string[]; outcome: string;
}
export interface Story {
  considered: Considered[];
  reasoning: Reasoning[];
  not_considered: { title: string; about: string[] }[];
  feasibility: FeasibilityRow[];
  /** How many roles are confirmed, need checking, or are ruled out, in that order. */
  checks_outcome: { status: FeasibilityStatus; count: number; label: string;
    roles: Pick<FeasibilityRow, "title" | "result" | "problems">[] }[];
  recommendations: Recommendation[];
  excluded: { title: string; fit: string; status: string; reason: string; would_match: string[] }[];
  feasible_not_recommended: { title: string; fit: string; status: string; why_not: string; open: string[] }[];
}

export interface Trace {
  input: string[];
  interpretation: {
    hard: { label: string; text: string; kind: string; quote: string }[];
    preferences: { label: string; weight: number; kind: string; quote: string }[];
  };
  retrieval: { title: string; candidate: boolean; reason: string; derived_concepts: Record<string, string[]> }[];
  feasibility: { title: string; status: string; checks: { status: string; check: string; detail: string }[] }[];
  fit: TraceFit[];
  uncertainty: { title: string; items: { kind: string; side: string; detail: string; blocks_referral: boolean }[] }[];
  ranking: TraceRanking;
  explanation: { title: string; headline: string }[];
  decision_support: { title: string; verdict: string }[];
}

export interface TraceFit {
  title: string; relevance: string; score: number; match_level: string;
  supported: string[]; unsupported: string[]; conflicts: string[];
}

export interface TraceRanking {
  policy_label: string; policy_description: string; tie_breaks: string[];
  order: { rank: number; title: string; score: number; reason: string }[];
}

export interface Layers {
  labels: { said: string; interpreted: string; record: string; derived: string };
  said: { statements: string[] };
  interpreted: {
    hard: { label: string; text: string; kind: string }[];
    preferences: { label: string; kind: string; concept_kind: ConceptKind }[];
  };
  record: { title: string; record: Record<string, string> }[];
  derived: {
    title: string;
    attributes: Record<string, { value: string; from: string }>;
    concepts: Record<string, string[]>;
    /** Each derived concept's kind, by label. */
    concept_kinds: Record<string, ConceptKind>;
  }[];
}

export interface Output {
  policy: string;
  heard: Heard;
  story: Story;
  interpretation: { unknown: { label: string; text: string }[] };
  no_result: { message: string; why: string[]; next_step: string } | null;
  trace: Trace;
  layers: Layers;
  design_examples: Record<string, string[]>;
}

export interface RankedRow { title: string; fit: string; status: string }
export interface Transition {
  headline: string;
  what_changed: string[];
  previous: RankedRow[];
  now: RankedRow[];
  why: string[];
}
export interface CheckFlip { check: string; before: string; after: string }
export interface Changes { roles: { title: string; checks_flipped: CheckFlip[]; caused_by: string[] }[] }

export interface PolicyAlternative {
  current: { policy: string; label: string; description: string; order: string[] };
  alternatives: Record<string, { label: string; description: string; order: string[]; same_as_current: boolean }>;
}

export interface Baseline {
  keyword_results: {
    id: string; title: string; hits: string[];
    brokerage: string; brokerage_label: string; brokerage_match_level: string;
  }[];
  brokerage_results: { id: string; title: string; rank: number; fit: string; status: string }[];
  lessons: { relevance_is_not_feasibility: string[]; keyword_is_not_brokerage: string[] };
}

export interface CaseCheck {
  case: string; title: string;
  differences: { field: string; interpreted: unknown; case_file: unknown }[];
}

export interface PanelStep {
  number: number;
  label: string;
  top: string[];
  action: Action["action"];
  detail: Record<string, unknown>;
  output: Output;
  transition: Transition | null;
  changes: Changes | null;
  policy_alternative: PolicyAlternative;
  baseline: Baseline;
  case_check: CaseCheck | null;
}

// ---- /api/run: the volunteer audience (plain language, with no ids, scores or field names) ----------

export interface VolunteerRec {
  rank: number; title: string; fit: string; status: string; match_level: string;
  /** Which of the brief's three kinds this is (strong fit, weaker but viable, unconfirmed), as a sentence. */
  kind: string;
  why: string[]; when_where: string; checks: { name: string; result: string; detail: string }[];
  /** Each link as a pair: their words (empty when no words were said) and the listing's, and what both mean. */
  links: { said: string; listing: string; meaning: string }[];
  /** What they asked for that this role doesn't offer. */
  missing: string[];
  /** Every check passed: nothing left for a coordinator to confirm. */
  confirmed: boolean; confirmation: string; heading: string; next_step: string;
}
export interface VolunteerStep {
  number: number; label: string; top: string[];
  output: {
    understood: string[]; unsure: string[]; recommendations: VolunteerRec[];
    message: string; no_result: Output["no_result"];
  };
}

// ---- /api/run: the coordinator audience (never the volunteer's own words) ------------------

export interface CoordinatorBrief {
  verdict: string; eligibility: string; why_considered: string; rank_reason: string;
  check_with_organisation: string[]; ask_the_volunteer: string[]; worth_confirming: string[]; conflicts: string[];
}
export interface CoordinatorRec {
  rank: number; title: string; fit: string; status: string; match_label: string; brief: CoordinatorBrief;
}
export interface NeedRow { field: string; label: string; text: string; kind: string; credential?: string }
/** What changed since the previous step, in one line for the coordinator. Every sentence is the engine's. */
export interface CoordinatorUpdate {
  headline: string;
  what_changed: string[];
  /** Where each moved role stood before, by title ("was #1", "was ruled out"). */
  was: Record<string, string>;
}

export interface CoordinatorStep {
  number: number; label: string; top: string[];
  policy_alternative: PolicyAlternative;
  /** Null on the first step: nothing to compare with. */
  update: CoordinatorUpdate | null;
  output: {
    policy: string;
    needs: { hard: NeedRow[]; preferences: { field: string; label: string }[] };
    recommendations: CoordinatorRec[];
    feasible_not_recommended: Story["feasible_not_recommended"];
    infeasible: Story["excluded"];
    no_result: Output["no_result"];
    /** Organisational details for coordinators only, by role title (venue, contact, internal notes). */
    restricted: Record<string, Record<string, string>>;
  };
}

export interface Views {
  volunteer: { steps: VolunteerStep[] };
  coordinator: { steps: CoordinatorStep[] };
  panel: { steps: PanelStep[] };
}

// ---- /api/evaluation ----------------------------------------------------------------

export interface Evaluation {
  disclaimer: string; passed: number; total: number; ok: boolean;
  tests: {
    number: number; title: string; input: { volunteer: string };
    expected: string; actual: string[]; result: string; reason: string;
    /** What the test checks, in one sentence. */
    checks: string;
    /** Each claim the test makes, in plain words, and whether it held. */
    checked: { text: string; ok: boolean }[];
    /** What the system did, as fields: the roles in focus, what was recommended, what changed. */
    output: TestOutput | null;
  }[];
}

export interface TestRole {
  title: string; proposed: boolean; why_not?: string;
  links?: { said: string; listing: string; meaning: string }[];
  fit?: string; status?: string; placed?: string;
  checks?: { name: string; status: string; detail: string }[];
  conflicts?: string[]; confirm?: string[];
}
export interface TestOutput {
  roles: TestRole[];
  recommended: string[];
  change: {
    fields: string[]; left: string[]; entered: string[];
    flips: ({ title: string } & CheckFlip)[];
  } | null;
  no_result: { message: string; reasons: string[] } | null;
}

// ---- /api/heldout: concept map versus a language model on held-out text (decision 01) ----------

export interface HeldoutProposal {
  title: string; relevant: boolean; similarity: number | null;
  outcome: "recommended" | "ranked_lower" | "failed_check" | "no_evidence";
  outcome_text: string; detail: string; evidence: string[];
  /** Set only for a wrong role that was still recommended: why the rules let it through. */
  why_wrong: string;
}
export interface HeldoutMethodRun { proposed: HeldoutProposal[]; recommended: string[]; missed: string[] }
export interface HeldoutSummary {
  label: string; description: string;
  recall: number | null; precision: number | null; recommendation_precision: number | null;
  relevant: number; proposed: number; proposed_relevant: number; recommended: number;
  failed_check: number; no_evidence: number; wrong_recommended: number;
  causes: Record<string, number>;
}
export interface HeldoutComparison {
  model: string; top_k: number; volunteers: number; listings: number; about: string; finding: string;
  /** Who wrote the test data and who drafted and reviewed the answer key. */
  provenance: { statements: string; answer_key: string; reviewed: boolean; limitation: string; short: string };
  summary: Record<"concept" | "embedding", HeldoutSummary>;
  rows: { id: string; text: string; relevant: string[]; model_only: string[];
          methods: Record<"concept" | "embedding", HeldoutMethodRun> }[];
}
