"""The brokerage pipeline: one profile + the catalogue -> a fully traced result.

    profile ─► retrieve     (retrieval)    candidates that share a concept, in any wording
            ─► for each candidate:
                 checks     (feasibility)  can the volunteer actually do it?  PASS/FAIL/UNKNOWN
                 fit        (relevance)    which preferences are supported, which are not, conflicts
                 category   (ranking)      feasibility first, then fit
            ─► rank         (ranking)      explicit policy bands, then tie-breaks
            ─► at most three recommendations; everything else listed with its reason

Interpretation (statement -> profile) happens before this, in interpret.py, so
the panel can inspect and correct the profile before it is used.
"""
from __future__ import annotations

from typing import List, Optional

from .feasibility import feasibility, run_checks
from .knowledge import ConceptMap, load_catalogue
from .model import (CORRECTED, DERIVED, EXCLUDED, INFERRED, NOT_CANDIDATE, PASS, UNSUPPORTED,
                    Assessment, BrokerageResult, Check, Opportunity, VolunteerProfile)
from .ranking import DEFAULT_POLICY, MAX_RECOMMENDATIONS, band, categorise, rank
from .relevance import assess_relevance
from .retrieval import ConceptRetriever, Retrieval, Retriever


def assumptions(checks: List[Check], opp: Opportunity, vol: VolunteerProfile) -> List[str]:
    """Passed checks that rest on something other than an explicit statement or record."""
    out = []
    for c in checks:
        if c.status != PASS:
            continue
        for field in c.uses:
            f = vol.fact(field) if "." not in field else None
            if f and f.source in (INFERRED, CORRECTED):
                how = (f"inferred from \"{f.evidence[0].quote}\"" if f.source == INFERRED
                       else "edited by the panel")
                out.append(f"Volunteer side: '{field}' = {f.value} was {how}, not stated.")
        for name in c.opp_uses:
            a = opp.attr(name)
            if a.provenance == DERIVED:
                out.append(f"Listing side: '{name}' = {a.value} is derived, not stated "
                           f"in the record. {a.note}")
    return sorted(set(out))


def assess(r: Retrieval, vol: VolunteerProfile, policy: str = DEFAULT_POLICY,
           cmap: Optional[ConceptMap] = None) -> Assessment:
    """Hard checks first, then fit, then category. Retrieval only decides what is checked."""
    opp, concepts = r.opportunity, r.concepts
    candidate = r.candidate
    checks = run_checks(opp, vol, concepts) if candidate else []
    feas = feasibility(checks) if candidate else None
    bridges, missed, conflicts, score, fit = assess_relevance(opp, concepts, vol, cmap)
    category = categorise(candidate, fit, feas)
    b = None if category in (EXCLUDED, NOT_CANDIDATE, UNSUPPORTED) else band(fit, feas, policy)
    return Assessment(opp, concepts, candidate, checks, feas, bridges, missed, conflicts, score,
                      fit, category, assumptions(checks, opp, vol), b)


def broker(vol: VolunteerProfile, catalogue: Optional[List[Opportunity]] = None,
           policy: str = DEFAULT_POLICY, limit: int = MAX_RECOMMENDATIONS,
           retriever: Optional[Retriever] = None,
           cmap: Optional[ConceptMap] = None) -> BrokerageResult:
    """Run the pipeline. Every component can be swapped: catalogue, retriever, concept map."""
    catalogue = catalogue if catalogue is not None else load_catalogue()
    retriever = retriever or ConceptRetriever(cmap)
    assessments = [assess(r, vol, policy, cmap) for r in retriever.retrieve(catalogue, vol)]
    ranked = rank(assessments)
    return BrokerageResult(
        profile=vol, policy=policy, assessments=assessments,
        recommended=ranked[:limit], also_viable=ranked[limit:],
        excluded=[a for a in assessments if a.category == EXCLUDED],
        not_candidates=[a for a in assessments if a.category in (NOT_CANDIDATE, UNSUPPORTED)],
    )
