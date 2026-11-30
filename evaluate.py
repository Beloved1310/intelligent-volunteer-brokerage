#!/usr/bin/env python3
"""Check designed behaviours and scenario claims. This does not measure real-world accuracy.

Use -v for details or --json for machine-readable output; failures return a non-zero status.
"""
import argparse
import json
import sys

from brokerage.claims import evaluate_all
from brokerage.evaluation import run_tests


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    report = evaluate_all()
    panel = run_tests()
    if a.json:
        print(json.dumps({"scenarios": report, "evaluation_panel": panel}, indent=2,
                         ensure_ascii=False))
    else:
        print("EVALUATION PANEL: designed-behaviour tests")
        print(panel["disclaimer"] + "\n")
        for t in panel["tests"]:
            print(f"{t['result']}  Test {t['number']}: {t['title']}")
            if a.verbose or t["result"] == "FAIL":
                print(f"        input:    {t['input']['volunteer']}")
                print(f"        expected: {t['expected']}")
                for line in t["actual"]:
                    print(f"        actual:   {line}")
                print(f"        reason:   {t['reason']}")
        print(f"\n{panel['passed']}/{panel['total']} tests pass.\n")
        print("SCENARIO CLAIMS")
        for s in report["scenarios"]:
            n = sum(len(st["claims"]) for st in s["steps"])
            ok = sum(c["ok"] for st in s["steps"] for c in st["claims"])
            print(f"{'PASS' if s['ok'] else 'FAIL'}  {s['demonstrates']:40} {ok}/{n}  {s['title']}")
            if a.verbose or not s["ok"]:
                for st in s["steps"]:
                    for c in st["claims"]:
                        mark = "ok " if c["ok"] else "XX "
                        print(f"        {mark} step {st['step']}: {c['claim']}"
                              + ("" if c["ok"] else f"  (got {c['actual']})"))
        print(f"\n{report['claims_passed']}/{report['claims_total']} claims hold.")
    sys.exit(0 if report["ok"] and panel["ok"] else 1)


if __name__ == "__main__":
    main()
