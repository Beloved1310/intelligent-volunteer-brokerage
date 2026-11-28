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

from brokerage import run_scenario
from brokerage.knowledge import label

SCENARIOS = Path(__file__).parent / "data" / "scenarios.json"


def show_profile(p):
    print("  Interpretation:")
    for k, f in p.requirements.items():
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
    print(f"\nSTEP {step.number}: {step.label()}")
    r = step.result
    show_profile(r.needs)
    print(f"  Recommended ({r.policy}):")
    if not r.recommendations:
        print("    None. Nothing is both relevant and free of a failed hard check.")
    for rec in r.recommendations:
        e, x, b = rec.evaluation, rec.explanation, rec.brief
        print(f"    {rec.rank}. {e.opportunity.title}  [{x.match_label} · {x.confirmation}]")
        print(f"       relevance {e.relevance.level} ({b.score_explained}) · "
              f"feasibility {e.feasibility.status}")
        print(f"       {x.headline}")
        print(f"       coordinator: {b.verdict}")
        for line in b.actions:
            print(f"         - {line}")
        for line in b.assumptions:
            print(f"         assumption: {line}")
        print(f"       {b.rank_reason}")
    for e in r.excluded:
        print(f"    x {e.opportunity.title} (relevant, {e.relevance.level}): "
              + " ".join(c.detail for c in e.failures))
    if step.changes:
        ch = step.changes
        print(f"  What changed: fields {list(ch['fields_changed'])}"
              f"{'; policy ' + str(ch['policy']) if ch['policy'] else ''}")
        print(f"    entered {ch['recommendations']['entered']}, left {ch['recommendations']['left']}")
        for x in ch["roles"]:
            print(f"    {x['title']}: {x['match_level']['before']} #{x['rank']['before']} -> "
                  f"{x['match_level']['after']} #{x['rank']['after']}  (because {', '.join(x['caused_by'])})")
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
