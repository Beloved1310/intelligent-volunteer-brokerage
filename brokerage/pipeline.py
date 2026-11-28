"""The brokerage pipeline. Each stage is one module with one job.

    VOLUNTEER INPUT            Session.describe(statement)              simulation.py
      ↓
    NEED INTERPRETATION        interpret(statement, prior)              interpret.py
      ↓
    VOLUNTEER REPRESENTATION   VolunteerNeeds                           domain.py
      ↓
    OPPORTUNITY RETRIEVAL      Retriever.retrieve -> Retrieval          retrieval.py
      ↓
    FEASIBILITY CHECK          check_feasibility -> Feasibility         feasibility.py
      ↓
    PREFERENCE FIT             assess_relevance -> Relevance            relevance.py
      ↓
    UNCERTAINTY ASSESSMENT     assess_uncertainty -> [Uncertainty]      uncertainty.py
      ↓                        match_level_of(relevance, feasibility)   domain.py
    RANKING                    rank -> RankingDecision                  ranking.py
      ↓
    EXPLANATION                explain -> Explanation                   explanation.py
      ↓
    COORDINATOR DECISION       brief -> CoordinatorBrief                decision_support.py
    SUPPORT

broker() runs the stages from retrieval onwards for one VolunteerNeeds. Every
component can be swapped: the catalogue, the retriever and the concept map.
"""
from __future__ import annotations

from typing import List, Optional

from .decision_support import brief
from .domain import (NOT_RELEVANT, RELEVANT_INFEASIBLE, BrokerageResult, Feasibility,
                     MatchEvaluation, Opportunity, Recommendation, Retrieval, VolunteerNeeds,
                     match_level_of)
from .explanation import explain
from .feasibility import check_feasibility
from .knowledge import ConceptMap, load_catalogue
from .ranking import DEFAULT_POLICY, MAX_RECOMMENDATIONS, rank
from .relevance import assess_relevance
from .retrieval import ConceptRetriever, Retriever
from .uncertainty import assess_uncertainty

STAGES = ("input", "interpretation", "representation", "retrieval", "feasibility", "fit",
          "uncertainty", "ranking", "explanation", "decision_support")


def evaluate(r: Retrieval, needs: VolunteerNeeds,
             cmap: Optional[ConceptMap] = None) -> MatchEvaluation:
    """Feasibility, fit and uncertainty for one retrieved opportunity, kept separate."""
    opp = r.opportunity
    feas = check_feasibility(opp, needs, r.concepts) if r.candidate else Feasibility(None)
    rel = assess_relevance(opp, r.concepts, needs, cmap)
    unc = assess_uncertainty(opp, feas, needs) if r.candidate else []
    return MatchEvaluation(opp, r, rel, feas, unc, match_level_of(r.candidate, rel.level,
                                                                   feas.status))


def broker(needs: VolunteerNeeds, catalogue: Optional[List[Opportunity]] = None,
           policy: str = DEFAULT_POLICY, limit: int = MAX_RECOMMENDATIONS,
           retriever: Optional[Retriever] = None,
           cmap: Optional[ConceptMap] = None) -> BrokerageResult:
    catalogue = catalogue if catalogue is not None else load_catalogue()
    retrievals = (retriever or ConceptRetriever(cmap)).retrieve(catalogue, needs)
    evaluations = [evaluate(r, needs, cmap) for r in retrievals]
    ranked = rank(evaluations, policy)
    recs = [Recommendation(e.rank, e, explain(e), brief(e, needs)) for e in ranked]
    return BrokerageResult(
        needs=needs, policy=policy, evaluations=evaluations,
        recommendations=recs[:limit], also_viable=recs[limit:],
        excluded=[e for e in evaluations if e.match_level == RELEVANT_INFEASIBLE],
        not_relevant=[e for e in evaluations if e.match_level == NOT_RELEVANT],
    )
