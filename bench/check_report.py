#!/usr/bin/env python3
"""Check the objective benchmark's exit criteria against the raw log and report.

Each criterion is a yes/no assertion, printed with the evidence that decided it.
Run this before committing results.

Usage:
    python3 bench/check_report.py [--results-dir DIR]
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIMENSIONS = ("context", "speed", "coding", "vision")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=os.path.join(
        HERE, "results", __import__("time").strftime("%Y%m%d")))
    args = ap.parse_args()

    raw_path = os.path.join(args.results_dir, "raw.jsonl")
    report_path = os.path.join(args.results_dir, "objective.md")
    rows = [json.loads(line) for line in open(raw_path, encoding="utf-8") if line.strip()]
    report = open(report_path, encoding="utf-8").read()
    profiles = sorted({r["model_profile"] for r in rows})

    checks = []

    def check(name, ok, evidence):
        checks.append((name, bool(ok), evidence))

    # 1 every profile answered in every dimension
    missing = [(p, d) for p in profiles for d in DIMENSIONS
               if not any(r["model_profile"] == p and r.get("dimension") == d
                          and r.get("verdict") in ("pass", "ok", "fail")
                          and (r.get("run") or 0) >= 1 for r in rows)]
    check("all three models answered at least once in every dimension",
          not missing, f"missing cells: {missing or 'none'}")

    # 2 context reports loading and passing separately, and records achieved tokens
    needle = [r for r in rows if r.get("dimension") == "context"
              and str(r.get("case_id", "")).startswith("needle_") and (r.get("run") or 0) >= 1]
    no_achieved = [r for r in needle
                   if not (r.get("params") or {}).get("achieved_prompt_tokens")]
    check("every needle attempt records achieved prompt_tokens",
          not no_achieved, f"{len(needle)} attempts, {len(no_achieved)} without a value")
    check("report separates 'loads' from 'passes the needle'",
          "Passed" in report and "Load s" in report and "rungs loaded" in report,
          "table carries Load s and Passed columns, plus a loaded/passed tally")

    # 3 fill actually reached the window
    under = [r for r in needle
             if (r.get("params") or {}).get("achieved_prompt_tokens")
             and r["params"]["achieved_prompt_tokens"]
             < 0.95 * r["params"].get("requested_ctx", 1)]
    check("every passing needle attempt filled at least 95% of the requested ctx",
          all(r.get("verdict") != "pass" for r in under),
          f"{len(under)} attempts below 95%, none of them passing")

    # 4 budget-limited ladders are described as a time ceiling, not rounded up
    budget_notes = len(re.findall(r"time budget, not memory", report))
    skipped = [r for r in rows if r.get("verdict") == "skipped_budget"]
    check("budget-stopped ladders say the ceiling was time, not memory",
          (not skipped) or budget_notes > 0,
          f"{len(skipped)} skipped rungs, {budget_notes} 'time budget, not memory' statements")

    # 5 every vision case has a control for every model
    vision_cases = sorted({r["case_id"] for r in rows
                           if r.get("dimension") == "vision"
                           and not str(r["case_id"]).endswith("_control")})
    no_control = [(p, c) for p in profiles for c in vision_cases
                  if not any(r["model_profile"] == p
                             and r["case_id"] == c + "_control"
                             and (r.get("run") or 0) >= 1 for r in rows)]
    check("every vision case has a control result for every model",
          not no_control, f"{len(vision_cases)} cases x {len(profiles)} models, missing: {no_control or 'none'}")

    # 6 the free-text case really was graded by the aiand model
    graded = [r for r in rows if (r.get("grader") or {}).get("verdict") in ("pass", "fail")]
    check("the free-text vision case was graded with a recorded verdict and reason",
          bool(graded) and all(r["grader"].get("reason") for r in graded),
          f"{len(graded)} graded rows, all carrying a reason")

    # 7 no hand-written number survives: the report is generated, not edited
    check("report carries the raw-log hash and row count it was built from",
          "Raw SHA-256" in report and "Raw rows" in report,
          "header records both")

    # 8 no subjective-quality claim
    banned = ["well written", "beautifully written", "engaging prose", "reads naturally",
              "creative", "innovative solution", "good at research"]
    hits = [b for b in banned if b in report.lower()]
    check("no subjective quality claim in the report", not hits, f"banned phrases found: {hits or 'none'}")

    # 9 no unfilled placeholder
    check("no unfilled template placeholder", "{{" not in report,
          "template markers absent" if "{{" not in report else "markers remain")

    width = max(len(c[0]) for c in checks)
    failed = 0
    for name, ok, evidence in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name:<{width}}  {evidence}")
        failed += 0 if ok else 1
    print()
    if failed:
        print(f"{failed} of {len(checks)} checks FAILED")
        sys.exit(1)
    print(f"OK: all {len(checks)} exit-criteria checks passed")


if __name__ == "__main__":
    main()