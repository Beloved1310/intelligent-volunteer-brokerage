"""Application service: the only entry point the presentation layer uses (NFR5).

The interface calls these functions and renders their JSON. It never imports
the interpretation, retrieval, feasibility, ranking or explanation modules
directly, so no matching logic can leak into it.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from .evaluation import evaluate_all, load_evaluation_tests, load_scenarios, run_tests
from .views import AUDIENCES, AVAILABILITY_PRESETS, DISTANCE_PRESETS, opportunity_view
from .knowledge import DEFAULT_MAP, CatalogueSource, JsonCatalogue, parse_opportunity
from .domain import PERIODS, WEEK
from .cases import check_against_case, load_case
from .knowledge import DATA
from .ranking import DEFAULT_POLICY, POLICIES, TIE_BREAK_ORDER
from .simulation import run_scenario


class BrokerageService:
    def __init__(self, source: Optional[CatalogueSource] = None):
        self._source = source or JsonCatalogue()
        self.catalogue = self._source.load()

    def meta(self) -> Dict[str, Any]:
        """Everything the interface needs to draw its controls; nothing it needs to compute."""
        return {
            "audiences": list(AUDIENCES),
            "scenarios": [{"id": s["id"], "title": s["title"],
                           "demonstrates": s.get("demonstrates", ""),
                           "steps": [{k: v for k, v in st.items() if k != "expect"}
                                     for st in s["steps"]]} for s in load_scenarios()],
            "policies": {k: {"label": v["label"], "description": v["description"]}
                         for k, v in POLICIES.items()},
            "default_policy": DEFAULT_POLICY,
            "catalogue": [opportunity_view(o) for o in self.catalogue],
            "concepts": DEFAULT_MAP.labels(),
            # Vocabulary for the interpretation editors, so the page holds no domain lists.
            "vocabulary": {"days": list(WEEK), "periods": list(PERIODS),
                           "credential_statuses": ["verified", "claimed", "not_held", "unknown"]},
            "controls": {"availability": AVAILABILITY_PRESETS, "distance": DISTANCE_PRESETS},
            "guide": self.guide(),
            "facts": self.catalogue_facts(),
            "cases": {k: {"title": load_case(k).get("case", f"Case {k}"),
                          "statement": load_case(k).get("statement", "")} for k in ("A", "B")},
        }

    @staticmethod
    def guide() -> Dict[str, Any]:
        """The demonstration script: beats, the points they make, and the explanatory sections."""
        with open(DATA / "demo_guide.json", encoding="utf-8") as f:
            guide = json.load(f)
        for beat in guide.get("beats", []):   # the change is the supplied Case B, word for word
            if beat.get("action", {}).get("case") == "B":
                beat["action"] = {"action": "describe", "statement": load_case("B")["statement"]}
        return guide

    def catalogue_facts(self) -> Dict[str, Any]:
        """Figures that make the known limitations concrete, computed from the data in use."""
        attrs = [a for o in self.catalogue for a in o.attributes.values()]
        return {
            "opportunities": len(self.catalogue),
            "concepts": len(DEFAULT_MAP.concepts),
            "phrases": sum(len(c["phrases"]) for c in DEFAULT_MAP.concepts.values()),
            "conflict_rules": len(DEFAULT_MAP.conflicts),
            "policies": len(POLICIES),
            "tie_breaks": len(TIE_BREAK_ORDER),
            "attributes_not_recorded": sum(a.provenance == "not_recorded" for a in attrs),
            "attributes_derived": sum(a.provenance == "derived" for a in attrs),
            "attributes_total": len(attrs),
            "catalogue_source": type(self._source).__name__,
            "evaluation_tests": len(load_evaluation_tests()["tests"]),
        }

    def run(self, steps: List[Dict[str, Any]], audience: str = "panel",
            policy: str = DEFAULT_POLICY) -> Dict[str, Any]:
        """Replay a journey and return it for one audience."""
        return run_scenario({"steps": steps, "policy": policy}, self.catalogue).to_dict(audience)

    def run_views(self, steps: List[Dict[str, Any]], audiences=AUDIENCES,
                  policy: str = DEFAULT_POLICY,
                  extra_opportunities: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Replay once; return each audience's payload, each shaped on its own (NFR12).

        extra_opportunities lets an evaluation test add a record for that run only; the
        shared catalogue is never changed."""
        catalogue = self.catalogue + [parse_opportunity(d) for d in (extra_opportunities or [])]
        session = run_scenario({"steps": steps, "policy": policy}, catalogue)
        for a in audiences:
            if a not in AUDIENCES:
                raise ValueError(f"Unknown audience {a!r}")
        out = {a: session.to_dict(a) for a in audiences}
        if "panel" in out:   # interpreted needs vs the supplied case file, where one applies
            for d, st in zip(out["panel"]["steps"], session.steps):
                d["case_check"] = check_against_case(st.result.needs)
        return out

    def evaluate(self) -> Dict[str, Any]:
        return evaluate_all(catalogue=self.catalogue)

    def evaluation_panel(self) -> Dict[str, Any]:
        """The eight designed-behaviour tests: input, expected, actual, pass/fail, reason."""
        return run_tests(catalogue=self.catalogue)
