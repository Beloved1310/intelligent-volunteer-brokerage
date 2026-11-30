"""Replay scenarios and check their expected results. Unknown expectation keys fail validation.

Expectation keys (one checker each, registered with @expectation):
  top, includes, not_recommended          which roles are (or are not) recommended
  match_level, relevance, feasibility     {id: level} / {id: status}
  check, flipped                          check results, and changes at this step
  entered, left, caused_by                top-three changes and the fields that caused them
  candidate, bridge, conflict             retrieval and preference fit evidence
  eligibility, confirm_contains           what the coordinator is told to confirm
  no_online_recommended, no_result, all_candidates_excluded
  text_contains, text_excludes            phrases over every sentence about a role
  keyword_misses, keyword_returns_unsuitable   the keyword-search comparison
"""
from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional

from .concepts import label
from .vocabulary import NOT_RELEVANT, RELEVANT_INFEASIBLE
from .paths import DATA
from .simulation import Session, Step, run_scenario
from .story import NO_RESULT
from .views import present

DEFAULT_SCENARIOS = DATA / "scenarios.json"


def load_scenarios(path=DEFAULT_SCENARIOS) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["scenarios"]


def _claim(desc: str, ok: bool, actual: Any) -> Dict[str, Any]:
    return {"claim": desc, "ok": bool(ok), "actual": actual}


def recommendation_for(step: Step, opp_id: str):
    return next((r for r in step.result.recommendations + step.result.also_viable
                 if r.evaluation.opportunity.id == opp_id), None)


def role_texts(step: Step, opp_id: str) -> List[str]:
    """Every sentence the system produced about one role: checks, explanation, brief."""
    e = step.result.by_id(opp_id)
    out = [c.detail for c in e.checks] + [u.detail for u in e.uncertainties]
    r = recommendation_for(step, opp_id)
    if r:
        x, b = r.explanation, r.brief
        out += [x.headline, x.evidence, x.when_where, x.next_step, *x.why, b.verdict, b.eligibility,
                *b.why_matched, *b.outstanding, *b.conflicts, *b.actions,
                *b.confirm_before_referral, b.why_considered, b.rank_reason]
    return out


# ---- one checker per expectation key ---------------------------------------------------
# Each checker validates one expectation key; registration order sets report order.

Checker = Callable[[Step, Any], List[Dict[str, Any]]]
CHECKERS: Dict[str, Checker] = {}


def expectation(key: str):
    def register(fn: Checker) -> Checker:
        CHECKERS[key] = fn
        return fn
    return register


def _recommended_ids(step: Step) -> List[str]:
    return [a.opportunity.id for a in step.result.recommended]


def _changes(step: Step) -> Dict[str, Any]:
    return step.changes or {"recommendations": {"entered": [], "left": []}, "roles": []}


def _moved_role(step: Step, opp_id: str) -> Dict[str, Any]:
    return next((x for x in _changes(step)["roles"] if x["id"] == opp_id), {})


def _keyword_ids(step: Step) -> List[str]:
    return [k["id"] for k in step.baseline["keyword_results"]]


@expectation("top")
def _top(step, want):
    recs = _recommended_ids(step)
    top = recs[0] if recs else None
    return [_claim(f"ranked first: {want}", top == want, top)]


@expectation("includes")
def _includes(step, ids):
    recs = _recommended_ids(step)
    return [_claim(f"recommended: {i}", i in recs, recs) for i in ids]


@expectation("match_level")
def _match_level(step, levels):
    return [_claim(f"{i} is {lvl}", step.result.by_id(i).match_level == lvl,
                   step.result.by_id(i).match_level) for i, lvl in levels.items()]


@expectation("relevance")
def _relevance(step, levels):
    return [_claim(f"{i} relevance is {lvl}", step.result.by_id(i).relevance.level == lvl,
                   step.result.by_id(i).relevance.level) for i, lvl in levels.items()]


@expectation("feasibility")
def _feasibility(step, statuses):
    return [_claim(f"{i} feasibility is {st}", step.result.by_id(i).feasibility.status == st,
                   step.result.by_id(i).feasibility.status) for i, st in statuses.items()]


@expectation("check")
def _check(step, by_role):
    out = []
    for i, checks in by_role.items():
        got = {c.name: c.status for c in step.result.by_id(i).checks}
        out += [_claim(f"{i}: {name} check is {status}", got.get(name) == status, got.get(name))
                for name, status in checks.items()]
    return out


def _moved(key: str) -> Checker:
    def check(step, ids):
        moved = _changes(step)["recommendations"][key]
        return [_claim(f"{i} {key} the top three", i in moved, moved) for i in ids]
    return check


expectation("entered")(_moved("entered"))
expectation("left")(_moved("left"))


@expectation("caused_by")
def _caused_by(step, by_role):
    out = []
    for i, causes in by_role.items():
        got = _moved_role(step, i).get("caused_by", [])
        out.append(_claim(f"{i} moved because of {', '.join(causes)}",
                          all(c in got for c in causes), got))
    return out


@expectation("no_online_recommended")
def _no_online(step, want):
    if not want:
        return []
    online = [a.opportunity.id for a in step.result.recommended if a.opportunity.mode == "online"]
    return [_claim("no online role recommended", not online, online)]


@expectation("candidate")
def _candidate(step, by_role):
    return [_claim(f"{i} {'is' if want else 'is not'} proposed by retrieval",
                   step.result.by_id(i).candidate == want, step.result.by_id(i).candidate)
            for i, want in by_role.items()]


@expectation("bridge")
def _bridge(step, by_role):
    out = []
    for i, bridges in by_role.items():
        for concept, (said, listing) in bridges.items():
            b = step.result.by_id(i).bridges.get(concept)
            got = [b.volunteer_said, b.listing_says] if b else None
            out.append(_claim(f"{i}: \"{said}\" is linked to \"{listing}\" ({label(concept)})",
                              got == [said, listing], got))
    return out


@expectation("conflict")
def _conflict(step, by_role):
    out = []
    for i, concept in by_role.items():
        got = [c.found for c in step.result.by_id(i).conflicts]
        out.append(_claim(f"{i}: conflict with {label(concept)} recorded", concept in got, got))
    return out


@expectation("eligibility")
def _eligibility(step, by_role):
    out = []
    for i, status in by_role.items():
        rec = recommendation_for(step, i)
        got = rec.brief.eligibility if rec else None
        out.append(_claim(f"{i}: eligibility shown as '{status}'", got == status, got))
    return out


@expectation("confirm_contains")
def _confirm_contains(step, by_role):
    out = []
    for i, text in by_role.items():
        rec = recommendation_for(step, i)
        got = rec.brief.confirm_before_referral if rec else []
        out.append(_claim(f"{i}: coordinator is asked to confirm {text}",
                          any(text in g for g in got), got))
    return out


@expectation("flipped")
def _flipped(step, by_role):
    out = []
    for i, checks in by_role.items():
        got = {f["check"]: [f["before"], f["after"]]
               for f in _moved_role(step, i).get("checks_flipped", [])}
        out += [_claim(f"{i}: {name} changed {pair[0]} -> {pair[1]}", got.get(name) == pair,
                       got.get(name)) for name, pair in checks.items()]
    return out


@expectation("not_recommended")
def _not_recommended(step, ids):
    ranked = [x.opportunity.id for x in step.result.ranked]
    return [_claim(f"{i} is not recommended", i not in ranked, ranked) for i in ids]


@expectation("no_result")
def _no_result(step, want):
    if not want:
        return []
    vol = present(step.result, "volunteer")
    nr = vol.get("no_result") or {}
    ok = vol["message"] == NO_RESULT and not _recommended_ids(step) and bool(nr.get("why"))
    return [_claim(f"says \"{NO_RESULT}\" and explains why", ok,
                   [vol["message"], len(nr.get("why", []))])]


@expectation("all_candidates_excluded")
def _all_excluded(step, want):
    if not want:
        return []
    cands = [e for e in step.result.evaluations if e.candidate]
    bad = [e.opportunity.id for e in cands if e.match_level != RELEVANT_INFEASIBLE]
    return [_claim("every proposed role fails a hard check", cands and not bad, bad)]


@expectation("text_contains")
def _text_contains(step, by_role):
    out = []
    for i, phrases in by_role.items():
        texts = " ".join(role_texts(step, i))
        out += [_claim(f"{i}: says \"{ph}\"", ph in texts, ph in texts) for ph in phrases]
    return out


@expectation("text_excludes")
def _text_excludes(step, by_role):
    out = []
    for i, phrases in by_role.items():
        texts = role_texts(step, i)
        for ph in phrases:
            hit = [t for t in texts if ph in t]
            out.append(_claim(f"{i}: never says \"{ph}\"", not hit, hit[:2]))
    return out


@expectation("keyword_misses")
def _keyword_misses(step, ids):
    kw = _keyword_ids(step)
    return [_claim(f"keyword search misses {i}", i not in kw, kw) for i in ids]


@expectation("keyword_returns_unsuitable")
def _keyword_unsuitable(step, ids):
    kw = _keyword_ids(step)
    out = []
    for i in ids:
        lvl = step.result.by_id(i).match_level
        out.append(_claim(f"keyword search returns {i}, which brokerage rejects",
                          i in kw and lvl in (RELEVANT_INFEASIBLE, NOT_RELEVANT), [kw, lvl]))
    return out


KNOWN_KEYS = frozenset(CHECKERS)


def check_step(step: Step, expect: Dict[str, Any]) -> List[Dict[str, Any]]:
    unknown = set(expect) - KNOWN_KEYS
    if unknown:   # a misspelt or renamed key must fail loudly, never be skipped
        raise ValueError(f"Unknown expectation keys at step {step.number}: {sorted(unknown)}")
    return [claim for key, checker in CHECKERS.items() if key in expect
            for claim in checker(step, expect[key])]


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
