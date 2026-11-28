"""Intelligent volunteer-opportunity brokerage (simulation build).

Layers (NFR5); each module depends only on the layers listed before it:
    model, knowledge              domain types; concept map and catalogue (from data/)
    interpret                     interpretation: natural language -> structured needs
    retrieval                     retrieval: propose plausible candidates (swappable)
    feasibility                   feasibility: deterministic PASS / FAIL / UNKNOWN checks
    relevance, ranking            ranking: preference fit, explicit policy (from data/)
    explain                       explanation: evidence-based reasons, per audience
    pipeline, simulation          orchestration: one run; a replayable journey
    baseline, evaluation          evaluation: naive comparison; scenario expectations
    service                       the only entry point the presentation layer uses
Presentation lives outside the package: app.py and web/.

See ARCHITECTURE.md and docs/DECISIONS.md.
"""
from .explain import present
from .interpret import apply_correction, interpret
from .knowledge import ConceptMap, JsonCatalogue, load_catalogue
from .pipeline import assess, broker
from .retrieval import ConceptRetriever, Retrieval
from .service import BrokerageService
from .simulation import Session, compare, run_scenario

__all__ = ["interpret", "apply_correction", "broker", "assess", "present", "load_catalogue",
           "Session", "compare", "run_scenario", "BrokerageService", "ConceptMap",
           "JsonCatalogue", "ConceptRetriever", "Retrieval"]
