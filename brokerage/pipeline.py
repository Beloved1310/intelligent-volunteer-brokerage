"""The brokerage pipeline: one profile + the catalogue -> a fully traced result.

    profile ─► for each opportunity:
                 concepts      (knowledge)    what is the role about?
                 checks        (feasibility)  can the volunteer actually do it?  PASS/FAIL/UNKNOWN
                 relevance     (relevance)    which preferences does it meet, in whose words?
                 category      (ranking)      relevance x feasibility
             ─► rank          (ranking)      order within the policy's bands
             ─► top three + everything else, each with its reason

Interpretation (statement -> profile) happens before this, in interpret.py,
so a panel member can inspect and correct the profile before it is used.
"""
from __future__ import annotations

from typing import List, Optional

from .feasibility import feasibility, run_checks
from .knowledge import load_catalogue, opportunity_concepts
from .model import EXCLUDED, NOT_RELEVANT, Assessment, BrokerageResult, Opportunity, VolunteerProfile
from .ranking import DEFAULT_POLICY, MAX_RECOMMENDATIONS, band, categorise, rank
from .relevance import assess_relevance


def assess(opp: Opportunity, vol: VolunteerProfile, policy: str = DEFAULT_POLICY) -> Assessment:
    concepts = opportunity_concepts(opp)
    checks = run_checks(opp, vol, concepts)
    feas = feasibility(checks)
    bridges, missed, conflicts, score, fit = assess_relevance(concepts, vol)
    category = categorise(fit, feas)
    b = None if category in (EXCLUDED, NOT_RELEVANT) else band(fit, feas, policy)
    return Assessment(opp, concepts, checks, feas, bridges, missed, conflicts, score, fit,
                      category, b)


def broker(vol: VolunteerProfile, catalogue: Optional[List[Opportunity]] = None,
           policy: str = DEFAULT_POLICY, limit: int = MAX_RECOMMENDATIONS) -> BrokerageResult:
    catalogue = catalogue if catalogue is not None else load_catalogue()
    assessments = [assess(o, vol, policy) for o in catalogue]
    ranked = rank(assessments)
    return BrokerageResult(
        profile=vol, policy=policy, assessments=assessments,
        recommended=ranked[:limit], also_viable=ranked[limit:],
        not_relevant=[a for a in assessments if a.category == NOT_RELEVANT],
        excluded=[a for a in assessments if a.category == EXCLUDED],
    )
