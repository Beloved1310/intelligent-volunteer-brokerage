"""Validate interface requests and return results for each audience."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

from .cases import check_against_case, load_case
from .domain import CRED_VERIFIED, CREDENTIAL_STATUSES, HEDGED_WEIGHT, PERIODS, WEEK
from .claims import evaluate_all, load_scenarios
from .heldout import compare as compare_retrievers
from .evaluation import load_evaluation_tests, run_tests
from .catalogue import CatalogueSource, JsonCatalogue, parse_opportunity
from .concepts import DEFAULT_MAP
from .paths import DATA
from .ranking import DEFAULT_POLICY, POLICIES, TIE_BREAK_ORDER, check_policy
from .simulation import check_audience, run_scenario
from .views import AUDIENCES, AVAILABILITY_PRESETS, DISTANCE_PRESETS, opportunity_view, rephrasing_view

SUPPLIED_CASES = ("A", "B")

# The shape of the payloads the interface reads. Bump it, and API_VERSION in
# frontend/src/lib/api.ts, whenever a field the page relies on is added, renamed or removed.
# The page compares the two on load, so a server still running older code says so plainly
# instead of crashing on a missing field. tests/test_api_docs.py keeps the two numbers equal.
API_VERSION = 4


class BrokerageService:
    def __init__(self, source: Optional[CatalogueSource] = None):
        self._source = source or JsonCatalogue()
        self.catalogue = self._source.load()

    # ---- what the interface needs to draw itself ---------------------------------

    def meta(self) -> Dict[str, Any]:
        """Everything the interface needs to draw its controls; nothing it needs to compute."""
        return {
            "api_version": API_VERSION,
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
            # Supply editor options from the domain model.
            "vocabulary": {"days": list(WEEK), "periods": list(PERIODS),
                           "credential_statuses": list(CREDENTIAL_STATUSES),
                           "hedged_weight": HEDGED_WEIGHT,
                           # A volunteer may say they hold a credential; only a coordinator verifies it.
                           "self_reported_credential_statuses": [
                               c for c in CREDENTIAL_STATUSES if c != CRED_VERIFIED]},
            "controls": {"availability": AVAILABILITY_PRESETS, "distance": DISTANCE_PRESETS},
            "guide": self.guide(),
            "facts": self.catalogue_facts(),
            "cases": {k: _case_summary(k) for k in SUPPLIED_CASES},
            "rephrasing": self.rephrasing(),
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

    def rephrasing(self, key: str = "A") -> Dict[str, Any]:
        """The case read twice, in its own words and in other words, each compared with the case
        file: how far the rules reach and where they stop (decision 01). Computed, never written."""
        case = load_case(key)
        wordings = {}
        for name, statement in (("original", case["statement"]), ("rephrased", case["rephrased"])):
            result = run_scenario({"steps": [{"action": "describe", "statement": statement}]},
                                  self.catalogue).steps[-1].result
            wordings[name] = {"statement": statement, "result": result,
                              "check": check_against_case(result.needs, key)}
        return rephrasing_view(case.get("case", f"Case {key}"), wordings)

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

    # ---- replaying a journey -----------------------------------------------------

    def run(self, steps: List[Dict[str, Any]], audience: str = "panel",
            policy: str = DEFAULT_POLICY) -> Dict[str, Any]:
        """Replay a journey and return it for one audience."""
        check_audience(audience)
        return run_scenario({"steps": steps, "policy": policy}, self.catalogue).to_dict(audience)

    def run_views(self, steps: List[Dict[str, Any]], audiences: Sequence[str] = AUDIENCES,
                  policy: str = DEFAULT_POLICY,
                  extra_opportunities: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Replay once and return a payload for each audience."""
        for a in audiences:   # validate before doing any work
            check_audience(a)
        catalogue = self.catalogue + [parse_opportunity(d) for d in (extra_opportunities or [])]
        session = run_scenario({"steps": steps, "policy": policy}, catalogue)
        out = {a: session.to_dict(a) for a in audiences}
        if "panel" in out:   # interpreted needs vs the supplied case file, where one applies
            for d, st in zip(out["panel"]["steps"], session.steps):
                d["case_check"] = check_against_case(st.result.needs)
        return out

    def handle_run(self, body: Any) -> Dict[str, Any]:
        """Validate request fields and replay the journey. Invalid input raises ValueError."""
        if not isinstance(body, dict):
            raise ValueError("The request body must be a JSON object")
        steps = body.get("steps", [])
        if not isinstance(steps, list):
            raise ValueError("'steps' must be a list of actions")
        policy = check_policy(body.get("policy") or DEFAULT_POLICY)
        if "audiences" in body:   # one replay, each audience's payload shaped separately
            audiences = body["audiences"]
            if not isinstance(audiences, list) or not audiences:
                raise ValueError(f"'audiences' must be a non-empty list from {list(AUDIENCES)}")
            extra = body.get("extra_opportunities")
            if extra is None:
                extra = []
            if not isinstance(extra, list):
                raise ValueError("'extra_opportunities' must be a list of records")
            return self.run_views(steps, tuple(audiences), policy, extra)
        return self.run(steps, body.get("audience", "panel"), policy)

    # ---- the held-out comparison: models suggest, rules decide (decision 01) -------------------

    @staticmethod
    def heldout_comparison() -> Dict[str, Any]:
        """Concept map versus a language model on held-out text, with what the rules did with
        each proposal. Uses vectors computed offline; no model runs here."""
        return compare_retrievers()

    # ---- evaluation ----------------------------------------------------------------

    def evaluate(self) -> Dict[str, Any]:
        return evaluate_all(catalogue=self.catalogue)

    def evaluation_panel(self) -> Dict[str, Any]:
        """The eight designed-behaviour tests: input, expected, actual, pass/fail, reason."""
        return run_tests(catalogue=self.catalogue)


def _case_summary(key: str) -> Dict[str, str]:
    case = load_case(key)
    return {"title": case.get("case", f"Case {key}"), "statement": case.get("statement", "")}
