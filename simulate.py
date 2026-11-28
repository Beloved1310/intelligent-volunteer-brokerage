#!/usr/bin/env python3
"""Developer harness: replay a scripted journey through the brokerage pipeline.

The interface is app.py (a local web page). This prints the same output in the
terminal, which is handy for checking the pipeline without a browser.

    python simulate.py                    # list scenarios
    python simulate.py case_a_to_b        # replay one
    python simulate.py case_a_to_b --json # the JSON an interface would consume
"""
import argparse
import json
from pathlib import Path

from brokerage import present, run_scenario
from brokerage.knowledge import label

SCENARIOS = Path(__file__).parent / "data" / "scenarios.json"


def show_profile(p):
    print("  Interpretation:")
    for k, f in p.facts.items():
        ev = f"  <- \"{f.evidence[0].quote}\"" if f.evidence else ""
        print(f"    {k:20} {str(f.value):34} {f.source}{' (carried)' if f.carried else ''}{ev}")
    for k, f in p.credentials.items():
        print(f"    {'credential.' + k:20} {f.value:34} {f.source}  {f.note}")
    for k, pr in p.preferences.items():
        print(f"    {'prefers':20} {label(k) + f' (weight {pr.weight:g})':34} "
              f"<- \"{pr.evidence[0].quote}\" {pr.note}")
    for k, pr in p.avoid.items():
        print(f"    {'rules out':20} {label(k):34} <- \"{pr.evidence[0].quote}\"")
    if p.unused:
        print(f"    not understood: {p.unused}")


def show_step(step):
    print(f"\nSTEP {step.number}: {step.action} {step.detail}")
    out = present(step.result)
    show_profile(step.result.profile)
    print(f"  Recommended ({out['policy']}):")
    if not out["recommended"]:
        print("    None. Nothing is relevant and free of a failed hard check.")
    for r in out["recommended"]:
        c = r["coordinator"]
        print(f"    {r['rank']}. {r['volunteer']['title']}  [{r['status']} · {c['category']} · "
              f"fit {c['fit_score']:.2f}]")
        print(f"       {r['headline']}")
        print(f"       coordinator: {c['verdict']}")
        for line in c["actions_before_referral"]:
            print(f"         - {line}")
        for line in c["assumptions"]:
            print(f"         assumption: {line}")
        print(f"       {c['rank_reason']}")
    for e in out["excluded"]:
        print(f"    x {e['title']}: {e['reason']}")
    if step.changes:
        ch = step.changes
        print(f"  What changed: fields {list(ch['fields_changed'])}"
              f"{'; policy ' + str(ch['policy']) if ch['policy'] else ''}")
        print(f"    entered {ch['recommendations']['entered']}, left {ch['recommendations']['left']}")
        for r in ch["roles"]:
            print(f"    {r['title']}: {r['category']['before']} #{r['rank']['before']} -> "
                  f"{r['category']['after']} #{r['rank']['after']}  (because {', '.join(r['caused_by'])})")
    print("  Keyword search vs brokerage:")
    for f in step.baseline["findings"]:
        print(f"    - {f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("scenario", nargs="?")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    scenarios = {s["id"]: s for s in json.loads(SCENARIOS.read_text())["scenarios"]}
    if not a.scenario:
        for s in scenarios.values():
            print(f"{s['id']:20} {s['title']}")
        return
    session = run_scenario(scenarios[a.scenario])
    if a.json:
        print(json.dumps(session.to_dict(), indent=2, ensure_ascii=False))
        return
    print(scenarios[a.scenario]["title"])
    for step in session.steps:
        show_step(step)


if __name__ == "__main__":
    main()
