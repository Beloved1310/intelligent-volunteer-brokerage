#!/usr/bin/env python3
"""Replay every scenario in data/scenarios.json and check its stated expectations (NFR14).

    python evaluate.py           # summary table
    python evaluate.py -v        # every claim
    python evaluate.py --json    # machine-readable

Exit status is 0 only if every claim holds, so this can run in CI.
"""
import argparse
import json
import sys

from brokerage.evaluation import evaluate_all


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    report = evaluate_all()
    if a.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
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
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
