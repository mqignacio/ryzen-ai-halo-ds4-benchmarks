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

LABEL = {
    "v4flash-vision": "DeepSeek V4 Flash Vision Exp (IQ2_XXS)",
    "glm53-q2": "GLM 5.3 Flash (Q2)",
    "qwen38-q2": "Qwen3.8 Flash Next (Q2)",
}
ORDER = ["v4flash-vision", "glm53-q2", "qwen38-q2"]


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
    cases = sorted({r.get("case_id") for r in rows if r.get("dimension") == "coding"})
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
    return {"cases": cases, "per": per, "all_failed": all_failed}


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

def render_summary(ctx, speed, coding, vision, profiles):
    headers = ["Model", "Usable local ctx", "Decode tok/s (median)",
               "Coding pass rate", "Vision pass rate"]
    rows = []
    for p in profiles:
        c = ctx.get(p, {})
        s = speed.get(p, {})
        co = coding["per"].get(p, {})
        vi = vision["per"].get(p, {})
        rows.append([
            LABEL.get(p, p),
            fmt(c.get("usable_max"), suffix="") if c.get("usable_max") else "none measured",
            f"{fmt(s.get('decode_median'))} ({fmt(s.get('decode_min'))}–{fmt(s.get('decode_max'))})",
            f"{co.get('passes', 0)}/{co.get('runs', 0)} ({fmt((co.get('rate') or 0) * 100, 0, '%')})",
            f"{vi.get('passes', 0)}/{vi.get('runs', 0)} ({fmt((vi.get('rate') or 0) * 100, 0, '%')})",
        ])
    return table(headers, rows)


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
            c = vision["per"].get(p, {}).get("cases", {}).get(case)
            cells.append(f"{c['control_answered']}/{c['control_runs']}" if c else "—")
        rows.append([case] + cells)
    return table(headers, rows)


def render_failures(rows, profiles):
    buckets = {}
    for row in rows:
        verdict = row.get("verdict")
        if verdict in ("pass", "ok", None):
            continue
        reason = (row.get("fail_reason") or verdict or "unknown")[:70]
        key = (row.get("model_profile"), row.get("dimension"), verdict, reason)
        buckets[key] = buckets.get(key, 0) + 1
    if not buckets:
        return "No failures were recorded."
    headers = ["Model", "Dimension", "Verdict", "Reason", "Count"]
    out = [table(headers, [[LABEL.get(k[0], k[0]), k[1], k[2], k[3], v]
                           for k, v in sorted(buckets.items(), key=lambda kv: (str(kv[0][0]), kv[0][1], kv[0][3]))])]

    trunc = [r for r in rows if r.get("finish_reason") == "length"]
    if trunc:
        per = {}
        for r in trunc:
            key = (r.get("model_profile"), r.get("dimension"))
            per[key] = per.get(key, 0) + 1
        out.append("\nAnswers that hit `max_tokens` (`finish_reason: length`): " +
                   ", ".join(f"{LABEL.get(k[0], k[0])} / {k[1]}: {v}"
                             for k, v in sorted(per.items(), key=lambda kv: str(kv[0]))))
    return "\n\n".join(out)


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
        v = vision["per"].get(p, {})
        if not v.get("cases"):
            continue
        graded = [c for c in v["cases"].values() if c.get("grader")]
        extra = ""
        if graded:
            extra = (f" The free-text case was graded by the aiand model: "
                     f"{graded[0]['grader']}.")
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
        summary_notes.append(
            "The summary above is the whole objective picture: context, speed, coding and "
            "vision, for three models, on one machine. Subjective quality is not in it.")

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
    ap.add_argument("--vision-max-tokens", type=int, default=1024)
    args = ap.parse_args()

    raw_path = os.path.join(args.results_dir, "raw.jsonl")
    if not os.path.exists(raw_path):
        sys.exit(f"no raw log at {raw_path}")
    out_path = args.out or os.path.join(args.results_dir, "objective.md")

    rows = load_rows(raw_path)
    profiles = profile_order(rows)
    if not profiles:
        sys.exit("raw log is empty")

    ctx = context_facts(rows)
    speed = speed_facts(rows)
    coding = coding_facts(rows)
    vision = vision_facts(rows)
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
        "SUMMARY_TABLE": render_summary(ctx, speed, coding, vision, profiles),
        "SUMMARY_NOTES": summary_notes,
        "CONTEXT_TABLE": render_context(ctx, profiles),
        "CONTEXT_DETAIL": render_context_detail(ctx, profiles),
        "CONTEXT_NOTES": ctx_notes,
        "PRACTICAL_TABLE": render_practical(ctx, profiles, args.tolerable_ttft),
        "SPEED_TABLE": render_speed(speed, profiles),
        "SPEED_NOTES": speed_notes,
        "CODING_TABLE": render_coding(coding, profiles),
        "CODING_TASK_TABLE": render_coding_tasks(coding, profiles),
        "CODING_NOTES": coding_notes,
        "VISION_TABLE": render_vision(vision, profiles),
        "VISION_CONTROL_TABLE": render_vision_controls(vision, profiles),
        "VISION_NOTES": vision_notes,
        "FAILURES": render_failures(rows, profiles),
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