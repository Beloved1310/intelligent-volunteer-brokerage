"""Intelligent volunteer-opportunity brokerage (simulation build).

Public entry points:
    interpret(statement, prior=None) -> VolunteerProfile
    broker(profile, catalogue=None, policy="confirmed_first") -> BrokerageResult
    present(result) -> dict   (inspectable, JSON-ready output)
    Session                   (the simulated volunteer journey)

See ARCHITECTURE.md for how the stages fit together.
"""
from .explain import present
from .interpret import apply_correction, interpret
from .knowledge import load_catalogue
from .pipeline import assess, broker
from .simulation import Session, compare, run_scenario

__all__ = ["interpret", "apply_correction", "broker", "assess", "present", "load_catalogue",
           "Session", "compare", "run_scenario"]
