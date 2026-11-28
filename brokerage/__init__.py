"""Intelligent volunteer-opportunity brokerage (simulation build).

The pipeline (see pipeline.py), one module per stage:
    input -> interpret -> VolunteerNeeds -> retrieval -> feasibility -> relevance (fit)
          -> uncertainty -> ranking -> explanation -> decision_support
Around it:
    domain          the domain model (no logic beyond match_level_of)
    knowledge       concept map and catalogue sources, loaded from data/
    simulation      a replayable journey; diffs between steps
    views           per-audience payloads (volunteer / coordinator / panel) and the trace
    baseline        naive keyword search, for comparison
    evaluation      scenario expectations (data/scenarios.json)
    service         the only entry point the presentation layer (app.py, web/) uses

See ARCHITECTURE.md and docs/DECISIONS.md.
"""
from .views import present
from .interpret import apply_correction, interpret
from .knowledge import ConceptMap, JsonCatalogue, load_catalogue
from .pipeline import broker, evaluate
from .domain import Retrieval, VolunteerNeeds
from .retrieval import ConceptRetriever
from .service import BrokerageService
from .simulation import Session, compare, run_scenario

__all__ = ["interpret", "apply_correction", "broker", "evaluate", "present", "VolunteerNeeds", "load_catalogue",
           "Session", "compare", "run_scenario", "BrokerageService", "ConceptMap",
           "JsonCatalogue", "ConceptRetriever", "Retrieval"]
