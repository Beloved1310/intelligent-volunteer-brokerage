"""Evaluation layer: replay scenarios and check their stated expectations (NFR14).

A scenario step may carry an 'expect' block (see data/scenarios.json). Each key
is one observable claim about the brokerage output:

  top                         id ranked first (null = no recommendation)
  includes                    ids that must be among the recommendations
  relevance / feasibility     {id: level} / {id: status}, checked separately
  match_level                 {id: match level}
  check                       {id: {check name: pass/fail/unknown}}
  entered / left              ids that must enter / leave the top three at this step
  caused_by                   {id: [changed fields that must be named as the cause]}
  no_online_recommended       no online role may be recommended
  keyword_misses              ids the naive keyword search must miss
  keyword_returns_unsuitable  ids keyword search returns that brokerage excludes or rejects
  candidate                   {id: true/false}: did retrieval propose it?
  bridge                      {id: {concept: [volunteer's words, listing's words]}}
  conflict                    {id: concept found in the role that clashes with a preference}
  eligibility                 {id: eligibility status shown to the coordinator}
  confirm_contains            {id: text that must appear in "Before referral, confirm..."}
  flipped                     {id: {check: [before, after]}} at this step
  not_recommended             ids that must not be recommended at all (top three or beyond)
  no_result                   true: "No suitable confirmed opportunity found." with reasons
  all_candidates_excluded     true: every proposed role failed a hard check
  text_contains / text_excludes  {id: [phrases]} over every sentence produced about that role

The same file drives the tests, `python evaluate.py` and the interface's demo
checklist, so the demonstration cannot drift from what is verified.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from .domain import FEASIBILITY_LABELS, MATCH_LABELS, NOT_RELEVANT, RELEVANT_INFEASIBLE
from .knowledge import DATA, label, load_catalogue, parse_opportunity
from .simulation import Session, Step, run_scenario
from .views import NO_RESULT, present

DEFAULT_SCENARIOS = DATA / "scenarios.json"


def load_scenarios(path=DEFAULT_SCENARIOS) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["scenarios"]


def _claim(desc: str, ok: bool, actual: Any) -> Dict[str, Any]:
    return {"claim": desc, "ok": bool(ok), "actual": actual}


KNOWN_KEYS = {"top", "includes", "match_level", "relevance", "feasibility", "check", "entered",
              "left", "caused_by", "no_online_recommended", "keyword_misses",
              "keyword_returns_unsuitable", "candidate", "bridge", "conflict", "eligibility",
              "confirm_contains", "flipped", "not_recommended", "no_result",
              "all_candidates_excluded", "text_contains", "text_excludes"}


def _rec(step: Step, opp_id: str):
    return next((r for r in step.result.recommendations + step.result.also_viable
                 if r.evaluation.opportunity.id == opp_id), None)


def role_texts(step: Step, opp_id: str) -> List[str]:
    """Every sentence the system produced about one role: checks, explanation, brief."""
    e = step.result.by_id(opp_id)
    out = [c.detail for c in e.checks] + [u.detail for u in e.uncertainties]
    r = _rec(step, opp_id)
    if r:
        x, b = r.explanation, r.brief
        out += [x.headline, x.evidence, x.when_where, x.next_step, *x.why, b.verdict, b.eligibility,
                *b.why_matched, *b.outstanding, *b.conflicts, *b.actions,
                *b.confirm_before_referral, b.why_considered, b.rank_reason]
    return out


def check_step(step: Step, expect: Dict[str, Any]) -> List[Dict[str, Any]]:
    unknown = set(expect) - KNOWN_KEYS
    if unknown:   # a misspelt or renamed key must fail loudly, never be skipped
        raise ValueError(f"Unknown expectation keys at step {step.number}: {sorted(unknown)}")
    r = step.result
    recs = [a.opportunity.id for a in r.recommended]
    out = []
    if "top" in expect:
        top = recs[0] if recs else None
        out.append(_claim(f"ranked first: {expect['top']}", top == expect["top"], top))
    for i in expect.get("includes", []):
        out.append(_claim(f"recommended: {i}", i in recs, recs))
    for i, lvl in expect.get("match_level", {}).items():
        got = r.by_id(i).match_level
        out.append(_claim(f"{i} is {lvl}", got == lvl, got))
    for i, lvl in expect.get("relevance", {}).items():
        got = r.by_id(i).relevance.level
        out.append(_claim(f"{i} relevance is {lvl}", got == lvl, got))
    for i, st in expect.get("feasibility", {}).items():
        got = r.by_id(i).feasibility.status
        out.append(_claim(f"{i} feasibility is {st}", got == st, got))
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
    for i, want in expect.get("candidate", {}).items():
        got = r.by_id(i).candidate
        out.append(_claim(f"{i} {'is' if want else 'is not'} proposed by retrieval", got == want, got))
    for i, bridges in expect.get("bridge", {}).items():
        for concept, (said, listing) in bridges.items():
            b = r.by_id(i).bridges.get(concept)
            got = [b.volunteer_said, b.listing_says] if b else None
            out.append(_claim(f"{i}: \"{said}\" is linked to \"{listing}\" ({label(concept)})",
                              got == [said, listing], got))
    for i, concept in expect.get("conflict", {}).items():
        got = [c.found for c in r.by_id(i).conflicts]
        out.append(_claim(f"{i}: conflict with {label(concept)} recorded", concept in got, got))
    for i, status in expect.get("eligibility", {}).items():
        rec = _rec(step, i)
        got = rec.brief.eligibility if rec else None
        out.append(_claim(f"{i}: eligibility shown as '{status}'", got == status, got))
    for i, text in expect.get("confirm_contains", {}).items():
        rec = _rec(step, i)
        got = rec.brief.confirm_before_referral if rec else []
        out.append(_claim(f"{i}: coordinator is asked to confirm {text}",
                          any(text in g for g in got), got))
    for i, checks in expect.get("flipped", {}).items():
        role = next((x for x in ch["roles"] if x["id"] == i), None)
        got = {f["check"]: [f["before"], f["after"]] for f in (role or {}).get("checks_flipped", [])}
        for name, pair in checks.items():
            out.append(_claim(f"{i}: {name} changed {pair[0]} -> {pair[1]}", got.get(name) == pair,
                              got.get(name)))
    for i in expect.get("not_recommended", []):
        ranked = [x.opportunity.id for x in r.ranked]
        out.append(_claim(f"{i} is not recommended", i not in ranked, ranked))
    if expect.get("no_result"):
        vol = present(r, "volunteer")
        nr = vol.get("no_result") or {}
        out.append(_claim(f"says \"{NO_RESULT}\" and explains why",
                          vol["message"] == NO_RESULT and not recs and bool(nr.get("why")),
                          [vol["message"], len(nr.get("why", []))]))
    if expect.get("all_candidates_excluded"):
        cands = [e for e in r.evaluations if e.candidate]
        bad = [e.opportunity.id for e in cands if e.match_level != RELEVANT_INFEASIBLE]
        out.append(_claim("every proposed role fails a hard check", cands and not bad, bad))
    for i, phrases in expect.get("text_contains", {}).items():
        texts = " ".join(role_texts(step, i))
        for ph in phrases:
            out.append(_claim(f"{i}: says \"{ph}\"", ph in texts, ph in texts))
    for i, phrases in expect.get("text_excludes", {}).items():
        texts = role_texts(step, i)
        for ph in phrases:
            hit = [t for t in texts if ph in t]
            out.append(_claim(f"{i}: never says \"{ph}\"", not hit, hit[:2]))
    kw = [k["id"] for k in step.baseline["keyword_results"]]
    for i in expect.get("keyword_misses", []):
        out.append(_claim(f"keyword search misses {i}", i not in kw, kw))
    for i in expect.get("keyword_returns_unsuitable", []):
        lvl = r.by_id(i).match_level
        out.append(_claim(f"keyword search returns {i}, which brokerage rejects",
                          i in kw and lvl in (RELEVANT_INFEASIBLE, NOT_RELEVANT), [kw, lvl]))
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


# ---- the evaluation panel (data/evaluation_tests.json) ---------------------------------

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
                           or c.status != "pass")
        placed = (f"recommended #{e.rank}" if e.rank and e.rank <= len(r.recommendations)
                  else f"viable, ranked #{e.rank}" if e.rank else "not recommended")
        line = (f"{title}: proposed; linked {links or 'nothing'}; relevance {e.relevance.level}; "
                f"checks: {checks}; {FEASIBILITY_LABELS[e.feasibility.status]}; "
                f"{MATCH_LABELS[e.match_level].lower()}; {placed}.")
        if e.conflicts:
            line += " Conflict: " + "; ".join(f"wants {label(c.preferred)}, role involves "
                                              f"{label(c.found)} (\"{c.listing_says}\")"
                                              for c in e.conflicts) + "."
        rec = _rec(step, i)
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
