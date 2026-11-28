#!/usr/bin/env python3
"""Run the matching service on a volunteer input file.

Examples
  python run.py data/case_a.json
  python run.py data/case_b.json --trace
  python run.py --both --compare
  python run.py data/case_a.json --set credentials.safeguarding_clearance=verified
  python run.py data/case_a.json --set requirements.max_distance_miles=5
  python run.py data/case_a.json --policy fit_first
  python run.py data/case_a.json --json
"""
import argparse
import json
import sys
from pathlib import Path

from broker import concepts as C
from broker import explain as X
from broker.baseline import filter_only, keyword_search
from broker.rank import POLICIES, shortlist

ROOT = Path(__file__).parent
DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def apply_set(vol, assignment):
    """--set a.b.c=value ; value is parsed as JSON if possible, else kept as text."""
    path, _, raw = assignment.partition("=")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    node = vol
    keys = path.split(".")
    for k in keys[:-1]:
        node = node.setdefault(k, {})
    node[keys[-1]] = value


def describe_input(vol):
    r = vol["requirements"]
    days = [d for d in DAY_ORDER if d in r["days"]]
    day_text = "weekdays" if days == DAY_ORDER[:5] else ", ".join(days)
    modes = " or ".join("online" if m == "online" else "in person" for m in r["modes"])
    prefs = [f"{C.label(k)} (weight {v})" for k, v in vol["preferences"].items() if not k.startswith("_")]
    creds = [f"{k.replace('_', ' ')} = {v}" for k, v in vol.get("credentials", {}).items() if not k.startswith("_")]
    detected = C.find_concepts(vol.get("statement", ""))
    lines = [
        f"  Requirements (hard): {day_text}, {', '.join(r['periods'])}; {modes}; "
        f"in person within {r.get('max_distance_miles')} miles",
        f"  Preferences (soft):  {', '.join(prefs) or 'none'}",
        f"  Uncertain facts:     {', '.join(creds) or 'none'}",
        "  Concepts the map finds in the statement: "
        + (", ".join(f"{k} (\"{v[0]}\")" for k, v in detected.items()) or "none"),
    ]
    return "\n".join(lines)


def print_report(vol, opps, policy, trace):
    res = shortlist(vol, opps, policy)
    print("=" * 78)
    print(f"CASE {vol.get('case', '')}")
    print("=" * 78)
    if vol.get("statement"):
        print(f"Volunteer said: \"{vol['statement']}\"")
    print("Interpreted as:")
    print(describe_input(vol))
    print(f"Ranking policy: {policy}")
    print()

    recs = res["recommended"]
    print(f"RECOMMENDED ({len(recs)} of up to 3)")
    if not recs:
        print("  None. No role passes the hard constraints and meets a stated preference.")
    for i, ev in enumerate(recs, 1):
        print(f"  {i}. {ev.opp['title']}  [{ev.tier_label} · fit score {ev.score:.2f}]")
        print(f"     For the volunteer:   {X.volunteer_reason(ev)}")
        print(f"     For the coordinator: {X.coordinator_note(ev)}")
    confirmed = sum(ev.feasibility == "confirmed" for ev in recs)
    if recs and confirmed < len(recs):
        print(f"  Note: only {confirmed} of {len(recs)} recommendations "
              f"{'is' if confirmed == 1 else 'are'} fully confirmed; "
              f"the others need the checks listed before referral.")

    if res["also_viable"]:
        print("\nALSO VIABLE (beyond the top three)")
        for ev in res["also_viable"]:
            print(f"  - {ev.opp['title']} [{ev.tier_label}]: {X.coordinator_note(ev)}")
    if res["feasible_no_fit"]:
        print("\nFEASIBLE BUT NOT RECOMMENDED")
        for ev in res["feasible_no_fit"]:
            print(f"  - {ev.opp['title']}: {X.no_fit_reason(ev)}")
    if res["excluded"]:
        print("\nEXCLUDED BY HARD CONSTRAINTS")
        for ev in res["excluded"]:
            print(f"  - {ev.opp['title']}: {X.exclusion_reason(ev)}")

    if trace:
        print("\nTRACE (every role, every check)")
        head = f"  {'Role':28} {'avail':8} {'mode':8} {'dist':8} {'elig':8} {'fit':8} {'score':5}  derived concepts"
        print(head)
        for ev in res["all"]:
            st = {c.name: c.status for c in ev.checks}
            tags = ", ".join(f"{k}<-\"{v[0]}\"" for k, v in ev.concepts.items())
            print(f"  {ev.opp['title']:28} {st['availability']:8} {st['mode']:8} {st['distance']:8} "
                  f"{st['eligibility']:8} {ev.fit:8} {ev.score:<5.2f}  {tags}")
    print()
    return res


def print_comparison(vol, opps, policy):
    print("-" * 78)
    print(f"COMPARISON FOR CASE {vol.get('case', '')}")
    print("-" * 78)
    keywords = ["one to one", "digital"]
    print(f"1) Keyword search for the volunteer's words {keywords}, no constraints:")
    for n, title, hits in keyword_search(opps, keywords):
        print(f"   - {title} (matched: {', '.join(hits)})")
    print("2) Filter only (availability, mode, distance; blank distance passes), unranked:")
    for title in filter_only(opps, vol):
        print(f"   - {title}")
    print("3) This prototype:")
    for i, ev in enumerate(shortlist(vol, opps, policy)["recommended"], 1):
        print(f"   {i}. {ev.opp['title']} [{ev.tier_label}]")
    print()


def to_json(vol, opps, policy):
    res = shortlist(vol, opps, policy)
    def item(ev):
        return {"id": ev.opp["id"], "title": ev.opp["title"], "tier": ev.tier_label,
                "feasibility": ev.feasibility, "fit": ev.fit, "score": ev.score,
                "volunteer_reason": X.volunteer_reason(ev),
                "coordinator_note": X.coordinator_note(ev),
                "checks": {c.name: c.status for c in ev.checks}}
    return {"case": vol.get("case"), "policy": policy,
            "recommended": [item(e) for e in res["recommended"]],
            "feasible_no_fit": [e.opp["title"] for e in res["feasible_no_fit"]],
            "excluded": {e.opp["title"]: X.exclusion_reason(e) for e in res["excluded"]}}


def main(argv=None):
    p = argparse.ArgumentParser(description="Volunteer matching prototype")
    p.add_argument("case_files", nargs="*", help="volunteer input JSON file(s)")
    p.add_argument("--both", action="store_true", help="run data/case_a.json and data/case_b.json")
    p.add_argument("--opps", default=str(ROOT / "data" / "opportunities.json"))
    p.add_argument("--set", action="append", default=[], metavar="PATH=VALUE",
                   help="override an input field, e.g. requirements.max_distance_miles=5")
    p.add_argument("--policy", choices=list(POLICIES), default="confirmed_first")
    p.add_argument("--trace", action="store_true", help="show every check for every role")
    p.add_argument("--compare", action="store_true", help="compare with keyword search and filter-only")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    a = p.parse_args(argv)

    files = a.case_files or []
    if a.both or not files:
        files = [str(ROOT / "data" / "case_a.json"), str(ROOT / "data" / "case_b.json")]
    opps = load(a.opps)["opportunities"]

    out = []
    for f in files:
        vol = load(f)
        for s in a.set:
            apply_set(vol, s)
        if a.json:
            out.append(to_json(vol, opps, a.policy))
            continue
        print_report(vol, opps, a.policy, a.trace)
        if a.compare:
            print_comparison(vol, opps, a.policy)
    if a.json:
        json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
        print()


if __name__ == "__main__":
    main()
