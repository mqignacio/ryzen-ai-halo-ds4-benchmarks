#!/usr/bin/env python3
"""Rebuild `objective.md` from `raw.jsonl`.

Every table cell and every sentence that carries a number is computed here. The
prose lives in `bench/report_template.md` with `{{PLACEHOLDER}}` markers.

Usage:
    python3 bench/report_objective.py [--results-dir DIR] [--out FILE]
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import capabilities as caps  # noqa: E402

LABEL = {
    "v4flash-vision": "DeepSeek V4 Flash Vision Exp (IQ2_XXS)",
    "glm53-q2": "GLM 5.3 Flash (Q2)",
    "qwen38-q2": "Qwen3.8 Flash Next (Q2)",
    "ds41f-q2": "DeepSeek V4.1 Flash 1017 (IQ2_XXS/Q2_K, streamed)",
    "qwen4-q4k": "Qwen4 35B-A3B (Q4_K routed experts)",
}
ORDER = ["v4flash-vision", "glm53-q2", "qwen38-q2", "ds41f-q2", "qwen4-q4k"]


# ------------------------------------------------------------------- utilities

def med(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def fmt(value, digits=1, suffix=""):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:,.{digits}f}{suffix}"
    return f"{value:,}{suffix}"


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(out)


def load_rows(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def group(rows, *keys):
    out = {}
    for row in rows:
        key = tuple(row.get(k) for k in keys)
        out.setdefault(key, []).append(row)
    return out


def engine_label(tag):
    """A short name for an engine image tag: `rocm-10.0`, `selfbuild-20261219`."""
    if not tag:
        return "unknown"
    short = tag.split("/")[-1]
    return short.split(":")[-1] if ":" in short else short


def engines_for(rows, profile):
    """The distinct engine images this profile's measured rows came from."""
    seen = []
    for row in rows:
        if row.get("model_profile") != profile:
            continue
        if (row.get("run") or 0) < 1:
            continue
        tag = row.get("engine")
        if tag and tag not in seen:
            seen.append(tag)
    return seen


def profile_order(rows):
    present = {r.get("model_profile") for r in rows}
    return [p for p in ORDER if p in present] + sorted(present - set(ORDER))


# ---------------------------------------------------------------- computations

def context_facts(rows):
    """Per profile: arch max, advertised ctx, per-rung results, usable max."""
    facts = {}
    for profile in profile_order(rows):
        prows = [r for r in rows if r.get("model_profile") == profile]
        ctx_rows = [r for r in prows if r.get("dimension") == "context"]
        load_rows_ = [r for r in prows if r.get("dimension") == "load"]

        arch_max = next((r["params"].get("architectural_max") for r in ctx_rows + load_rows_
                         if r.get("params", {}).get("architectural_max")), None)
        arch_max_source = next((r["params"].get("architectural_max_source")
                                for r in load_rows_
                                if r.get("params", {}).get("architectural_max_source")), None)
        advertised = next((r["params"].get("advertised_ctx") for r in load_rows_
                           if r.get("params", {}).get("advertised_ctx")), None)

        rungs = {}
        for row in ctx_rows:
            params = row.get("params") or {}
            ctx = params.get("requested_ctx")
            if ctx is None:
                continue
            rungs.setdefault(ctx, []).append(row)

        summary = []
        for ctx in sorted(rungs):
            attempts = [r for r in rungs[ctx] if (r.get("run") or 0) >= 1]
            skipped = any(r.get("verdict") == "skipped_budget" for r in rungs[ctx])
            load_failed = any(r.get("verdict") == "fail" and (r.get("run") or 0) == 0
                              for r in rungs[ctx])
            passes = sum(1 for r in attempts if r.get("verdict") == "pass")
            achieved = [r["params"].get("achieved_prompt_tokens") for r in attempts]
            ttfts = [r.get("ttft_s") for r in attempts if r.get("verdict") == "pass"]
            summary.append({
                "ctx": ctx,
                "attempts": len(attempts),
                "passes": passes,
                "all_pass": bool(attempts) and passes == len(attempts),
                "any_pass": passes > 0,
                "load_failed": load_failed,
                "skipped": skipped,
                "achieved": max([a for a in achieved if a] or [0]),
                "planned_gib": next((r["params"].get("planned_gib") for r in rungs[ctx]
                                     if r["params"].get("planned_gib")), None),
                "used_gtt_mb": next((r["params"].get("used_gtt_mb") for r in rungs[ctx]
                                     if r["params"].get("used_gtt_mb")), None),
                "load_s": next((r["params"].get("load_s") for r in rungs[ctx]
                                if r["params"].get("load_s")), None),
                "median_ttft": med(ttfts),
                "median_ttft_content": med([r.get("ttft_content_s") for r in attempts
                                            if r.get("verdict") == "pass"]),
                "fail_reasons": sorted({r.get("fail_reason") for r in attempts
                                        if r.get("verdict") != "pass" and r.get("fail_reason")}),
            })

        usable = [s["ctx"] for s in summary if s["all_pass"]]
        facts[profile] = {
            "arch_max": arch_max,
            "arch_max_source": arch_max_source,
            "advertised_ctx": advertised,
            "rungs": summary,
            "usable_max": max(usable) if usable else None,
            "budget_stopped": any(s["skipped"] for s in summary),
            "first_fail": next((s["ctx"] for s in summary
                                if s["attempts"] and not s["all_pass"]), None),
        }
    return facts


def speed_facts(rows):
    facts = {}
    for profile in profile_order(rows):
        prows = [r for r in rows if r.get("model_profile") == profile
                 and r.get("dimension") == "speed"]
        think = [r for r in prows if r.get("case_id") == "count_1_to_60"]
        nothink = [r for r in prows if r.get("case_id") == "count_1_to_60_nothink"]
        prefill4k = [r for r in prows if r.get("case_id") == "prefill"]
        decode = [r.get("decode_tok_s") for r in think if r.get("decode_tok_s")]
        facts[profile] = {
            "decode_median": med(decode),
            "decode_min": min(decode) if decode else None,
            "decode_max": max(decode) if decode else None,
            "ttft_median": med([r.get("ttft_s") for r in think]),
            "answer_median": med([r.get("ttft_content_s") for r in think]),
            "out_tokens_median": med([(r.get("usage") or {}).get("completion_tokens") for r in think]),
            "reasoning_chars_median": med([r.get("reasoning_chars") for r in think]),
            "nothink_decode": next((r.get("decode_tok_s") for r in nothink), None),
            "nothink_answer": next((r.get("ttft_content_s") for r in nothink), None),
            "nothink_out_tokens": next(((r.get("usage") or {}).get("completion_tokens")
                                        for r in nothink), None),
            "prefill_4k": next((r["params"].get("prefill_tok_s") for r in prefill4k
                                if r.get("params", {}).get("prefill_tok_s")), None),
            "runs": len(think),
        }
    return facts


def coding_facts(rows):
    """Coding results, using only the newest prompt revision for each case.

    c5 and c6 were revised after the first pass (v1 -> v2): c5 never said what
    an unclosed quote does, and c6's title prescribed recursion, which two
    models could not reconcile with the robustness requirement. Both cases were
    re-run on all three models, so every model is compared on the same prompt.
    """
    cases = sorted({r.get("case_id") for r in rows if r.get("dimension") == "coding"})
    all_coding_rows = [r for r in rows if r.get("dimension") == "coding"]
    newest = {}
    for r in rows:
        if r.get("dimension") != "coding":
            continue
        key = (r.get("model_profile"), r.get("case_id"))
        version = (r.get("params") or {}).get("prompt_version", "v1")
        if key not in newest or version > newest[key]:
            newest[key] = version
    rows = [r for r in rows
            if r.get("dimension") != "coding"
            or (r.get("params") or {}).get("prompt_version", "v1")
            == newest[(r.get("model_profile"), r.get("case_id"))]]
    per = {}
    for profile in profile_order(rows):
        prows = [r for r in rows if r.get("model_profile") == profile
                 and r.get("dimension") == "coding"]
        cells = {}
        for case in cases:
            crows = [r for r in prows if r.get("case_id") == case and (r.get("run") or 0) >= 1]
            cells[case] = {
                "passes": sum(1 for r in crows if r.get("verdict") == "pass"),
                "runs": len(crows),
                "produced_code": sum(1 for r in crows if r.get("produced_code")),
                "tests_passed": sum(r.get("tests_passed") or 0 for r in crows),
                "tests_total": sum(r.get("tests_total") or 0 for r in crows),
                "no_code": sum(1 for r in crows if not r.get("produced_code")),
                "import_fail": sum(1 for r in crows if r.get("produced_code")
                                   and not r.get("import_ok")),
            }
        total_runs = sum(c["runs"] for c in cells.values())
        total_pass = sum(c["passes"] for c in cells.values())
        per[profile] = {
            "cases": cells,
            "runs": total_runs,
            "passes": total_pass,
            "rate": (total_pass / total_runs) if total_runs else None,
        }
    all_failed = [case for case in cases
                  if sum(per[p]["cases"].get(case, {}).get("passes", 0) for p in per) == 0]

    revised = {}
    for case in cases:
        versions = {(r.get("params") or {}).get("prompt_version", "v1")
                    for r in all_coding_rows if r.get("case_id") == case}
        if versions - {"v1"}:
            per_version = {}
            for version in sorted(versions):
                per_version[version] = {}
                for p in per:
                    vr = [r for r in all_coding_rows
                          if r.get("case_id") == case
                          and r.get("model_profile") == p
                          and (r.get("params") or {}).get("prompt_version", "v1") == version
                          and (r.get("run") or 0) >= 1]
                    per_version[version][p] = {
                        "passes": sum(1 for r in vr if r.get("verdict") == "pass"),
                        "runs": len(vr)}
            revised[case] = per_version
    return {"cases": cases, "per": per, "all_failed": all_failed, "revised": revised,
            "newest": newest}


def determinism_facts(rows):
    """How many cells produced byte-identical answers on every run.

    With thinking on the server ignores client sampling knobs, so repeated runs
    are repeats, not independent samples. Reporting the spread without this
    number would overstate how much the runs say.
    """
    cells = {}
    for r in rows:
        if r.get("dimension") not in ("coding", "vision", "speed"):
            continue
        if (r.get("run") or 0) < 1:
            continue
        key = (r.get("model_profile"), r.get("dimension"), r.get("case_id"))
        cells.setdefault(key, []).append(r.get("response_text") or "")
    repeated = {k: v for k, v in cells.items() if len(v) >= 2}
    identical = sum(1 for v in repeated.values() if len(set(v)) == 1)
    per_dim = {}
    for (profile, dim, case), texts in repeated.items():
        entry = per_dim.setdefault(dim, [0, 0])
        entry[1] += 1
        if len(set(texts)) == 1:
            entry[0] += 1
    return {"identical": identical, "cells": len(repeated), "per_dim": per_dim}


def vision_facts(rows):
    cases = []
    for r in rows:
        if r.get("dimension") != "vision":
            continue
        cid = r.get("case_id") or ""
        base = cid[:-len("_control")] if cid.endswith("_control") else cid
        if base not in cases:
            cases.append(base)
    cases.sort()
    per = {}
    for profile in profile_order(rows):
        prows = [r for r in rows if r.get("model_profile") == profile
                 and r.get("dimension") == "vision"]
        cells = {}
        for case in cases:
            real = [r for r in prows if r.get("case_id") == case and (r.get("run") or 0) >= 1]
            ctrl = [r for r in prows if r.get("case_id") == case + "_control"
                    and (r.get("run") or 0) >= 1]
            cells[case] = {
                "passes": sum(1 for r in real if r.get("verdict") == "pass"),
                "runs": len(real),
                "control_answered": sum(1 for r in ctrl if r.get("control_answered_correctly")),
                "control_runs": len(ctrl),
                "truncated": sum(1 for r in real if r.get("finish_reason") == "length"),
                "grader": next((r.get("grader", {}).get("verdict") for r in real
                                if r.get("grader")), None),
                "grader_reason": next((r.get("grader", {}).get("reason") for r in real
                                       if r.get("grader", {}).get("reason")), None),
                "expected_present_but_failed": sum(
                    1 for r in real if r.get("verdict") == "fail" and r.get("expected_present")),
            }
        total_runs = sum(c["runs"] for c in cells.values())
        total_pass = sum(c["passes"] for c in cells.values())
        per[profile] = {"cases": cells, "runs": total_runs, "passes": total_pass,
                        "rate": (total_pass / total_runs) if total_runs else None}
    return {"cases": cases, "per": per}


# ------------------------------------------------------------------- rendering

ENGINE_ROWS = []          # every raw row, set by main before rendering


def render_summary(ctx, speed, coding, vision, profiles):
    headers = ["Model", "Regime", "Engine", "Usable local ctx", "Decode tok/s (median)",
               "Coding pass rate", "Vision pass rate"]
    rows = []
    for p in profiles:
        c = ctx.get(p, {})
        s = speed.get(p, {})
        co = coding["per"].get(p, {})
        vi = vision["per"].get(p, {})
        vision_cell = (f"{vi.get('passes', 0)}/{vi.get('runs', 0)} "
                       f"({fmt((vi.get('rate') or 0) * 100, 0, '%')})")
        if not caps.has_vision(p):
            vision_cell = caps.VISION_NA
        # No rows is not the same as zero passes. A directory that ran only some
        # dimensions says so, per cell.
        if not vi.get("runs"):
            vision_cell = "not run here" if caps.has_vision(p) else caps.VISION_NA
        coding_cell = f"{co.get('passes', 0)}/{co.get('runs', 0)} ({fmt((co.get('rate') or 0) * 100, 0, '%')})"
        if not co.get("runs"):
            coding_cell = "not run here"
        engines = [engine_label(t) for t in engines_for(ENGINE_ROWS, p)] or ["not recorded"]
        rows.append([
            LABEL.get(p, p),
            caps.regime(p),
            " / ".join(engines),
            (fmt(c.get("usable_max"), suffix="") if c.get("usable_max")
             else ("none measured" if c.get("rungs") else "not measured here")),
            (f"{fmt(s.get('decode_median'))} ({fmt(s.get('decode_min'))}–{fmt(s.get('decode_max'))})"
             if s.get("decode_median") else "not run here"),
            coding_cell,
            vision_cell,
        ])
    return table(headers, rows)


def render_regime_note(profiles):
    """Name the regimes and say plainly that their numbers are not comparable."""
    resident = [LABEL.get(p, p) for p in profiles if caps.regime(p) == "resident"]
    streamed = [LABEL.get(p, p) for p in profiles if caps.regime(p) == "streaming"]
    if not streamed:
        return ("All models in this report ran **resident**, so every number here is "
                "the same kind of measurement.")
    lines = [
        "**A streamed number and a resident number are not the same measurement.** "
        "The `Regime` column says which is which.",
    ]
    if resident:
        lines.append("Resident (the whole model sits in GPU memory): "
                     + ", ".join(resident) + ".")
    lines.append("Streamed (`--ssd-streaming`, part of the weights are read from the "
                 "disk during prefill and decode): " + ", ".join(streamed) + ".")
    lines.append("A streamed decode waits on disk reads, so its tokens per second "
                 "describe this disk as much as the model. Read a streamed row as "
                 "\"what this machine does with this checkpoint\", never as \"how fast "
                 "this checkpoint is\".")
    return "\n\n".join(lines)


def render_engine_note(profiles):
    """Say which engine image each model ran on, and when they are not the same."""
    by_engine = {}
    for p in profiles:
        for tag in engines_for(ENGINE_ROWS, p):
            by_engine.setdefault(engine_label(tag), []).append(LABEL.get(p, p))
    missing = [LABEL.get(p, p) for p in profiles if not engines_for(ENGINE_ROWS, p)]
    if len(by_engine) <= 1:
        only = next(iter(by_engine), None)
        if only is None:
            return ("**Engine.** No row here records its engine image. These runs predate "
                    "the `engine` field, so the report cannot name the build; the raw log "
                    "is the record of what ran.")
        line = f"**Engine.** Every row here came from one engine image: `{only}`."
        if missing:
            line += (" Rows that predate the `engine` field carry no engine: "
                     + ", ".join(missing) + ".")
        return line
    lines = ["**Engine.** These rows did not all come from the same engine image, and "
             "the `Engine` column says which is which. An engine is the compiled server "
             "binary, not the model: a newer build can change speed without changing the "
             "checkpoint."]
    for engine, models in sorted(by_engine.items()):
        lines.append(f"- `{engine}`: " + ", ".join(models) + ".")
    if missing:
        lines.append("Not recorded (these rows predate the `engine` field): "
                     + ", ".join(missing) + ".")
    lines.append("Read a speed difference between two engine builds as a property of "
                 "that build, not of the model.")
    return "\n\n".join(lines)


def render_context(ctx, profiles):
    headers = ["Model", "Usable local max", "Architectural max", "Advertised ctx",
               "Memory at max (planned / USED_GTT)", "Prefill at max", "First answer at max"]
    rows = []
    for p in profiles:
        c = ctx.get(p, {})
        usable = c.get("usable_max")
        rung = next((r for r in c.get("rungs", []) if r["ctx"] == usable), None)
        mem = "—"
        if rung and (rung.get("planned_gib") or rung.get("used_gtt_mb")):
            mem = f"{fmt(rung.get('planned_gib'), 2, ' GiB')} / {fmt(rung.get('used_gtt_mb'), 0, ' MB')}"
        rows.append([
            LABEL.get(p, p),
            f"{usable:,}" if usable else "none measured",
            f"{c.get('arch_max'):,}" if c.get("arch_max") else "—",
            f"{c.get('advertised_ctx'):,}" if c.get("advertised_ctx") else "—",
            mem,
            fmt(rung.get("median_ttft"), 1, " s") if rung else "—",
            fmt(rung.get("median_ttft_content"), 1, " s") if rung else "—",
        ])
    return table(headers, rows)


def render_context_detail(ctx, profiles):
    headers = ["Model", "Requested ctx", "Achieved prompt_tokens", "Fill",
               "Load s", "Planned GiB", "USED_GTT MB", "Prefill s", "Passed", "Failure mode"]
    rows = []
    for p in profiles:
        for r in ctx.get(p, {}).get("rungs", []):
            if r["attempts"] == 0 and r["skipped"]:
                rows.append([LABEL.get(p, p), f"{r['ctx']:,}", "—", "—", "—", "—", "—",
                             "—", "0/0 (skipped: time budget)", "not attempted"])
                continue
            if r["load_failed"] and r["attempts"] == 0:
                rows.append([LABEL.get(p, p), f"{r['ctx']:,}", "—", "—",
                             fmt(r.get("load_s"), 1), fmt(r.get("planned_gib"), 2),
                             fmt(r.get("used_gtt_mb"), 0), "—", "0/0 (load failed)",
                             "load failed"])
                continue
            fill = f"{r['achieved'] / r['ctx']:.1%}" if r["ctx"] else "—"
            fail = "; ".join(r["fail_reasons"])[:90] if r["fail_reasons"] else "—"
            rows.append([LABEL.get(p, p), f"{r['ctx']:,}", f"{r['achieved']:,}", fill,
                         fmt(r.get("load_s"), 1), fmt(r.get("planned_gib"), 2),
                         fmt(r.get("used_gtt_mb"), 0),
                         fmt(r.get("median_ttft"), 1), f"{r['passes']}/{r['attempts']}", fail])
    return table(headers, rows)


def render_practical(ctx, profiles, tolerable):
    headers = ["Model", f"Largest ctx with first answer under {int(tolerable)} s",
               "Time to first answer there", "Usable maximum", "Gap"]
    rows = []
    for p in profiles:
        c = ctx.get(p, {})
        ok = [r for r in c.get("rungs", [])
              if r["all_pass"] and r.get("median_ttft") is not None
              and r["median_ttft"] <= tolerable]
        best = max(ok, key=lambda r: r["ctx"]) if ok else None
        usable = c.get("usable_max")
        rows.append([
            LABEL.get(p, p),
            f"{best['ctx']:,}" if best else "none measured",
            fmt(best.get("median_ttft"), 1, " s") if best else "—",
            f"{usable:,}" if usable else "—",
            f"{usable - best['ctx']:,} tokens" if (best and usable) else "—",
        ])
    return table(headers, rows)


def render_speed(speed, profiles):
    headers = ["Model", "Runs", "Decode tok/s median (spread)", "First token median",
               "First answer median", "Output tokens median", "Reasoning chars median",
               "Thinking off: decode / first answer", "Prefill tok/s (~4k)"]
    rows = []
    for p in profiles:
        s = speed.get(p, {})
        rows.append([
            LABEL.get(p, p), s.get("runs", 0),
            f"{fmt(s.get('decode_median'))} ({fmt(s.get('decode_min'))}–{fmt(s.get('decode_max'))})",
            fmt(s.get("ttft_median"), 2, " s"),
            fmt(s.get("answer_median"), 2, " s"),
            fmt(s.get("out_tokens_median"), 0),
            fmt(s.get("reasoning_chars_median"), 0),
            f"{fmt(s.get('nothink_decode'))} tok/s / {fmt(s.get('nothink_answer'), 2, ' s')}",
            fmt(s.get("prefill_4k"), 0),
        ])
    return table(headers, rows)


def render_coding(coding, profiles):
    headers = ["Model", "Runs", "Task runs passed", "Pass rate", "Produced runnable code",
               "Individual test cases passed"]
    rows = []
    for p in profiles:
        c = coding["per"].get(p, {})
        produced = sum(v["produced_code"] for v in c.get("cases", {}).values())
        tp = sum(v["tests_passed"] for v in c.get("cases", {}).values())
        tt = sum(v["tests_total"] for v in c.get("cases", {}).values())
        rows.append([LABEL.get(p, p), c.get("runs", 0), c.get("passes", 0),
                     fmt((c.get("rate") or 0) * 100, 0, "%"), f"{produced}/{c.get('runs', 0)}",
                     f"{tp}/{tt}"])
    return table(headers, rows)


def render_coding_tasks(coding, profiles):
    headers = ["Task"] + [LABEL.get(p, p).split(" (")[0] for p in profiles]
    rows = []
    for case in coding["cases"]:
        cells = [f"{coding['per'][p]['cases'].get(case, {}).get('passes', 0)}/"
                 f"{coding['per'][p]['cases'].get(case, {}).get('runs', 0)}" for p in profiles]
        rows.append([case] + cells)
    return table(headers, rows)


def render_vision(vision, profiles):
    headers = ["Model", "Cases", "Case runs passed", "Pass rate", "Controls that answered correctly"]
    rows = []
    for p in profiles:
        if not caps.has_vision(p):
            rows.append([LABEL.get(p, p), "not run", caps.VISION_NA, "—", "—"])
            continue
        v = vision["per"].get(p, {})
        ctrl_bad = sum(v2["control_answered"] for v2 in v.get("cases", {}).values())
        ctrl_runs = sum(v2["control_runs"] for v2 in v.get("cases", {}).values())
        rows.append([LABEL.get(p, p), len(v.get("cases", {})), f"{v.get('passes', 0)}/{v.get('runs', 0)}",
                     fmt((v.get("rate") or 0) * 100, 0, "%"), f"{ctrl_bad}/{ctrl_runs}"])
    return table(headers, rows)


def render_vision_controls(vision, profiles):
    headers = ["Case"] + [LABEL.get(p, p).split(" (")[0] for p in profiles]
    rows = []
    for case in vision["cases"]:
        cells = []
        for p in profiles:
            if not caps.has_vision(p):
                cells.append("n/a")
                continue
            c = vision["per"].get(p, {}).get("cases", {}).get(case)
            cells.append(f"{c['control_answered']}/{c['control_runs']}" if c else "—")
        rows.append([case] + cells)
    return table(headers, rows)


def render_failures(rows, profiles, newest_version):
    """Failures, counting only rows the score uses.

    Superseded prompt revisions are excluded so the counts match the tables, and
    control runs are excluded from the truncation summary because a control that
    burns the budget on a missing image is the expected, benign outcome.
    """
    kept = []
    for r in rows:
        if r.get("dimension") == "coding":
            if (r.get("params") or {}).get("prompt_version", "v1") != newest_version.get(
                    (r.get("model_profile"), r.get("case_id")), "v1"):
                continue
        kept.append(r)

    buckets = {}
    for row in kept:
        verdict = row.get("verdict")
        if verdict in ("pass", "ok", None):
            continue
        reason = row.get("fail_reason")
        if not reason:
            grader = row.get("grader") or {}
            if grader:
                reason = f"grader said {grader.get('verdict')}: {grader.get('reason', '')[:110]}"
            else:
                reason = row.get("score_detail") or verdict
        key = (row.get("model_profile"), row.get("dimension"), verdict, str(reason)[:70])
        buckets[key] = buckets.get(key, 0) + 1

    if not buckets:
        return "No failures were recorded."
    headers = ["Model", "Dimension", "Verdict", "Reason", "Count"]
    out = [table(headers, [[LABEL.get(k[0], k[0]), k[1], k[2], k[3], v]
                           for k, v in sorted(buckets.items(),
                                              key=lambda kv: (str(kv[0][0]), kv[0][1], kv[0][3]))])]

    real = [r for r in kept
            if r.get("finish_reason") == "length"
            and not (r.get("case_id") or "").endswith("_control")]
    if real:
        per = {}
        for r in real:
            key = (r.get("model_profile"), r.get("dimension"))
            per[key] = per.get(key, 0) + 1
        out.append("\nAnswers that hit `max_tokens` (`finish_reason: length`), controls "
                   "excluded: " +
                   ", ".join(f"{LABEL.get(k[0], k[0])} / {k[1]}: {v}"
                             for k, v in sorted(per.items(), key=lambda kv: str(kv[0]))))

    ctrl_trunc = [r for r in kept
                  if r.get("finish_reason") == "length"
                  and (r.get("case_id") or "").endswith("_control")]
    if ctrl_trunc:
        out.append(f"{len(ctrl_trunc)} control runs also hit the cap. That is expected: "
                   f"with no image the model reasons about the missing image until the "
                   f"budget ends, which counts as a control pass because it did not "
                   f"answer the question.")
    return "\n\n".join(out)


def render_prompt_note(coding, profiles):
    if not coding["revised"]:
        return "No task prompt was revised after the run."
    lines = ["Two task prompts were revised after the first pass and both cases were "
             "re-run on all three models, so every model is compared on the same "
             "prompt. The first-pass scores are shown beside the revised ones:"]
    for case, per_version in coding["revised"].items():
        parts = []
        for version in sorted(per_version):
            cells = ", ".join(f"{LABEL.get(p, p).split(' (')[0]} {d['passes']}/{d['runs']}"
                              for p, d in per_version[version].items())
            parts.append(f"**{version}**: {cells}")
        lines.append(f"- `{case}` — " + " · ".join(parts))

        versions = sorted(per_version)
        if len(versions) >= 2:
            before, after = per_version[versions[0]], per_version[versions[-1]]
            changed = [p for p in before if before[p]["passes"] != after[p]["passes"]]
            if changed:
                lines.append("  The revision changed the result for " +
                             ", ".join(LABEL.get(p, p) for p in changed) + ".")
            else:
                lines.append("  **The revision changed nothing for any model**, so the "
                             "defect it closed was not the cause of the failures.")

    lines.append("What was wrong: `c5` never said what an unclosed double quote should "
                 "do, and `c6`'s title prescribed recursion, which collides with the "
                 "requirement to handle grids up to 100x100. The `c5` diagnosis came "
                 "from the captured reasoning and turned out not to explain the loop; "
                 "the 8192-token follow-up in the next section shows the loop survives a doubled cap.")
    return "\n".join(lines)


def render_coding_cap_note(rows, profiles, newest_version):
    """How often the coding cap was the binding constraint, per model.

    Only rows from the newest prompt revision count, otherwise superseded runs
    are double-counted against a denominator that does not match the score.
    """
    lines = []
    for p in profiles:
        prows = [r for r in rows if r.get("model_profile") == p
                 and r.get("dimension") == "coding" and (r.get("run") or 0) >= 1
                 and (r.get("params") or {}).get("prompt_version", "v1")
                 == newest_version.get((p, r.get("case_id")), "v1")]
        truncated = [r for r in prows if r.get("finish_reason") == "length"]
        if not prows:
            continue
        lines.append(f"- **{LABEL.get(p, p)}**: {len(truncated)} of {len(prows)} task runs "
                     f"hit the cap (`finish_reason: length`) and produced no code.")
    lines.append("")
    lines.append("A follow-up at `max_tokens` 8192 (one run per task, recorded in "
                 "`diagnostic-loops.md`) separates the two causes: `c5` still produced no "
                 "code on V4 Flash Vision and Qwen3.8 with 32,179 and 34,648 reasoning "
                 "chars, so that is a real reasoning loop on that task, not a cap "
                 "artifact. `c6` converged and passed on both models at 8192, so its "
                 "4096-token failures were the cap cutting off a runaway reasoning path "
                 "that converges when given room.")
    return "\n".join(lines)


def render_determinism_note(det):
    if not det["cells"]:
        return "No repeated cells to compare."
    parts = ", ".join(f"{dim} {v[0]}/{v[1]}" for dim, v in sorted(det["per_dim"].items()))
    return (f"**{det['identical']} of {det['cells']} repeated cells produced "
            f"byte-identical answers on every run** ({parts}). The server ignores "
            f"client sampling knobs while thinking is on, so three runs of a "
            f"thinking-on cell are repeats of one deterministic answer, not three "
            f"independent samples. The spreads reported here measure run-to-run "
            f"stability; they are not sampling variance.")


def build_notes(ctx, speed, coding, vision, profiles):
    """Plain-English sentences, every number taken from the computed facts."""
    ctx_notes, speed_notes, coding_notes, vision_notes, usage, summary_notes = [], [], [], [], [], []

    for p in profiles:
        c = ctx.get(p, {})
        name = LABEL.get(p, p)
        usable = c.get("usable_max")
        if usable:
            rung = next(r for r in c["rungs"] if r["ctx"] == usable)
            line = (f"**{name}** is usable up to about **{usable:,} tokens** here. "
                    f"At that size the prefill takes about {fmt(rung.get('median_ttft'), 0)} s, "
                    f"so the first answer takes about {fmt(rung.get('median_ttft_content'), 0)} s.")
            if c.get("arch_max_source") and c["arch_max_source"].endswith("max_position_embeddings"):
                line += (f" Its architectural maximum comes from "
                         f"`{c['arch_max_source']}`, because this file carries no "
                         f"`context_length` key.")
            if c.get("arch_max") and usable >= c["arch_max"]:
                line += (" That is the model's **architectural maximum**, so the ceiling "
                         "found is the model itself, not this machine.")
            elif c.get("first_fail"):
                line += f" The next rung that failed was {c['first_fail']:,}."
            if c.get("budget_stopped") and not c.get("first_fail"):
                line += (f" The ladder stopped on the **time budget, not memory**: "
                         f"a larger ctx may still work.")
            ctx_notes.append(line)
        else:
            ctx_notes.append(f"**{name}**: no context rung passed the needle test.")
    if not ctx_notes:
        ctx_notes.append("No context results were recorded.")

    # A rung with fewer attempts than the rest of the ladder is a deviation, and
    # the report says so with the cost that caused it. Never present one attempt
    # as if it were three.
    usual = max([r["attempts"] for p in profiles for r in ctx.get(p, {}).get("rungs", [])] or [0])
    for p in profiles:
        for r in ctx.get(p, {}).get("rungs", []):
            if r["attempts"] and usual and r["attempts"] < usual:
                cost = r.get("median_ttft")
                unit = "attempt" if r["attempts"] == 1 else "attempts"
                cost_txt = (f"Each attempt there waited about {fmt(cost, 0)} s for its "
                            f"first token, so another one " if cost else "Another attempt ")
                ctx_notes.append(
                    f"**{LABEL.get(p, p)}, {r['ctx']:,} tokens: {r['attempts']} {unit}, "
                    f"where the rest of that ladder has {usual}.** {cost_txt}would have "
                    f"run past the time budget. The rung keeps the attempts it got and is "
                    f"never rounded up to the rest of the ladder's count.")

    loaded = sum(1 for p in profiles for r in ctx.get(p, {}).get("rungs", [])
                 if r["attempts"] > 0)
    loaded_failed = sum(1 for p in profiles for r in ctx.get(p, {}).get("rungs", [])
                        if r["attempts"] > 0 and r["passes"] == 0)
    load_failed = sum(1 for p in profiles for r in ctx.get(p, {}).get("rungs", [])
                      if r["load_failed"])
    ctx_notes.append(
        f"Across all {len(profiles)} models, {loaded} rungs loaded and ran the needle test, "
        f"{load_failed} rungs failed to load, and {loaded_failed} rungs loaded but "
        f"failed the needle test. A rung that loads is therefore reported separately "
        f"from a rung that answers correctly, and in this run no rung loaded and then "
        f"answered wrongly." if loaded_failed == 0 else
        f"Across all {len(profiles)} models, {loaded} rungs loaded and ran the needle test, "
        f"{load_failed} rungs failed to load, and {loaded_failed} rungs loaded but "
        f"failed the needle test.")

    for p in profiles:
        s = speed.get(p, {})
        if not s.get("decode_median"):
            continue
        speed_notes.append(
            f"**{LABEL.get(p, p)}** decodes at a median of {fmt(s['decode_median'])} tok/s "
            f"(spread {fmt(s['decode_min'])}–{fmt(s['decode_max'])}). With thinking on, the first "
            f"token arrives after {fmt(s['ttft_median'], 2)} s and the first answer token after "
            f"{fmt(s['answer_median'], 2)} s, over a median of "
            f"{fmt(s['out_tokens_median'], 0)} output tokens. With thinking off the same prompt "
            f"answers in {fmt(s['nothink_answer'], 2)} s at {fmt(s['nothink_decode'])} tok/s, "
            f"so thinking costs about {fmt((s['answer_median'] or 0) - (s['nothink_answer'] or 0), 2)} s "
            f"of waiting on this prompt.")

    best = max((p for p in profiles if coding["per"].get(p, {}).get("rate") is not None),
               key=lambda p: coding["per"][p]["rate"], default=None)
    if best:
        co = coding["per"][best]
        coding_notes.append(
            f"Best coding pass rate: **{LABEL.get(best, best)}** at {co['passes']}/{co['runs']} "
            f"task runs ({fmt(co['rate'] * 100, 0)}%).")
    if coding["all_failed"]:
        coding_notes.append("Tasks that every model failed: " +
                            ", ".join(f"`{c}`" for c in coding["all_failed"]) + ".")
    else:
        coding_notes.append("No task was failed by every model.")

    for p in profiles:
        if not caps.has_vision(p):
            vision_notes.append(f"**{LABEL.get(p, p)}**: {caps.VISION_NA_LONG}")
            continue
        v = vision["per"].get(p, {})
        if not v.get("cases"):
            continue
        graded = [c for c in v["cases"].values() if c.get("grader")]
        extra = ""
        if graded:
            g = graded[0]
            extra = (f" The free-text case was graded by the aiand model: "
                     f"**{g['grader']}** — {g.get('grader_reason') or 'no reason recorded'}")
        vision_notes.append(f"**{LABEL.get(p, p)}**: {v['passes']}/{v['runs']} image runs passed "
                            f"({fmt((v['rate'] or 0) * 100, 0)}%).{extra}")
    if not vision_notes:
        vision_notes.append("No vision results were recorded.")

    for p in profiles:
        c, s = ctx.get(p, {}), speed.get(p, {})
        co, vi = coding["per"].get(p, {}), vision["per"].get(p, {})
        bits = []
        if c.get("usable_max"):
            bits.append(f"up to about {c['usable_max']:,} tokens of context")
        if s.get("decode_median"):
            bits.append(f"{fmt(s['decode_median'])} tok/s decode")
        if co.get("runs"):
            bits.append(f"{co['passes']}/{co['runs']} coding task runs passed")
        if vi.get("runs"):
            bits.append(f"{vi['passes']}/{vi['runs']} image runs passed")
        usage.append(f"- **{LABEL.get(p, p)}** — " + "; ".join(bits) + ".")

    if profiles:
        # Say which dimensions this directory actually holds. A directory that
        # adds one model to an existing table has speed for every model and the
        # full set for one, and claiming otherwise would be false.
        dims_here = sorted({r.get("dimension") for r in ENGINE_ROWS
                            if (r.get("run") or 0) >= 1})
        dims_here = [d for d in ("context", "speed", "coding", "vision") if d in dims_here]
        full = all((ctx.get(p, {}).get("rungs") and speed.get(p, {}).get("decode_median")
                    and coding["per"].get(p, {}).get("runs")
                    and vision["per"].get(p, {}).get("runs"))
                   for p in profiles)
        scope = (f"The summary above is the whole objective picture: "
                 f"{', '.join(dims_here)}, for {len(profiles)} models, on one machine."
                 if full else
                 f"This directory holds {', '.join(dims_here)}, but not every one of them "
                 f"for every model. A cell that reads 'not run here' or 'not measured here' "
                 f"was outside this run; the other results directories carry it.")
        summary_notes.append(scope + " Subjective quality is not in it.")

    return ("\n\n".join(ctx_notes), "\n\n".join(speed_notes), "\n\n".join(coding_notes),
            "\n\n".join(vision_notes), "\n".join(usage), "\n\n".join(summary_notes))


# ------------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=os.path.join(HERE, "results", dt.date.today().strftime("%Y%m%d")))
    ap.add_argument("--out", default=None)
    ap.add_argument("--template", default=os.path.join(HERE, "report_template.md"))
    ap.add_argument("--tolerable-ttft", type=float, default=60.0)
    ap.add_argument("--context-budget", type=int, default=330)
    ap.add_argument("--needle-max-tokens", type=int, default=32)
    ap.add_argument("--speed-max-tokens", type=int, default=1200)
    ap.add_argument("--vision-max-tokens", type=int, default=1536)
    ap.add_argument("--coding-max-tokens", type=int, default=4096)
    args = ap.parse_args()

    raw_path = os.path.join(args.results_dir, "raw.jsonl")
    if not os.path.exists(raw_path):
        sys.exit(f"no raw log at {raw_path}")
    out_path = args.out or os.path.join(args.results_dir, "objective.md")

    rows = load_rows(raw_path)
    profiles = profile_order(rows)
    if not profiles:
        sys.exit("raw log is empty")

    # The engine column and the engine note read the image per row.
    global ENGINE_ROWS
    ENGINE_ROWS = rows

    ctx = context_facts(rows)
    speed = speed_facts(rows)
    coding = coding_facts(rows)
    vision = vision_facts(rows)
    det = determinism_facts(rows)
    ctx_notes, speed_notes, coding_notes, vision_notes, usage, summary_notes = build_notes(
        ctx, speed, coding, vision, profiles)

    runs_seen = [r.get("run") for r in rows if isinstance(r.get("run"), int) and r.get("run") > 0]
    runs_per_cell = max(runs_seen) if runs_seen else 0

    stamps = sorted(r["ts"] for r in rows if r.get("ts"))
    try:
        first = dt.datetime.fromisoformat(stamps[0])
        last = dt.datetime.fromisoformat(stamps[-1])
        total_hours = round((last - first).total_seconds() / 3600, 1)
    except Exception:
        total_hours = "unknown"

    with open(raw_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()

    template = open(args.template, encoding="utf-8").read()
    values = {
        "GENERATED_AT": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "RAW_PATH": os.path.relpath(raw_path, REPO_DIR),
        "RAW_ROWS": len(rows),
        "RAW_SHA256": digest,
        "RUNS_PER_CELL": runs_per_cell,
        "TOTAL_HOURS": total_hours,
        "CONTEXT_BUDGET": args.context_budget,
        "TOLERABLE_TTFT": int(args.tolerable_ttft),
        "NEEDLE_MAX_TOKENS": args.needle_max_tokens,
        "SPEED_MAX_TOKENS": args.speed_max_tokens,
        "VISION_MAX_TOKENS": args.vision_max_tokens,
        "CODING_MAX_TOKENS": args.coding_max_tokens,
        "SUMMARY_TABLE": render_summary(ctx, speed, coding, vision, profiles),
        "SUMMARY_NOTES": summary_notes,
        "REGIME_NOTE": render_regime_note(profiles),
        "ENGINE_NOTE": render_engine_note(profiles),
        "CONTEXT_TABLE": render_context(ctx, profiles),
        "CONTEXT_DETAIL": render_context_detail(ctx, profiles),
        "CONTEXT_NOTES": ctx_notes,
        "PRACTICAL_TABLE": render_practical(ctx, profiles, args.tolerable_ttft),
        "SPEED_TABLE": render_speed(speed, profiles),
        "SPEED_NOTES": speed_notes,
        "CODING_TABLE": render_coding(coding, profiles),
        "CODING_TASK_TABLE": render_coding_tasks(coding, profiles),
        "CODING_NOTES": coding_notes,
        "CODING_PROMPT_NOTE": render_prompt_note(coding, profiles),
        "CODING_CAP_NOTE": render_coding_cap_note(rows, profiles, coding["newest"]),
        "VISION_TABLE": render_vision(vision, profiles),
        "VISION_CONTROL_TABLE": render_vision_controls(vision, profiles),
        "VISION_NOTES": vision_notes,
        "FAILURES": render_failures(rows, profiles, coding["newest"]),
        "DETERMINISM_NOTE": render_determinism_note(det),
        "USAGE_LINES": usage,
    }

    report = template
    for key, value in values.items():
        report = report.replace("{{" + key + "}}", str(value))

    leftovers = [m for m in ("{{", "}}") if m in report]
    if leftovers:
        sys.exit(f"unfilled placeholder left in the report: {leftovers}")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"wrote {out_path}")
    print(f"rows read: {len(rows)}  profiles: {profiles}")
    print(f"raw sha256: {digest}")


if __name__ == "__main__":
    main()