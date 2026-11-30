"""The evaluation panel (data/evaluation_tests.json): each designed-behaviour test with its
input, what was expected, what the system actually did (written from its output, never
from the expectation), and pass or fail. The claims themselves are checked by claims.py.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from .catalogue import load_catalogue, parse_opportunity
from .claims import check_step, recommendation_for
from .concepts import label
from .vocabulary import NEEDS_CHECKING, PASS
from .wording import FEASIBILITY_LABELS, FIT_LABELS, MATCH_LABELS, STATUS_LABELS, ordinal, status_text
from .paths import DATA
from .simulation import Step, run_scenario
from .views import CHECK_NAMES, present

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
        links = " · ".join(f"\"{b.volunteer_said}\" matches \"{b.listing_says}\" ({label(b.concept)})"
                          for b in e.bridges.values())
        checks = ", ".join(f"{c.name} {c.status.upper()}" for c in e.checks if c.name != "exclusions"
                           or c.status != PASS)
        placed = (f"recommended, ranked {ordinal(e.rank)}" if e.rank and e.rank <= len(r.recommendations)
                  else f"viable, ranked {ordinal(e.rank)}" if e.rank else "not recommended")
        line = (f"{title}: proposed. Linked: {links or 'nothing'}. Relevance: {e.relevance.level}. "
                f"Checks: {checks}. {FEASIBILITY_LABELS[e.feasibility.status]}, "
                f"{MATCH_LABELS[e.match_level].lower()}, {placed}.")
        if e.conflicts:
            line += " Conflict: " + " · ".join(f"wants {label(c.preferred)}, role involves "
                                              f"{label(c.found)} (\"{c.listing_says}\")"
                                              for c in e.conflicts) + "."
        rec = recommendation_for(step, i)
        if rec and rec.brief.confirm_before_referral:
            line += " Before referral, confirm " + " · ".join(rec.brief.confirm_before_referral) + "."
        out.append(line)
    if step.changes:
        ch = step.changes
        name = {e.opportunity.id: e.opportunity.title for e in r.evaluations}
        out.append(f"Changed input: {', '.join(ch['fields_changed']) or 'none'}. Left the top three: "
                   f"{', '.join(name[i] for i in ch['recommendations']['left']) or 'none'}. Entered: "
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


# Claims about one role that read better as one line: what it says, never says, and check results.
def _quoted_list(verb: str):
    """Join one role's claims into one line: 'Role: says "a", "b"'."""
    return lambda role, xs: f"{role}: {verb} " + ", ".join(f'"{x}"' for x in xs)


_GROUPS = (
    (re.compile(r'^(.*): never says "(.*)"$'), _quoted_list("never says")),
    (re.compile(r'^(.*): says "(.*)"$'), _quoted_list("says")),
)
_CHECK = re.compile(r"^(.*): (\w+) check is (\w+)$")


def _and(xs: List[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def readable_checks(claims: List[Dict[str, Any]], titles: Dict[str, str]) -> List[Dict[str, Any]]:
    """Each claim in plain words, for the page: role titles instead of ids, labels instead of codes,
    and runs of similar claims about one role (says, never says, check results) merged into one line."""
    out: List[Dict[str, Any]] = []
    for c in claims:
        text = c["claim"]
        for i, t in sorted(titles.items(), key=lambda kv: -len(kv[0])):
            text = text.replace(i, t)
        for code, words in MATCH_LABELS.items():
            text = text.replace(f"is {code}", f"is {words.lower()}")
        text = (text.replace(f"feasibility is {NEEDS_CHECKING}", status_text(NEEDS_CHECKING))
                .replace("feasibility is confirmed", "is confirmed")
                .replace(" -> ", " → ").replace("ranked first: None", "nothing ranked first")
                .replace(" check is fail", " check fails").replace(" check is pass", " check passes"))
        key, item, render = None, None, None
        for n, (pattern, fmt) in enumerate(_GROUPS):
            m = pattern.match(text)
            if m:
                key, item, render = (n, m.group(1)), m.group(2), (lambda xs, r=m.group(1), f=fmt: f(r, xs))
                break
        m = _CHECK.match(text)
        if m:
            role, value = m.group(1), m.group(3)
            key, item = ("check", role, value), m.group(2)
            render = lambda xs, r=role, v=value: f"{r}: {_and(xs)} {'check is' if len(xs) == 1 else 'checks are'} {v}"
        if key and out and out[-1].get("key") == key:
            out[-1]["items"].append(item)
            out[-1]["ok"] = out[-1]["ok"] and c["ok"]
            out[-1]["text"] = out[-1]["render"](out[-1]["items"])
            continue
        out.append({"text": text, "ok": c["ok"], "key": key, "items": [item], "render": render})
    return [{"text": x["text"], "ok": x["ok"]} for x in out]


def output_view(step: Step, focus: List[str]) -> Dict[str, Any]:
    """The same facts as actual_behaviour, as fields the page can lay out: one entry per role in
    focus, the roles recommended, and what changed or why nothing was offered."""
    r = step.result
    roles = []
    for i in focus:
        e = r.by_id(i)
        if not e.candidate:
            roles.append({"title": e.opportunity.title, "proposed": False, "why_not": e.retrieval.reason})
            continue
        rec = recommendation_for(step, i)
        placed = (f"Recommended, ranked {ordinal(e.rank)}" if e.rank and e.rank <= len(r.recommendations)
                  else f"Ranked {ordinal(e.rank)}, below the top three" if e.rank else "Not recommended")
        roles.append({
            "title": e.opportunity.title, "proposed": True,
            "links": [{"said": b.volunteer_said, "listing": b.listing_says, "meaning": label(b.concept)}
                      for b in e.bridges.values()],
            "fit": FIT_LABELS[e.relevance.level], "status": STATUS_LABELS[e.feasibility.status],
            "checks": [{"name": CHECK_NAMES.get(c.name, c.name), "status": c.status, "detail": c.detail}
                       for c in e.checks if c.name != "exclusions" or c.status != PASS],
            "placed": placed,
            "conflicts": [f"Wants {label(c.preferred)}, but the role involves {label(c.found)} (\"{c.listing_says}\")"
                          for c in e.conflicts],
            "confirm": list(rec.brief.confirm_before_referral) if rec else [],
        })
    titles = {e.opportunity.id: e.opportunity.title for e in r.evaluations}
    change = None
    if step.changes:
        ch = step.changes
        change = {"fields": list(ch["fields_changed"]),
                  "left": [titles[i] for i in ch["recommendations"]["left"]],
                  "entered": [titles[i] for i in ch["recommendations"]["entered"]],
                  "flips": [{"title": role["title"], "check": CHECK_NAMES.get(f["check"], f["check"]),
                             "before": f["before"], "after": f["after"]}
                            for role in ch["roles"] for f in role["checks_flipped"]]}
    nr = None if r.recommendations else present(r, "volunteer")["no_result"]
    return {"roles": roles, "recommended": [x.evaluation.opportunity.title for x in r.recommendations],
            "change": change,
            "no_result": {"message": nr["message"], "reasons": nr["why"]} if nr else None}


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
    reason = (f"All {len(claims)} claims held: " + " · ".join(c["claim"] for c in claims) + "."
              if passed else
              "Failed: " + " · ".join(f"{c['claim']} (got {c['actual']})" for c in failed) + ".")
    titles = {o.id: o.title for o in cat}
    return {"id": test["id"], "number": test["number"], "title": test["title"],
            "checks": test["checks"], "checked": readable_checks(claims, titles),
            "input": test["input"], "expected": test["expected"],
            "actual": actual_behaviour(last, test.get("focus", [])) if last else [],
            "output": output_view(last, test.get("focus", [])) if last else None,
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
