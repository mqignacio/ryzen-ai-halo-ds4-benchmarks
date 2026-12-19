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

sys.path.insert(0, HERE)
import capabilities as caps  # noqa: E402


def summary_rows(report):
    """The summary table as lists of cells, header excluded."""
    lines = report.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("| Model |") and "Vision pass rate" in line:
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append([c.strip() for c in row.strip().strip("|").split("|")])
            return rows
    return []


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
    # A results directory may hold only some dimensions, for example the speed
    # sweep that the four published models were re-measured with on a newer
    # engine. Coverage is checked for the dimensions this directory ran; an
    # absent dimension is out of scope here, never a silent zero.
    ran = {r.get("dimension") for r in rows}
    dims = tuple(d for d in DIMENSIONS if d in ran)

    checks = []

    def check(name, ok, evidence):
        checks.append((name, bool(ok), evidence))

    # 1 a profile that ran a dimension must have run all of its cases. A
    # directory may legitimately hold speed for every model and the full
    # objective only for one (that is how a single model is added to a table),
    # so the requirement is internal completeness, not blanket coverage: no
    # profile may be half-measured inside a dimension it entered. A profile with
    # no image path never enters vision, so it cannot be half-measured there.
    # `context` is exempt: a ladder stops at each model's own ceiling, so the
    # rungs differ per model by design. Its own checks below cover it.
    partial = []
    for d in [d for d in dims if d != "context"]:
        cases_of = {}
        for r in rows:
            if r.get("dimension") != d or (r.get("run") or 0) < 1:
                continue
            if r.get("verdict") not in ("pass", "ok", "fail"):
                continue
            cases_of.setdefault(r["model_profile"], set()).add(r.get("case_id"))
        everything = set().union(*cases_of.values()) if cases_of else set()
        for p, got in cases_of.items():
            gone = sorted(everything - got)
            if gone:
                partial.append(f"{p}/{d} missing {gone}")
    fixed = [d for d in dims if d != "context"]
    check(f"every model that ran a case-set dimension of this directory "
          f"({', '.join(fixed)}) ran all of its cases",
          not partial, f"{len(partial)} partial: {'; '.join(partial)}" if partial else "complete")

    # 1b a profile with no vision must say n/a with a reason in its summary
    # vision cell, never a pass count. The check reads the cell, not the line:
    # the same summary row carries legitimate counts in its other columns.
    no_vision = [p for p in profiles if not caps.has_vision(p)]
    if no_vision:
        last_cells = [(cells[0], cells[-1]) for cells in summary_rows(report)]
        na_cells = [c for c in last_cells if c[1] == caps.VISION_NA]
        zero = [c for c in last_cells if c[1] == "0/18"]
        check("a model with no vision path reads n/a with a reason, never a pass count",
              len(na_cells) == len(no_vision) and not zero,
              f"{len(no_vision)} no-vision model(s), {len(na_cells)} n/a cell(s), "
              f"'0/18' cells: {len(zero)}")

    # 1c every row records the regime it was measured under
    no_regime = [r for r in rows if (r.get("run") or 0) >= 1
                 and r.get("dimension") in ("speed", "coding", "vision", "context")
                 and not r.get("regime")]
    check("every measured row records its regime (resident or streaming)",
          not no_regime, f"{len(rows)} rows, {len(no_regime)} without a regime")
    check("the report states that a streamed number and a resident number differ",
          "not the same measurement" in report,
          "regime note present" if "not the same measurement" in report else "regime note missing")

    # 1d every measured row records the engine image that produced it, and the
    # summary table names it. Without this a speed row cannot be attributed to a
    # build, and a self-built engine would be indistinguishable from a shipped one.
    no_engine = [r for r in rows if (r.get("run") or 0) >= 1
                  and r.get("dimension") in ("speed", "coding", "vision", "context")
                  and not r.get("engine") and r.get("verdict") != "skipped_budget"]
    # A run that predates the field cannot record it. That is tolerated only when
    # *no* measured row has one, and only when the report says so; a run that
    # records the engine on some rows must record it on all of them.
    measured = [r for r in rows if (r.get("run") or 0) >= 1
                and r.get("dimension") in ("speed", "coding", "vision", "context")
                and r.get("verdict") != "skipped_budget"]
    acknowledged = (not any(r.get("engine") for r in measured)) and "not recorded" in report
    check("every measured row records its engine image, or the report says it cannot",
          not no_engine or acknowledged,
          f"{len(rows)} rows, {len(no_engine)} without an engine, "
          f"report acknowledges: {acknowledged}")
    check("the summary table carries an Engine column and the report names the engine",
          "| Model | Regime | Engine |" in report and "**Engine.**" in report,
          "Engine column and engine note present"
          if "| Model | Regime | Engine |" in report and "**Engine.**" in report
          else "Engine column or engine note missing")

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
    ran_vision = {r["model_profile"] for r in rows if r.get("dimension") == "vision"}
    no_control = [(p, c) for p in profiles if caps.has_vision(p) and p in ran_vision
                  for c in vision_cases
                  if not any(r["model_profile"] == p
                             and r["case_id"] == c + "_control"
                             and (r.get("run") or 0) >= 1 for r in rows)]
    check("every vision case has a control result for every model with vision",
          not no_control, f"{len(vision_cases)} cases x "
                          f"{sum(1 for p in profiles if caps.has_vision(p))} models, "
                          f"missing: {no_control or 'none'}")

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