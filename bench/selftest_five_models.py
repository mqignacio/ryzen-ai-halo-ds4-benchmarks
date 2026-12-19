#!/usr/bin/env python3
"""Prove the five-model harness against fixtures, without any model on disk.

Stage 2 of `tasks/20261202-v41flash_and_public_repo.md` changes five scripts. A
change that only compiles is not proven. This script builds a synthetic
`raw.jsonl` and a synthetic `raw_subjective.jsonl` for the five profiles, runs
the real command-line entry points against them, and checks the results the task
file asks for:

  * five model rows, a Regime column, an Engine column, and the `n/a` vision cell
    with its reason
  * no `0/18` for the model that has no ROCm image path
  * a `n/a` cell is not a measurement and the report says so
  * five positions in the packet, five score columns per case, 235 cells in total,
    every model two or three times in every position
  * `unblind_subjective.py --check-only` reads 0/235 on a blank packet and
    235/235 on a filled one
  * `run_subjective.py --verify` passes its own exit checks
  * `check_report.py` passes every objective exit criterion
  * the capability map agrees with `MODEL_SSD` in `scripts/models.sh`, which is
    what the server actually does

The fixtures are deliberately small. They test the harness, not a model.

Usage:
    python3 bench/selftest_five_models.py [--keep]

Exit code 0 means every check passed.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import capabilities as caps          # noqa: E402
import run_subjective as subj        # noqa: E402
import unblind_subjective as unblind  # noqa: E402

PROFILES = caps.PROFILES
# A fifth, synthetic profile with no vision entry, so the n/a path stays tested
# after V4.1 was measured working. `caps.has_vision` is False for any profile the
# map does not hold, and `caps.regime` says "unknown" for it, which is honest for
# a fixture.
FIXTURE_PROFILES = PROFILES + ["fixture-novision"]
TS = "2026-12-02T12:00:00+0800"

CODING_CASES = [f"c{i}" for i in range(1, 9)]
VISION_CASES = [f"v{i}" for i in range(1, 7)]
FREE_TEXT_CASE = "v6"
CONTEXT_CTX = 8192


# ------------------------------------------------------------------- fixtures

ENGINE_FIXTURE = "fixture-engine:build-1"


def row(profile, dimension, case_id, run, **fields):
    """One raw.jsonl row, with the regime the harness must stamp on it."""
    base = {
        "ts": TS,
        "model_profile": profile,
        "regime": caps.regime(profile),
        "engine": ENGINE_FIXTURE,
        "model_id": f"fixture-{FIXTURE_PROFILES.index(profile)}",
        "dimension": dimension,
        "case_id": case_id,
        "run": run,
        "params": {},
        "response_text": "",
        "reasoning_chars": 0,
        "usage": None,
        "latency_s": None,
        "verdict": "ok",
    }
    base.update(fields)
    return base


def objective_rows():
    rows = []
    for i, profile in enumerate(FIXTURE_PROFILES):
        rate = 10.0 + i          # a streamed model is the slowest in the fixture
        rows.append(row(profile, "load", "profile_default", 0,
                        params={"architectural_max": 262144, "advertised_ctx": CONTEXT_CTX,
                                "regime": caps.regime(profile), "vision": caps.has_vision(profile),
                                "load_s": 12.0 + i, "planned_gib": 80.0 + i,
                                "model_ids": [f"fixture-{i}"]},
                        latency_s=12.0 + i))

        # speed: one prefill cell, three thinking-on runs, one thinking-off run
        rows.append(row(profile, "speed", "prefill", 1,
                        params={"prefill_tok_s": 300.0 - 10 * i,
                                "target_prompt_tokens": 4096, "filler_words": 2560},
                        ttft_s=27.0, usage={"prompt_tokens": 4096, "completion_tokens": 1}))
        for run in (1, 2, 3):
            rows.append(row(profile, "speed", "count_1_to_60", run,
                            params={"temperature": 0, "seed": 20261130, "max_tokens": 1200,
                                    "thinking": "on"},
                            response_text=f"one two three {profile} {run}",
                            reasoning_chars=100, decode_tok_s=rate + run * 0.1,
                            ttft_s=1.0, ttft_content_s=2.0, latency_s=20.0,
                            usage={"completion_tokens": 200, "prompt_tokens": 20}))
        rows.append(row(profile, "speed", "count_1_to_60_nothink", 1,
                        params={"thinking": "off"},
                        response_text=f"one two three {profile} nothink",
                        decode_tok_s=rate + 2, ttft_s=0.5, ttft_content_s=0.5,
                        usage={"completion_tokens": 200, "prompt_tokens": 20}))

        # coding: eight tasks, three runs each, a mix of pass and fail
        for c, case in enumerate(CODING_CASES):
            for run in (1, 2, 3):
                passed = (c + run + i) % 3 != 0
                rows.append(row(profile, "coding", case, run,
                                params={"case_file": f"cases/coding/{case}/prompt.md",
                                        "prompt_version": "v1", "max_tokens": 4096,
                                        "thinking": "on"},
                                response_text=f"```python\ndef solve():\n    return {c}{run}\n```",
                                reasoning_chars=50, produced_code=True,
                                code_source="fence", code_chars=40,
                                tests=[{"test": "t1", "pass": passed}],
                                tests_passed=1 if passed else 0, tests_total=1,
                                import_ok=True,
                                verdict="pass" if passed else "fail",
                                **({} if passed else {"fail_reason": "tests failed: t1"})))

        # vision: only for a profile that has a working image path here
        if caps.has_vision(profile):
            for case in VISION_CASES:
                for run in (1, 2, 3):
                    graded = case == FREE_TEXT_CASE
                    rows.append(row(profile, "vision", case, run,
                                    params={"image": f"cases/vision/{case}.png",
                                            "kind": "free_text" if graded else "exact_number",
                                            "control": False, "max_tokens": 1536},
                                    response_text=f"answer {case} {run}",
                                    reasoning_chars=10, verdict="pass",
                                    **({"grader": {"verdict": "pass",
                                                   "reason": "matches the reference trend",
                                                   "raw": "{}"}} if graded else
                                       {"score_detail": "numbers [4] vs expected {4}",
                                        "expected_present": True})))
                    rows.append(row(profile, "vision", case + "_control", run,
                                    params={"image": None, "control": True, "max_tokens": 1536},
                                    response_text="", reasoning_chars=10,
                                    finish_reason="length", verdict="pass",
                                    control_answered_correctly=False))
        else:
            rows.append(row(profile, "capability", "vision", 0,
                            params={"vision": False, "reason": caps.VISION_NA_LONG},
                            verdict="n/a", fail_reason=caps.VISION_NA_LONG))

        # context: one rung that loads and passes, filled past 95%
        for run in (1, 2, 3):
            rows.append(row(profile, "context", f"needle_{CONTEXT_CTX}", run,
                            params={"requested_ctx": CONTEXT_CTX,
                                    "architectural_max": 262144,
                                    "achieved_prompt_tokens": 8000,
                                    "target_prompt_tokens": int(CONTEXT_CTX * 0.97),
                                    "tokens_per_word": 1.6,
                                    "fill_fraction_target": 0.97,
                                    "fill_fraction_min": 0.95,
                                    "needle_code": "123456",
                                    "load_s": 12.0 + i, "planned_gib": 80.0 + i},
                            response_text="123456", ttft_s=30.0 + i,
                            ttft_content_s=35.0 + i, latency_s=36.0 + i,
                            usage={"prompt_tokens": 8000, "completion_tokens": 2},
                            cached_tokens=0, verdict="pass"))
    return rows


def write_objective_fixture(results_dir, rows=None):
    os.makedirs(results_dir, exist_ok=True)
    path = os.path.join(results_dir, "raw.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        for r in (objective_rows() if rows is None else rows):
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    return path


def write_subjective_fixture(results_dir):
    bundle = subj.load_cases()
    os.makedirs(results_dir, exist_ok=True)
    path = os.path.join(results_dir, "raw_subjective.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "warning", "ts": TS,
                            "text": "NOT BLIND. fixture"}) + "\n")
        for i, profile in enumerate(PROFILES):
            f.write(json.dumps({
                "ts": TS, "model_profile": profile, "regime": caps.regime(profile),
                "model_id": f"fixture-{i}", "dimension": "load", "case_id": "load",
                "run": 0, "params": {"advertised_ctx": CONTEXT_CTX},
                "response_text": "", "reasoning_chars": 0, "usage": None,
                "latency_s": 12.0, "finish_reason": None, "verdict": "ok"}) + "\n")
            for case in bundle["cases"]:
                f.write(json.dumps({
                    "ts": TS, "model_profile": profile, "regime": caps.regime(profile),
                    "model_id": f"fixture-{i}", "dimension": "subjective",
                    "case_id": case["id"], "run": 1, "attempt": 1,
                    "params": {"max_tokens": case["max_tokens"], "temperature": 0,
                               "seed": 20261201, "thinking": "on"},
                    "response_text": (f"A short answer to {case['id']} from writer {i}. "
                                      "It states one point and stops."),
                    "reasoning_chars": 20, "usage": None, "latency_s": 30.0 + i,
                    "finish_reason": "stop", "verdict": "ok"}) + "\n")
    return path


def fill_packet(packet_path, value=5):
    """Put `value` in every empty score cell of the packet. Returns the count."""
    with open(packet_path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    filled = 0
    for n, line in enumerate(lines):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != len(subj.POSITIONS) + 1:
            continue
        if cells[0].lower() in ("criterion", "measure"):
            continue
        if any(cells[1:]):
            continue
        lines[n] = "| " + cells[0] + " | " + " | ".join([str(value)] * len(subj.POSITIONS)) + " |"
        filled += len(subj.POSITIONS)
    with open(packet_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return filled


# --------------------------------------------------------------------- checks

def run(cmd, **kwargs):
    return subprocess.run(cmd, cwd=REPO_DIR, capture_output=True, text=True, **kwargs)


def models_sh_streaming():
    """What `scripts/models.sh` says the server does, per profile."""
    script = ("source scripts/models.sh && for p in " + " ".join(PROFILES) +
              "; do load_model_profile \"$p\" && echo \"$p=$MODEL_SSD\"; done")
    res = run(["bash", "-c", script])
    if res.returncode != 0:
        raise SystemExit(f"cannot read scripts/models.sh: {res.stderr[-400:]}")
    out = {}
    for line in res.stdout.strip().split("\n"):
        profile, value = line.split("=", 1)
        out[profile] = value.strip() == "1"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="store_true", help="keep the fixture directory")
    args = ap.parse_args()

    fails = []

    def ok(name, cond, detail=""):
        print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
        if not cond:
            fails.append(name)

    # 0 the capability map matches what the server is told to do
    streaming = models_sh_streaming()
    mismatch = [p for p in PROFILES if streaming[p] != caps.CAPS[p]["streaming"]]
    ok("capability map agrees with MODEL_SSD in scripts/models.sh", not mismatch,
       json.dumps({p: {"map": caps.CAPS[p]["streaming"], "models.sh": streaming[p]}
                   for p in PROFILES}))
    ok("the streamed profile is ds41f-q2 and only that one",
       [p for p in PROFILES if caps.regime(p) == "streaming"] == ["ds41f-q2"],
       json.dumps({p: caps.regime(p) for p in PROFILES}))

    tmp = tempfile.mkdtemp(prefix="five-model-selftest-")
    try:
        obj_dir = os.path.join(tmp, "objective")
        sub_dir = os.path.join(tmp, "subjective")
        write_objective_fixture(obj_dir)
        write_subjective_fixture(sub_dir)

        # 1 the objective report
        res = run([sys.executable, "bench/report_objective.py",
                   "--results-dir", obj_dir])
        ok("report_objective.py runs on a five-model fixture", res.returncode == 0,
           (res.stderr or res.stdout)[-400:])
        report_path = os.path.join(obj_dir, "objective.md")
        report = open(report_path, encoding="utf-8").read() if os.path.exists(report_path) else ""

        summary = report.split("## Summary")[1].split("##")[0] if "## Summary" in report else ""
        model_rows = [ln for ln in summary.split("\n") if ln.startswith("| ")
                      and not ln.startswith("| Model") and "---" not in ln]
        ok("summary table has one row per model", len(model_rows) == len(FIXTURE_PROFILES),
           f"{len(model_rows)} rows, expected {len(FIXTURE_PROFILES)}")
        ok("summary table has a Regime column", "| Model | Regime |" in summary,
           summary.split("\n")[0][:120] if summary else "no summary")
        ok("summary table has an Engine column naming the build",
           "| Model | Regime | Engine |" in summary and "build-1" in summary,
           summary.split("\n")[0][:140] if summary else "no summary")
        ok("the report states which engine produced the rows", "**Engine.**" in report,
           "engine note present" if "**Engine.**" in report else "engine note missing")
        ok("the streamed model is labelled streaming in its row",
           any("streaming" in ln for ln in model_rows),
           [ln[:60] for ln in model_rows if "streaming" in ln][:1])
        ok("resident models are labelled resident",
           sum(1 for ln in model_rows if "| resident |" in ln)
           == sum(1 for p in FIXTURE_PROFILES if caps.regime(p) == "resident"),
           f"{sum(1 for ln in model_rows if '| resident |' in ln)} resident rows")
        ok("the no-vision model's cell reads n/a with a reason",
           caps.VISION_NA in report, caps.VISION_NA)
        na_lines = [ln for ln in report.split("\n") if caps.VISION_NA in ln]
        na_as_cell = []
        for ln in na_lines:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if caps.VISION_NA in cells:
                na_as_cell.append(cells)
        ok("the n/a text is a whole table cell, not spliced into a number",
           len(na_as_cell) >= 2, f"{len(na_lines)} line(s), {len(na_as_cell)} as a whole cell")
        ok("the no-vision model's summary cell is n/a, not a pass count",
           any(cells[-1] == caps.VISION_NA for cells in na_as_cell),
           [cells[-1] for cells in na_as_cell][:3])
        ok("no 0/18 is ever presented as a vision result",
           not any(cells[-1] == "0/18" for cells in na_as_cell), "none")
        ok("the report says a streamed number is not a resident number",
           "not the same measurement" in report, "regime note present")
        ok("the report carries the no-vision reason as prose", caps.VISION_NA_LONG[:40] in report,
           "long reason present")
        ok("no unfilled template placeholder", "{{" not in report, "template markers absent")

        # 2 the objective exit criteria
        res = run([sys.executable, "bench/check_report.py", "--results-dir", obj_dir])
        ok("check_report.py passes every exit criterion on the fixture",
           res.returncode == 0, (res.stdout or res.stderr).strip().split("\n")[-1])

        # 2b the checker must go red when a requirement is broken, or it is not
        # testing anything. Remove the vision controls and the regime field, and
        # strip the engine from one row only: a run that records the engine on
        # nine rows must not be allowed to leave the tenth blank.
        broken = [dict(r) for r in objective_rows()
                  if not str(r.get("case_id")).endswith("_control")]
        for r in broken:
            r.pop("regime", None)
        for r in broken:
            if r.get("dimension") == "coding" and r.get("run") == 1:
                r.pop("engine", None)
                break
        bad_dir = os.path.join(tmp, "objective-broken")
        write_objective_fixture(bad_dir, broken)
        res = run([sys.executable, "bench/report_objective.py", "--results-dir", bad_dir])
        res = run([sys.executable, "bench/check_report.py", "--results-dir", bad_dir])
        failed_names = [ln for ln in (res.stdout or "").split("\n") if ln.startswith("FAIL")]
        ok("check_report.py goes red when the controls, the regime or one engine is missing",
           res.returncode != 0
           and any("control" in ln for ln in failed_names)
           and any("regime" in ln for ln in failed_names)
           and any("engine" in ln for ln in failed_names),
           f"exit {res.returncode}, {len(failed_names)} failing check(s): "
           + "; ".join(ln[6:70] for ln in failed_names))

        # 3 the subjective packet: five positions, 235 cells
        res = run([sys.executable, "bench/run_subjective.py", "--results-dir", sub_dir,
                   "--packet-only"])
        ok("run_subjective.py --packet-only builds a five-model packet", res.returncode == 0,
           (res.stderr or res.stdout)[-400:])
        packet_path = os.path.join(sub_dir, "subjective_packet.md")
        packet = open(packet_path, encoding="utf-8").read()
        key = json.load(open(os.path.join(sub_dir, "subjective_key.json"), encoding="utf-8"))
        bundle = subj.load_cases()
        per_case = [sum(1 for pos in subj.POSITIONS
                        if subj._answer_block(packet, c["id"], pos))
                    for c in bundle["cases"]]
        ok("every case carries one answer per position",
           all(n == len(subj.POSITIONS) for n in per_case), json.dumps(per_case))
        header = "| Criterion | " + " | ".join(subj.POSITIONS) + " |"
        ok(f"score table header has {len(subj.POSITIONS)} columns",
           header in packet, "header found" if header in packet else "header missing")
        ok(f"packet says {len(subj.POSITIONS)} answers", f"{len(subj.POSITIONS)} answers" in packet)
        ok("packet names no model", not re.search(
            r"deepseek|qwen|glm|ds41f|v4\.1|fixture-\d", packet, re.I))
        positions = key["positions"]
        ok("every model appears in every position at least twice",
           all(min(sum(1 for cid in positions if positions[cid][pos]["profile"] == p)
                   for pos in subj.POSITIONS) >= subj.MIN_PER_POSITION
               for p in PROFILES),
           json.dumps(key["position_counts"]))
        # recomputed from the cases, never typed: 11 cases, 2 of them not human
        # scored, each worth its dimension's criteria count, times the positions.
        crit_of = {d["id"]: d["criteria"] for d in bundle["dimensions"]}
        per_model = sum(len(crit_of[c["dimension"]]) for c in bundle["cases"]
                        if c.get("human_scored"))
        expected_cells = per_model * len(PROFILES)
        ok(f"the packet asks for {expected_cells} score cells",
           unblind.total_score_cells(bundle) == expected_cells,
           str(unblind.total_score_cells(bundle)))

        # 4 blank packet is refused, filled packet is accepted
        res = run([sys.executable, "bench/unblind_subjective.py", "--results-dir", sub_dir,
                   "--check-only"])
        ok(f"a blank packet reports 0/{expected_cells} and is refused",
           f"0/{expected_cells}" in res.stdout and res.returncode == 2,
           res.stdout.strip().split("\n")[0])
        filled = fill_packet(packet_path)
        ok("filling the packet fills every cell", filled == expected_cells,
           f"{filled} cells filled")
        res = run([sys.executable, "bench/unblind_subjective.py", "--results-dir", sub_dir,
                   "--check-only"])
        ok(f"a filled packet reports {expected_cells}/{expected_cells} and is accepted",
           f"{expected_cells}/{expected_cells}" in res.stdout and res.returncode == 0,
           res.stdout.strip().split("\n")[0])

        # 5 the subjective exit checks
        res = run([sys.executable, "bench/run_subjective.py", "--results-dir", sub_dir,
                   "--verify"])
        ok("run_subjective.py --verify passes every check", res.returncode == 0,
           res.stdout.strip().split("\n")[-1])
        ok(f"verify checks the {len(subj.POSITIONS)}-position balance",
           "at least 2 times" in res.stdout, "balance check names the new minimum")

        # 6 the un-blinded report renders five models
        res = run([sys.executable, "bench/unblind_subjective.py", "--results-dir", sub_dir,
                   "--confirm-scores-complete"])
        ok(f"unblind_subjective.py un-blinds a {len(PROFILES)}-model packet", res.returncode == 0,
           (res.stderr or "")[-300:])
        for p in PROFILES:
            ok(f"the report names {p}", unblind.DISPLAY[p] in res.stdout, unblind.DISPLAY[p])
    finally:
        if args.keep:
            print(f"\nfixtures kept in {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)

    print("")
    print("ALL PASS" if not fails else f"{len(fails)} FAILED")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())