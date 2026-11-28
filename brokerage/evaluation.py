"""The evaluation panel (data/evaluation_tests.json): each designed-behaviour test with its
input, what was expected, what the system actually did (written from its output, never
from the expectation), and pass or fail. The claims themselves are checked by claims.py.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from .catalogue import load_catalogue, parse_opportunity
from .claims import check_step, recommendation_for
from .concepts import label
from .domain import FEASIBILITY_LABELS, MATCH_LABELS, PASS
from .paths import DATA
from .simulation import Step, run_scenario
from .views import present

DEFAULT_TESTS = DATA / "evaluation_tests.json"


def load_evaluation_tests(path=DEFAULT_TESTS) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def actual_behaviour(step: Step, focus: List[str]) -> List[str]:
    """What the system actually did, described from its output, never from the expectation."""
    r = step.result
    out = []
    for i in focus:
        e = r.by_id(i)
        title = e.opportunity.title
        if not e.candidate:
            out.append(f"{title}: not proposed by retrieval ({e.retrieval.reason})")
            continue
        links = "; ".join(f"\"{b.volunteer_said}\" ~ \"{b.listing_says}\" ({label(b.concept)})"
                          for b in e.bridges.values())
        checks = ", ".join(f"{c.name} {c.status.upper()}" for c in e.checks if c.name != "exclusions"
                           or c.status != PASS)
        placed = (f"recommended #{e.rank}" if e.rank and e.rank <= len(r.recommendations)
                  else f"viable, ranked #{e.rank}" if e.rank else "not recommended")
        line = (f"{title}: proposed; linked {links or 'nothing'}; relevance {e.relevance.level}; "
                f"checks: {checks}; {FEASIBILITY_LABELS[e.feasibility.status]}; "
                f"{MATCH_LABELS[e.match_level].lower()}; {placed}.")
        if e.conflicts:
            line += " Conflict: " + "; ".join(f"wants {label(c.preferred)}, role involves "
                                              f"{label(c.found)} (\"{c.listing_says}\")"
                                              for c in e.conflicts) + "."
        rec = recommendation_for(step, i)
        if rec and rec.brief.confirm_before_referral:
            line += " Before referral, confirm " + "; ".join(rec.brief.confirm_before_referral) + "."
        out.append(line)
    if step.changes:
        ch = step.changes
        name = {e.opportunity.id: e.opportunity.title for e in r.evaluations}
        out.append(f"Changed input: {', '.join(ch['fields_changed']) or 'none'}. Left the top three: "
                   f"{', '.join(name[i] for i in ch['recommendations']['left']) or 'none'}; entered: "
                   f"{', '.join(name[i] for i in ch['recommendations']['entered']) or 'none'}.")
        for role in ch["roles"]:
            if role["checks_flipped"]:
                flips = ", ".join(f"{f['check']} {f['before']}->{f['after']}" for f in role["checks_flipped"])
                out.append(f"Trace: {role['title']} moved because of {', '.join(role['caused_by'])} "
                           f"({flips}).")
    recs = [x.evaluation.opportunity.title for x in r.recommendations]
    if recs:
        out.append("Recommended: " + ", ".join(recs) + ".")
    else:
        nr = present(r, "volunteer")["no_result"]
        out.append(f"Said: \"{nr['message']}\" Reasons given: {len(nr['why'])}.")
    return out


def run_test(test: Dict[str, Any], catalogue=None) -> Dict[str, Any]:
    cat = list(catalogue if catalogue is not None else load_catalogue())
    cat += [parse_opportunity(d) for d in test.get("extra_opportunities", [])]
    session = run_scenario(test, cat)
    claims, last = [], None
    for step, spec in zip(session.steps, test["steps"]):
        if "expect" in spec:
            claims += check_step(step, spec["expect"])
            last = step
    passed = bool(claims) and all(c["ok"] for c in claims)
    failed = [c for c in claims if not c["ok"]]
    reason = (f"All {len(claims)} claims held: " + "; ".join(c["claim"] for c in claims) + "."
              if passed else
              "Failed: " + "; ".join(f"{c['claim']} (got {c['actual']})" for c in failed) + ".")
    return {"id": test["id"], "number": test["number"], "title": test["title"],
            "input": test["input"], "expected": test["expected"],
            "actual": actual_behaviour(last, test.get("focus", [])) if last else [],
            "result": "PASS" if passed else "FAIL", "reason": reason, "claims": claims,
            "steps": [{k: v for k, v in st.items() if k != "expect"} for st in test["steps"]],
            "extra_opportunities": test.get("extra_opportunities", []),
            **{k: test[k] for k in ("known_limitation", "potential_false_positive",
                                    "potential_false_negative", "next_research_question")}}


def run_tests(path=DEFAULT_TESTS, catalogue=None) -> Dict[str, Any]:
    spec = load_evaluation_tests(path)
    results = [run_test(t, catalogue) for t in spec["tests"]]
    return {"disclaimer": spec["disclaimer"], "tests": results,
            "passed": sum(t["result"] == "PASS" for t in results), "total": len(results),
            "ok": all(t["result"] == "PASS" for t in results)}
