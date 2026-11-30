"""Corrections: one field of the needs edited in the controls, by the panel or a coordinator.

Kept apart from interpret.py: interpretation reads the volunteer's words; a correction is
nobody's words. Every corrected value carries a SCENARIO_CONTROL origin and no quote, and
anything outside the field's vocabulary raises ValueError rather than being dropped (decision 11).
"""
from __future__ import annotations

import copy
import math
from typing import Optional, Tuple

from .concepts import DEFAULT_MAP, ConceptMap, label
from .domain import Evidence, Preference, Requirement, VolunteerNeeds
from .vocabulary import (AVOID_PREFIX, CORRECTED, CREDENTIAL_PREFIX, CREDENTIAL_STATUSES, CRED_VERIFIED, PERIODS,
                         PREFERENCE_PREFIX, SCENARIO_CONTROL, VERIFIED, WEEK, in_order)


EDITED = "Set in the scenario controls, not said by the volunteer."


def _in_universe(field_name: str, value, universe: Tuple[str, ...]) -> Tuple[str, ...]:
    """Days or periods, in canonical order. An unknown name is an error, never dropped."""
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        raise ValueError(f"{field_name} must be a list, for example {list(universe[:2])}")
    unknown = [v for v in value if v not in universe]
    if unknown:
        raise ValueError(f"Unknown {field_name} {unknown}; choose from {list(universe)}")
    return in_order(value, universe)


def _miles(value) -> float:
    miles = float(value)
    if not math.isfinite(miles) or miles < 0:
        raise ValueError(f"max_distance_miles must be zero or more, not {value!r}")
    return miles


def _weight(concept: str, value) -> float:
    weight = float(value)
    if not math.isfinite(weight) or weight <= 0:
        raise ValueError(f"The weight for {concept!r} must be above zero (or null to remove it)")
    return weight


def _known_concept(concept: str, cmap: ConceptMap, activities_only: bool = False) -> str:
    known = cmap.concepts if activities_only else {**cmap.concepts, **cmap.mode_preferences}
    if concept not in known:
        raise ValueError(f"Unknown concept {concept!r}; choose from {sorted(known)}")
    return concept


def apply_correction(profile: VolunteerNeeds, field_name: str, value,
                     cmap: Optional[ConceptMap] = None) -> VolunteerNeeds:
    """Copy the needs and apply one validated correction. Invalid fields or values raise ValueError."""
    cmap = cmap or DEFAULT_MAP
    p = copy.deepcopy(profile)
    # No quote: nobody said this. Keeps "what the volunteer said" clean (four-layer rule).
    ev = [Evidence("", "scenario control", origin=SCENARIO_CONTROL)]
    if field_name.startswith(CREDENTIAL_PREFIX):
        name = field_name[len(CREDENTIAL_PREFIX):]
        if value is not None and value not in CREDENTIAL_STATUSES:
            raise ValueError(f"Unknown credential status {value!r}; choose from "
                             f"{list(CREDENTIAL_STATUSES)} or null")
        source = VERIFIED if value == CRED_VERIFIED else CORRECTED
        note = "Confirmed by a coordinator." if value == CRED_VERIFIED else EDITED
        p.credentials[name] = Requirement(value, source, ev, note)
    elif field_name.startswith(PREFERENCE_PREFIX):
        concept = _known_concept(field_name[len(PREFERENCE_PREFIX):], cmap)
        if value is None:
            p.preferences.pop(concept, None)
        else:
            p.preferences[concept] = Preference(concept, _weight(concept, value), CORRECTED, ev)
            p.avoid.pop(concept, None)
    elif field_name.startswith(AVOID_PREFIX):
        concept = _known_concept(field_name[len(AVOID_PREFIX):], cmap, activities_only=True)
        if value is None:
            p.avoid.pop(concept, None)
        else:
            p.avoid[concept] = Preference(concept, 1.0, CORRECTED, ev,
                                          note=f"Ruled out {label(concept)} (edited).")
            p.preferences.pop(concept, None)
    elif field_name in ("days", "periods"):
        universe = WEEK if field_name == "days" else PERIODS
        days_or_periods = None if value is None else _in_universe(field_name, value, universe)
        p.requirements[field_name] = Requirement(days_or_periods, CORRECTED, ev, EDITED)
    elif field_name in ("online", "in_person"):
        if value is not None and not isinstance(value, bool):
            raise ValueError(f"{field_name} must be true, false or null, not {value!r}")
        p.requirements[field_name] = Requirement(value, CORRECTED, ev, EDITED)
    elif field_name == "max_distance_miles":
        miles = None if value is None else _miles(value)
        p.requirements[field_name] = Requirement(miles, CORRECTED, ev, EDITED)
    else:
        raise ValueError(f"Unknown profile field: {field_name}")
    return p
