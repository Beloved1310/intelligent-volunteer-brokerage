"""The supplied volunteer cases (data/case_a.json, data/case_b.json).

Each case file holds a statement and a structured version of the same needs. Two
honest ways to use them, both through the same engine:

  needs_from_case(case)       builds VolunteerNeeds from the structured fields. Every
                              value is marked as coming from the case file, not from
                              the volunteer's words. The CLI uses this.
  check_against_case(needs)   compares what the interpreter read from the statement with
                              what the case file states, field by field, so any
                              difference (for example how "ideally" is weighted) is shown
                              rather than hidden. The interface uses this.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from .domain import (CASE_FILE, PERIODS, REQUIREMENT_FIELDS, WEEK, Evidence, Preference,
                     Requirement, VolunteerNeeds)
from .knowledge import DATA

CASE_FILES = {"A": DATA / "case_a.json", "B": DATA / "case_b.json"}


def load_case(key_or_path) -> Dict[str, Any]:
    path = CASE_FILES.get(key_or_path, key_or_path)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _clean(d: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in d.items() if not k.startswith("_")}


def structured_values(case: Dict[str, Any]) -> Dict[str, Any]:
    """The case file's hard requirements, preferences and credentials, in engine fields."""
    req = _clean(case.get("requirements", {}))
    modes = req.get("modes")
    return {
        "days": tuple(d for d in WEEK if d in req["days"]) if "days" in req else None,
        "periods": tuple(p for p in PERIODS if p in req["periods"]) if "periods" in req else None,
        "online": ("online" in modes) if modes is not None else None,
        "in_person": ("in_person" in modes) if modes is not None else None,
        "max_distance_miles": (float(req["max_distance_miles"])
                               if req.get("max_distance_miles") is not None else None),
        "preferences": {k: float(v) for k, v in _clean(case.get("preferences", {})).items()
                        if float(v) > 0},
        "credentials": _clean(case.get("credentials", {})),
    }


def needs_from_case(case: Dict[str, Any]) -> VolunteerNeeds:
    """VolunteerNeeds taken from the case file's structured fields, labelled as such."""
    v = structured_values(case)
    ev = [Evidence("", "supplied case file", origin=CASE_FILE)]
    needs = VolunteerNeeds(statements=[case.get("statement", "")])
    for k in REQUIREMENT_FIELDS:
        if v[k] is not None:
            needs.requirements[k] = Requirement(v[k], CASE_FILE, list(ev),
                                                "From the supplied case file.")
    for k, w in v["preferences"].items():
        needs.preferences[k] = Preference(k, w, CASE_FILE, list(ev), "From the supplied case file.")
    for k, status in v["credentials"].items():
        needs.credentials[k] = Requirement(status, CASE_FILE, list(ev),
                                           "From the supplied case file.")
    return needs


def matching_case(needs: VolunteerNeeds) -> Optional[str]:
    """Which supplied case the journey's latest statement is, if any."""
    for statement in reversed(needs.statements):
        for key in ("B", "A"):
            if statement.strip() == load_case(key).get("statement", "").strip():
                return key
    return None


def check_against_case(needs: VolunteerNeeds, key: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Compare the interpreted needs with the supplied case file, field by field."""
    key = key or matching_case(needs)
    if key is None:
        return None
    case = load_case(key)
    v = structured_values(case)
    rows: List[Dict[str, Any]] = []
    for k in REQUIREMENT_FIELDS:
        got = needs.requirement(k)
        rows.append({"field": k, "interpreted": got.value, "how": got.source,
                     "case_file": v[k], "agrees": got.value == v[k]})
    for k in sorted(set(v["preferences"]) | set(needs.preferences)):
        got = needs.preferences.get(k)
        rows.append({"field": f"preference.{k}", "interpreted": got.weight if got else None,
                     "how": got.source if got else "not_stated",
                     "case_file": v["preferences"].get(k), "agrees":
                     (got.weight if got else None) == v["preferences"].get(k)})
    for k in sorted(set(v["credentials"]) | set(needs.credentials)):
        got = needs.credential(k)
        rows.append({"field": f"credential.{k}", "interpreted": got.value, "how": got.source,
                     "case_file": v["credentials"].get(k),
                     "agrees": got.value == v["credentials"].get(k)})
    return {"case": key, "title": case.get("case", f"Case {key}"), "rows": rows,
            "differences": [r for r in rows if not r["agrees"]]}
