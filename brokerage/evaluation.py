"""Evaluation layer: replay scenarios and check their stated expectations (NFR14).

A scenario step may carry an 'expect' block (see data/scenarios.json). Each key
is one observable claim about the brokerage output:

  top                         id ranked first (null = no recommendation)
  includes                    ids that must be among the recommendations
  category                    {id: category}
  check                       {id: {check name: pass/fail/unknown}}
  entered / left              ids that must enter / leave the top three at this step
  caused_by                   {id: [changed fields that must be named as the cause]}
  no_online_recommended       no online role may be recommended
  keyword_misses              ids the naive keyword search must miss
  keyword_returns_unsuitable  ids keyword search returns that brokerage excludes or rejects

The same file drives the tests, `python evaluate.py` and the interface's demo
checklist, so the demonstration cannot drift from what is verified.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from .knowledge import DATA
from .model import EXCLUDED, NOT_CANDIDATE, UNSUPPORTED
from .simulation import Session, Step, run_scenario

DEFAULT_SCENARIOS = DATA / "scenarios.json"


def load_scenarios(path=DEFAULT_SCENARIOS) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["scenarios"]


def _claim(desc: str, ok: bool, actual: Any) -> Dict[str, Any]:
    return {"claim": desc, "ok": bool(ok), "actual": actual}


def check_step(step: Step, expect: Dict[str, Any]) -> List[Dict[str, Any]]:
    r = step.result
    recs = [a.opportunity.id for a in r.recommended]
    out = []
    if "top" in expect:
        top = recs[0] if recs else None
        out.append(_claim(f"ranked first: {expect['top']}", top == expect["top"], top))
    for i in expect.get("includes", []):
        out.append(_claim(f"recommended: {i}", i in recs, recs))
    for i, cat in expect.get("category", {}).items():
        out.append(_claim(f"{i} is {cat}", r.by_id(i).category == cat, r.by_id(i).category))
    for i, checks in expect.get("check", {}).items():
        got = {c.name: c.status for c in r.by_id(i).checks}
        for name, status in checks.items():
            out.append(_claim(f"{i}: {name} check is {status}", got.get(name) == status,
                              got.get(name)))
    ch = step.changes or {"recommendations": {"entered": [], "left": []}, "roles": []}
    for key in ("entered", "left"):
        for i in expect.get(key, []):
            out.append(_claim(f"{i} {key} the top three", i in ch["recommendations"][key],
                              ch["recommendations"][key]))
    for i, causes in expect.get("caused_by", {}).items():
        role = next((x for x in ch["roles"] if x["id"] == i), None)
        got = role["caused_by"] if role else []
        out.append(_claim(f"{i} moved because of {', '.join(causes)}",
                          all(c in got for c in causes), got))
    if expect.get("no_online_recommended"):
        online = [a.opportunity.id for a in r.recommended if a.opportunity.mode == "online"]
        out.append(_claim("no online role recommended", not online, online))
    kw = [k["id"] for k in step.baseline["keyword_results"]]
    for i in expect.get("keyword_misses", []):
        out.append(_claim(f"keyword search misses {i}", i not in kw, kw))
    for i in expect.get("keyword_returns_unsuitable", []):
        cat = r.by_id(i).category
        out.append(_claim(f"keyword search returns {i}, which brokerage rejects",
                          i in kw and cat in (EXCLUDED, NOT_CANDIDATE, UNSUPPORTED), [kw, cat]))
    return out


def evaluate_scenario(scenario: Dict[str, Any], catalogue=None) -> Dict[str, Any]:
    session: Session = run_scenario(scenario, catalogue)
    steps = []
    for step, spec in zip(session.steps, scenario["steps"]):
        if "expect" in spec:
            claims = check_step(step, spec["expect"])
            steps.append({"step": step.number, "label": step.label(), "claims": claims,
                          "ok": all(c["ok"] for c in claims)})
    return {"id": scenario["id"], "title": scenario["title"],
            "demonstrates": scenario.get("demonstrates", ""), "steps": steps,
            "ok": all(s["ok"] for s in steps)}


def evaluate_all(scenarios: Optional[List[Dict[str, Any]]] = None, catalogue=None) -> Dict[str, Any]:
    results = [evaluate_scenario(s, catalogue) for s in (scenarios or load_scenarios())]
    claims = [c for r in results for s in r["steps"] for c in s["claims"]]
    return {"ok": all(r["ok"] for r in results), "scenarios": results,
            "claims_passed": sum(c["ok"] for c in claims), "claims_total": len(claims)}
