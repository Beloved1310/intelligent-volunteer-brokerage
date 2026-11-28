#!/usr/bin/env python3
"""Run the supplied volunteer cases through the brokerage engine (the same engine the interface uses).

The case files' structured fields are used as given (see brokerage/cases.py), and the
statement is also run through the interpreter as a cross-check, so any difference between
the two readings is printed rather than hidden.

Examples
  python run.py data/case_a.json
  python run.py --both                       # Case A, Case B, and what changed between them
  python run.py --both --compare --trace
  python run.py data/case_a.json --set credentials.safeguarding_clearance=verified
  python run.py data/case_a.json --set requirements.max_distance_miles=5
  python run.py data/case_a.json --set 'requirements.modes=["in_person"]'   # this is Case B
  python run.py data/case_b.json --policy fit_first
  python run.py --both --json
"""
import argparse
import json
import sys
from pathlib import Path

from brokerage import broker, interpret, load_catalogue
from brokerage.baseline import compare_with_brokerage
from brokerage.cases import check_against_case, needs_from_case
from brokerage.domain import FIT_LABELS, STATUS_LABELS, format_miles
from brokerage.knowledge import label
from brokerage.ranking import DEFAULT_POLICY, POLICIES
from brokerage.simulation import compare, policy_alternative
from brokerage.views import availability_phrase, transition_view

ROOT = Path(__file__).parent


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def apply_set(case, assignment):
    """--set a.b.c=value ; value is parsed as JSON if possible, else kept as text."""
    path, _, raw = assignment.partition("=")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    node = case
    keys = path.split(".")
    for k in keys[:-1]:
        node = node.setdefault(k, {})
    node[keys[-1]] = value


def describe_needs(needs):
    r = needs.requirement
    modes = [m for m, k in (("online", "online"), ("in person", "in_person")) if r(k).value]
    dist = r("max_distance_miles").value
    prefs = [f"{label(k)} (weight {p.weight:g})" for k, p in needs.preferences.items()]
    creds = [f"{label(k).lower()} = {f.value.replace('_', ' ')}" for k, f in needs.credentials.items()]
    return [f"  Hard requirements: {availability_phrase(r('days').value, r('periods').value)}; "
            f"{' or '.join(modes) or 'no mode'}; travel up to {format_miles(dist) if dist else 'not stated'}",
            f"  Preferences:       {', '.join(prefs) or 'none'}",
            f"  Uncertain:         {', '.join(c for c in creds if 'unknown' in c or 'claimed' in c) or 'none'}"]


def statement_check(case, prior_read):
    """Interpret the statement (on top of the previous case, if it describes a change) and
    compare that reading with the case file's structured needs."""
    if not case.get("statement"):
        return [], prior_read
    read = interpret(case["statement"], prior_read)
    key = "B" if prior_read is not None else "A"
    chk = check_against_case(read, key)
    diffs = [f"{d['field']}: interpreter {d['interpreted']}, case file {d['case_file']}"
             for d in chk["differences"]]
    note = "; ".join(diffs) if diffs else "agrees with the case file on every field"
    basis = " (read on top of the previous case)" if prior_read is not None else ""
    return [f"  Statement cross-check{basis}: {note}"], read


def check_lines(e):
    by = {c.name: c for c in e.checks}
    return [f"{n}: {by[n].status.upper()} ({by[n].detail})" for n in ("availability", "mode", "distance")
            if n in by]


def print_case(case, needs, result, trace, alt, check):
    print("=" * 78)
    print(f"CASE {case.get('case', '')}")
    print("=" * 78)
    if case.get("statement"):
        print(f"Volunteer said: \"{case['statement']}\"")
    print("Needs used (from the case file's structured fields):")
    print("\n".join(describe_needs(needs)))
    print("\n".join(check))
    print(f"Ranking policy: {POLICIES[result.policy]['label']}. {POLICIES[result.policy]['description']}")
    print()
    print(f"RECOMMENDED ({len(result.recommendations)} of up to 3)")
    if not result.recommendations:
        print("  No suitable confirmed opportunity found.")
    for r in result.recommendations:
        e, x, b = r.evaluation, r.explanation, r.brief
        print(f"  {r.rank}. {e.opportunity.title}")
        print(f"     Fit: {x.fit_label} · Feasibility: {x.status_label}")
        print(f"     Evidence: {x.evidence}")
        for line in check_lines(e):
            print(f"     {line}")
        print(f"     For the volunteer: {' '.join(x.why)}")
        for c in b.conflicts:
            print(f"     Conflicting signal: {c}")
        for c in b.check_with_organisation:
            print(f"     Check with the organisation: {c}")
        for c in b.ask_the_volunteer:
            print(f"     Ask the volunteer: {c}")
        print(f"     Why this rank: {b.rank_reason}")
    feasible_rest = [rr.evaluation for rr in result.also_viable] + \
                    [e for e in result.not_relevant if e.feasibility.status != "excluded"]
    if feasible_rest:
        print("\nFEASIBLE BUT NOT RECOMMENDED")
        for e in feasible_rest:
            why = (f"ranked #{e.rank}, beyond the top three" if e.rank
                   else "it offers nothing the volunteer asked for")
            print(f"  - {e.opportunity.title} [{FIT_LABELS[e.relevance.level]}, "
                  f"{STATUS_LABELS[e.feasibility.status]}]: {why}")
    excluded = [e for e in result.evaluations if e.feasibility.status == "excluded"]
    if excluded:
        print("\nEXCLUDED BY A HARD CONSTRAINT")
        for e in excluded:
            print(f"  - {e.opportunity.title} [{FIT_LABELS[e.relevance.level]}]: "
                  + " ".join(c.detail for c in e.failures))
    others = alt["alternatives"]
    for name, a in others.items():
        same = "the same three, in the same order" if a["same_as_current"] else ", ".join(a["order"])
        print(f"\nUnder '{a['label']}' instead: {same}. {alt['note']}")
    if trace:
        print("\nTRACE (every opportunity, every check)")
        print(f"  {'Opportunity':28} {'avail':8} {'mode':8} {'dist':8} {'elig':8} {'relevance':9} match level")
        for e in result.evaluations:
            st = {c.name: c.status for c in e.checks}
            print(f"  {e.opportunity.title:28} {st['availability']:8} {st['mode']:8} {st['distance']:8} "
                  f"{st['eligibility']:8} {e.relevance.level:9} {e.match_level}")
    print()


def print_compare(case, result, catalogue):
    b = compare_with_brokerage(result, catalogue)
    print("-" * 78)
    print(f"KEYWORD SEARCH vs BROKERAGE · {case.get('case', '')}")
    print("-" * 78)
    print(f"Keyword search on the statement's words {b['query_words']}:")
    for k in b["keyword_results"]:
        print(f"   - {k['title']} (matched: {', '.join(k['hits'])}). Brokerage: {k['brokerage']}")
    print("Brokerage:")
    for r in b["brokerage_results"]:
        print(f"   {r['rank']}. {r['title']} [{r['fit']}, {r['status']}]")
    for name, lines in b["lessons"].items():
        print(f"{name.replace('_', ' ').capitalize()}:")
        for line in lines:
            print(f"   - {line}")
    print()


def to_json(case, result, alt):
    def rec(r):
        e, x, b = r.evaluation, r.explanation, r.brief
        return {"rank": r.rank, "id": e.opportunity.id, "title": e.opportunity.title,
                "fit": x.fit_label, "feasibility": x.status_label, "evidence": x.evidence,
                "checks": {c.name: c.status for c in e.checks}, "reason": x.why,
                "conflicts": b.conflicts, "check_with_organisation": b.check_with_organisation,
                "ask_the_volunteer": b.ask_the_volunteer, "rank_reason": b.rank_reason}
    return {"case": case.get("case"), "policy": result.policy,
            "recommended": [rec(r) for r in result.recommendations],
            "feasible_not_recommended": [e.opportunity.title for e in result.evaluations
                                         if e.feasibility.status != "excluded"
                                         and e.opportunity.id not in
                                         [r.evaluation.opportunity.id for r in result.recommendations]],
            "excluded": {e.opportunity.title: " ".join(c.detail for c in e.failures)
                         for e in result.evaluations if e.feasibility.status == "excluded"},
            "policy_alternative": alt}


def main(argv=None):
    p = argparse.ArgumentParser(description="Run the supplied volunteer cases through the brokerage engine")
    p.add_argument("case_files", nargs="*", help="volunteer case JSON file(s)")
    p.add_argument("--both", action="store_true", help="run data/case_a.json then data/case_b.json")
    p.add_argument("--opps", default=str(ROOT / "data" / "opportunities.json"))
    p.add_argument("--set", action="append", default=[], metavar="PATH=VALUE",
                   help="override a case field, e.g. requirements.max_distance_miles=5")
    p.add_argument("--policy", choices=list(POLICIES), default=DEFAULT_POLICY)
    p.add_argument("--trace", action="store_true", help="show every check for every opportunity")
    p.add_argument("--compare", action="store_true", help="compare with a naive keyword search")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    a = p.parse_args(argv)

    files = a.case_files or []
    if a.both or not files:
        files = [str(ROOT / "data" / "case_a.json"), str(ROOT / "data" / "case_b.json")]
    catalogue = load_catalogue(a.opps)

    out, results, read = [], [], None
    for f in files:
        case = load(f)
        for s in a.set:
            apply_set(case, s)
        needs = needs_from_case(case)
        result = broker(needs, catalogue, a.policy)
        alt = policy_alternative(result)
        results.append((case, result))
        check, read = statement_check(case, read if results[:-1] else None)
        if a.json:
            out.append(to_json(case, result, alt))
            continue
        print_case(case, needs, result, a.trace, alt, check)
        if a.compare:
            print_compare(case, result, catalogue)
    if len(results) == 2 and not a.json:
        (ca, ra), (cb, rb) = results
        t = transition_view(ra, rb, compare(ra, rb))
        print("=" * 78)
        print(f"WHAT CHANGED: {ca.get('case')}  →  {cb.get('case')}  (same engine, same records)")
        print("=" * 78)
        for line in t["what_changed"]:
            print(f"  {line}")
        print("  Previous: " + ", ".join(f"{r['title']} [{r['fit']}, {r['status']}]" for r in t["previous"]))
        print("  Now:      " + ", ".join(f"{r['title']} [{r['fit']}, {r['status']}]" for r in t["now"]))
        print("  Why:")
        for line in t["why"]:
            print(f"   - {line}")
        print()
    if a.json:
        json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
        print()


if __name__ == "__main__":
    main()
