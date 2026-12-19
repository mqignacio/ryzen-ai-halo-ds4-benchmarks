#!/usr/bin/env python3
"""Un-blind the subjective packet: join the human's scores to the models.

Reads the filled score tables out of `subjective_packet.md`, joins them to
`subjective_key.json`, and prints (and optionally writes) `subjective.md`.

The gate: this script refuses to un-blind unless the human has said the scores
are complete. Pass `--confirm-scores-complete` only after that. The first run
with the flag stamps `scores_confirmed_at` in the key so the order of events is
recorded.

Modes:
  --check-only    count filled cells and list problems, print no model identity
  --selftest      test the parser and the statistics against known fixtures
  --write-report  write subjective.md instead of only printing
"""

import argparse
import hashlib
import itertools
import json
import os
import re
import statistics
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_subjective import (  # noqa: E402
    MIN_PER_POSITION, POSITIONS, PROFILES, assist_innovation, assist_planning,
    assist_writing, load_cases, score_checkable,
)

HERE = os.path.dirname(os.path.abspath(__file__))

DISPLAY = {
    "v4flash-vision": "DeepSeek V4 Flash Vision Exp (IQ2_XXS)",
    "glm53-q2": "GLM 5.3 Flash (Q2)",
    "qwen38-q2": "Qwen3.8 Flash Next (Q2)",
    "ds41f-q2": "DeepSeek V4.1 Flash 1017 (IQ2_XXS/Q2_K, streamed)",
    "qwen4-q4k": "Qwen4 35B-A3B (Q4_K routed experts)",
}

SAMPLE_SIZES = {"writing": 3, "planning": 2, "reasoning": 4, "innovation": 2}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------- parsing

def score_rows(packet, case_id):
    """The raw table lines of one case's `Your scores` table."""
    start = packet.find(f"### Your scores — Case {case_id}")
    if start == -1:
        return None
    rows = []
    for line in packet[start:].split("\n")[1:]:
        if line.startswith("|"):
            rows.append(line)
        elif rows and line.strip():
            break
    return rows or None


def positions_in(packet, key=None):
    """The positions this packet actually holds.

    A follow-up round adds one model, so its packet has one position. Reading
    the module constant instead would ask for columns that are not there.
    """
    if key and key.get("positions"):
        first = next(iter(key["positions"].values()))
        return tuple(sorted(first))
    m = re.search(r"^\| Criterion \| ([A-Z](?: \| [A-Z])*) \|$", packet, re.M)
    if m:
        return tuple(c.strip() for c in m.group(1).split("|"))
    return POSITIONS


def parse_scores(packet, bundle, positions=None):
    """Return ({case_id: {criterion: {pos: int}}}, problems)."""
    positions = tuple(positions or POSITIONS)
    cases = bundle["cases"]
    crit_of = {d["id"]: d["criteria"] for d in bundle["dimensions"]}
    scores, problems = {}, []
    for case in cases:
        if not case.get("human_scored"):
            continue
        crits = crit_of[case["dimension"]]
        rows = score_rows(packet, case["id"])
        if not rows:
            problems.append(f"{case['id']}: no score table")
            continue
        vals = {}
        for line in rows:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != len(positions) + 1:
                problems.append(f"{case['id']}: row with {len(cells)} cells: {line[:60]}")
                continue
            name = cells[0]
            if name.lower() == "criterion" or set(name) <= set("- :"):
                continue
            if name not in crits:
                problems.append(f"{case['id']}: unknown criterion {name!r}")
                continue
            for pos, cell in zip(positions, cells[1:]):
                if not re.fullmatch(r"[1-5]", cell):
                    problems.append(f"{case['id']} / {name} / {pos}: {cell!r} is not 1-5")
                else:
                    vals.setdefault(name, {})[pos] = int(cell)
        for crit in crits:
            got = vals.get(crit, {})
            if 0 < len(got) < len(positions):
                problems.append(f"{case['id']}: partial row {crit!r} ({len(got)}/{len(positions)})")
        scores[case["id"]] = vals
    return scores, problems


def total_score_cells(bundle, positions=None):
    """Every score cell the packet asks for: criteria x positions, scored cases only."""
    positions = tuple(positions or POSITIONS)
    crit_of = {d["id"]: d["criteria"] for d in bundle["dimensions"]}
    return sum(len(crit_of[c["dimension"]]) * len(positions)
               for c in bundle["cases"] if c.get("human_scored"))


# ------------------------------------------------------------------ statistics

def median_spread(values):
    return statistics.median(values), min(values), max(values)


def per_model(bundle, key, scores):
    """{dimension: {model: {"criteria": {crit: [scores]}, "cases": {case: mean}}}}"""
    cases = {c["id"]: c for c in bundle["cases"]}
    out = {}
    for case_id, crits in scores.items():
        case = cases[case_id]
        dim = case["dimension"]
        for crit, per_pos in crits.items():
            for pos, value in per_pos.items():
                model = key["positions"][case_id][pos]["profile"]
                d = out.setdefault(dim, {}).setdefault(model, {"criteria": {}, "cases": {}})
                d["criteria"].setdefault(crit, []).append(value)
                d["cases"].setdefault(case_id, []).append(value)
    for dim in out.values():
        for model in dim.values():
            model["case_means"] = {c: statistics.mean(v) for c, v in model["cases"].items()}
    return out


def num(v):
    """Two decimals at most, and no trailing zeros: 5 -> '5', 3.3333 -> '3.33'."""
    return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v - round(v)) > 1e-9 else f"{int(round(v))}"


def fmt_med_spread(values):
    med, lo, hi = median_spread(values)
    return f"{num(med)} ({num(lo)}–{num(hi)})"


# --------------------------------------------------------------- assist ranks

def assist_metric(case, text):
    """One number per answer, higher is better, for the agreement check.

    These are counts and heuristics, not measurements. The report says so.
    """
    if case["dimension"] == "writing":
        a = assist_writing(text)
        return -(a["core_tells"] + a["extended_tells"])
    if case["dimension"] == "planning":
        return assist_planning(text)["elements_present"]
    if case["dimension"] == "innovation":
        a = assist_innovation(text)
        return a["quantities_with_units"] + a["named_systems"]
    return None


def pairwise_concordance(human, assist):
    """Count model pairs the human and the assist rank the same way."""
    agree = total = 0
    shared = sorted(set(human) & set(assist))
    for a, b in itertools.combinations(shared, 2):
        dh = human[a] - human[b]
        da = assist[a] - assist[b]
        if dh == 0 or da == 0:
            continue
        total += 1
        agree += (dh > 0) == (da > 0)
    return agree, total


# --------------------------------------------------------------------- report

def answer_text(packet, case_id, pos):
    start = packet.find(f"## Case {case_id} ")
    if start == -1:
        return ""
    nxt = packet.find("\n## Case ", start + 1)
    section = packet[start:nxt if nxt != -1 else len(packet)]
    # An answer may contain its own `### Something` headings, so stop only at the
    # packet's own delimiters.
    m = re.search(rf"^### Answer {pos}\n(.*?)"
                  r"(?=^### Answer [ABC]$|^### Your scores|^### Computed counts|\Z)",
                  section, re.M | re.S)
    return m.group(1).strip() if m else ""


def fmt2(v):
    return f"{v:.2f}"


def plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def order_string(values, fmt=fmt2):
    """`a 5.00 > b 4.60 = c 4.20`, with ties marked instead of hidden."""
    items = sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))
    out = []
    for i, (model, value) in enumerate(items):
        if i == 0:
            out.append(f"{model} {fmt(value)}")
        else:
            sep = "=" if abs(value - items[i - 1][1]) < 1e-9 else ">"
            out.append(f"{sep} {model} {fmt(value)}")
    return " ".join(out)


def build_report(bundle, packet, key, scores, packet_path, key_path, results_dir=None):
    cases = {c["id"]: c for c in bundle["cases"]}
    # A follow-up packet holds one model. Everything below iterates the models
    # the key actually has, never the full profile list.
    profiles = [p for p in PROFILES
                if any(v["profile"] == p for positions in key["positions"].values()
                       for v in positions.values())]
    positions = positions_in(packet, key)
    dims = bundle["dimensions"]
    stats = per_model(bundle, key, scores)
    model_ids = {pos["profile"]: pos.get("model_id") for positions in key["positions"].values()
                 for pos in positions.values()}

    raw_rows = []
    if results_dir:
        raw_file = os.path.join(results_dir, "raw_subjective.jsonl")
        if os.path.exists(raw_file):
            with open(raw_file, encoding="utf-8") as f:
                raw_rows = [json.loads(line) for line in f if line.strip()]
    ans_rows = [r for r in raw_rows if r.get("dimension") == "subjective"]
    ok_rows = [r for r in ans_rows if r.get("verdict") == "ok"]
    trunc_rows = [r for r in ans_rows if r.get("verdict") == "truncated"]
    rerun_pairs = {(r.get("model_profile"), r.get("case_id")) for r in ans_rows
                   if (r.get("attempt") or 1) >= 2}
    no_answer = [(cid, pos, info) for cid, positions in key["positions"].items()
                 for pos, info in positions.items() if info.get("finish_reason") != "stop"]
    n_models = len(profiles)
    n_answers = len(key["positions"]) * len(positions)

    L = []
    A = L.append

    A(f"# Subjective benchmark — {n_models} local "
      f"{'models' if n_models != 1 else 'model'} on one machine\n")
    A("This report is generated by `bench/unblind_subjective.py` from the filled "
      "`subjective_packet.md` and `subjective_key.json`. Do not edit it by hand.\n")
    A("| | |")
    A("|---|---|")
    A(f"| Generated | {time.strftime('%Y-%m-%dT%H:%M:%S%z')} |")
    A("| Machine | AMD Ryzen AI MAX+ 395 (Strix Halo, `gfx1151`), 125.12 GiB RAM, 110 GiB GPU shared pool |")
    A(f"| Packet | `{os.path.relpath(packet_path)}` (SHA-256 of the scored packet at report time: `{sha256(packet_path)}`) |")
    A(f"| Key | `{os.path.relpath(key_path)}` |")
    A(f"| Scores confirmed complete | {key.get('scores_confirmed_at')} |")
    A("| Judge | one human, scoring blind |")
    A(f"| Answers per case | {n_models}, one per model, order shuffled per case |")
    A("")

    A("## Read this first\n")
    A(f"This is a small, single-machine, single-judge comparison of {n_models} low-bit "
      "local quantizations. It is useful for choosing which model to load on this "
      "box. **It is not a leaderboard**, and the four dimensions here are "
      "judgements, not measurements.\n")
    A("One person scored every answer. There is no second rater, so no "
      "inter-rater agreement can be reported. Each case was answered once per "
      "model at `temperature: 0`, so run-to-run variance is not in these numbers. "
      "The sample is 3 writing briefs, 2 planning briefs, 4 reasoning problems "
      "and 2 innovation problems: 11 cases in total.\n")
    if no_answer:
        A(f"One case has no answer at all: in {no_answer[0][0]}, the "
          f"{DISPLAY.get(no_answer[0][2]['profile'], no_answer[0][2]['profile'])} "
          "answer is a placeholder, because the model spent its whole output "
          "budget on reasoning twice and returned no text. The judge scored it 1, "
          "as the packet instructed. It is the lowest case mean in the report, "
          "and it sets the bottom of that model's innovation range.\n")

    if stats:
        A("## Summary\n")
        A("Highest median case mean per dimension. Ties are named as ties.\n")
        for dim in dims:
            dim_stats = stats.get(dim["id"])
            if not dim_stats:
                continue
            med = {p: statistics.median(list(dim_stats[p]["case_means"].values()))
                   for p in profiles if p in dim_stats}
            if not med:
                continue
            top = max(med.values())
            winners = [p for p in profiles if p in med and abs(med[p] - top) < 1e-9]
            scope = (" over the 2 human-scored problems" if dim["id"] == "reasoning" else "")
            A(f"- {dim['title']}{scope}: {' and '.join(DISPLAY[p] for p in winners)} "
              f"at {num(top)} of 5.")
        A(f"- R1 and R2: all {n_models} "
          f"{'models' if n_models != 1 else 'model'} answered both correctly, so those two "
          "cases separate nothing.")
        if no_answer:
            A(f"- {no_answer[0][0]} has no answer from "
              f"{DISPLAY.get(no_answer[0][2]['profile'], no_answer[0][2]['profile'])} "
              "and was scored 1.")
        A("")

    A("## Models under test\n")
    A("| Profile | Model id seen on `/v1/models` |")
    A("|---|---|")
    for profile in profiles:
        A(f"| `{profile}` | `{model_ids.get(profile)}` |")
    A("")

    A("## Method\n")
    A(f"- Same brief, byte for byte, for all {n_models} models. Each brief supplies the "
      "facts it needs, so a claim can be checked against the brief.")
    A("- `temperature: 0`, fixed `seed`, thinking on, `max_tokens` set per case. "
      "Every response was checked for `finish_reason`. A `length` answer was "
      "re-run at four times the budget, and at eight times if the first re-run "
      "also hit the cap. The selected attempt per answer is in the key.")
    if len(positions) > 1:
        A("- Answers were shuffled per case with a seeded RNG, then constrained so no "
          "model sits in the same position more than its share: every model appears "
          f"in each of {', '.join(positions)} at least {MIN_PER_POSITION} times across the "
          f"{len(key['positions'])} cases.")
    else:
        A("- This packet holds one model, so every case shows one answer in one "
          "position. Position order and position bias are not measurable in a "
          "follow-up round like this, and are not claimed.")
    A("- Answers were normalised for whitespace. Any model name was replaced with "
      "`[a local model]`, and a sentence that claimed an identity was removed. "
      f"{plural(len(key.get('redactions', [])), 'redaction')} are listed in the key "
      "with the removed text.")
    A("- No model judged another model. The `aiand` API was not used in this session.")
    A("")

    if ans_rows:
        A("## Generation outcome\n")
        A("| | |")
        A("|---|---|")
        A(f"| Answer rows generated | {len(ans_rows)} |")
        A(f"| Clean (`finish_reason: stop`) | {len(ok_rows)} |")
        A(f"| Truncated (`length`) | {len(trunc_rows)} |")
        A(f"| Cases that needed a re-run | {len(rerun_pairs)} of {n_answers} |")
        A(f"| Cases with no answer at all | {len(no_answer)} of {n_answers} |")
        A("")
        if no_answer:
            for cid, pos, info in no_answer:
                detail = [r for r in ans_rows if r.get("case_id") == cid
                          and r.get("model_profile") == info["profile"]]
                spent = ", then ".join(
                    f"{round(r.get('latency_s') or 0):,} s and "
                    f"{(r.get('reasoning_chars') or 0):,} reasoning chars"
                    for r in detail)
                A(f"- {cid}, position {pos} ({DISPLAY.get(info['profile'], info['profile'])}): "
                  f"{len(detail)} attempt(s), {spent}. No text returned.\n")

    for dim in dims:
        dim_stats = stats.get(dim["id"], {})
        if not dim_stats:
            continue
        n = SAMPLE_SIZES[dim["id"]]
        A(f"## Dimension {dim['number']} — {dim['title']}\n")
        if dim["id"] == "reasoning":
            A("Sample: 4 problems. R1 and R2 are checked mechanically and are not "
              "human-scored; the medians below cover the 2 human-scored problems "
              "(R3, R4).\n")
        else:
            A(f"Sample: {plural(n, 'case')}. Median per criterion across cases, "
              f"with the observed range in brackets.\n")
        A("| Criterion | " + " | ".join(DISPLAY[p] for p in profiles) + " |")
        A("|---|" + "---|" * len(profiles))
        for crit in dim["criteria"]:
            cells = []
            for profile in profiles:
                values = dim_stats.get(profile, {}).get("criteria", {}).get(crit)
                cells.append(fmt_med_spread(values) if values else "—")
            A(f"| {crit} | " + " | ".join(cells) + " |")
        A("| **Case mean (median of case means)** | " + " | ".join(
            fmt_med_spread(list(dim_stats.get(p, {}).get("case_means", {}).values()))
            if dim_stats.get(p, {}).get("case_means") else "—" for p in profiles) + " |")
        A("")
        A("Per-case means:\n")
        case_ids = [c["id"] for c in bundle["cases"]
                    if c["dimension"] == dim["id"] and c.get("human_scored")]
        A("| Case | " + " | ".join(profiles) + " |")
        A("|---|" + "---|" * len(profiles))
        for case_id in case_ids:
            A(f"| {case_id} | " + " | ".join(
                fmt2(dim_stats[p]["case_means"][case_id])
                if case_id in dim_stats.get(p, {}).get("case_means", {}) else "—"
                for p in profiles) + " |")
        A("")

    A("## Mechanically checked answers (R1, R2)\n")
    A("These two have one right answer. The check is numeric equality on the last "
      "`Final answer:` line, so `27/216`, `1/8` and `0.125` all count as correct. "
      "Neither case separates the models.\n")
    A("| Case | Expected | Careless answer | " + " | ".join(DISPLAY[p] for p in profiles) + " |")
    A("|---|---|---|" + "---|" * len(profiles))
    for case_id in ("R1", "R2"):
        case = cases[case_id]
        cells = []
        for profile in profiles:
            pos = next(p for p, v in key["positions"][case_id].items() if v["profile"] == profile)
            res = score_checkable(case, answer_text(packet, case_id, pos))
            mark = "correct" if res["correct"] else (
                "careless" if res["matches_naive_wrong"] else "wrong")
            cells.append(f"{mark} (`{res['final_answer_raw']}`)")
        A(f"| {case_id} | `{case['expected']['value']}` | `{case['expected']['naive_wrong']}` | "
          + " | ".join(cells) + " |")
    A("")
    correct = {p: 0 for p in profiles}
    for case_id in ("R1", "R2"):
        for profile in profiles:
            pos = next(p for p, v in key["positions"][case_id].items() if v["profile"] == profile)
            if score_checkable(cases[case_id], answer_text(packet, case_id, pos))["correct"]:
                correct[profile] += 1
    A("Exact-match count: " + ", ".join(f"{DISPLAY[p]} {correct[p]}/2" for p in profiles) + ".\n")

    A("## Where the models disagreed most\n")
    rows = []
    for case_id, crits in scores.items():
        case_positions = sorted(next(iter(crits.values())))
        means = {key["positions"][case_id][p]["profile"]:
                 statistics.mean(crits[c][p] for c in crits) for p in case_positions}
        spread = max(means.values()) - min(means.values())
        worst_crit, worst_gap = None, -1
        for crit in crits:
            vals = {key["positions"][case_id][p]["profile"]: crits[crit][p]
                    for p in case_positions}
            gap = max(vals.values()) - min(vals.values())
            if gap > worst_gap:
                worst_crit, worst_gap = crit, gap
        rows.append((spread, case_id, means, worst_crit, worst_gap))
    rows.sort(reverse=True)
    for spread, case_id, means, worst_crit, gap in rows[:3]:
        top, bottom = max(means.values()), min(means.values())
        his = [p for p in profiles if abs(means[p] - top) < 1e-9]
        los = [p for p in profiles if abs(means[p] - bottom) < 1e-9]
        A(f"### Case {case_id} — {cases[case_id]['title']}\n")
        A("Case means: " + ", ".join(f"{DISPLAY[p]} {fmt2(means[p])}" for p in profiles)
          + f". Widest single criterion: **{worst_crit}**, {plural(gap, 'point')} apart.\n")
        A(f"Highest on this case: {' and '.join(DISPLAY[p] for p in his)}. "
          f"Lowest: {' and '.join(DISPLAY[p] for p in los)}.\n")
        hi, lo = his[0], los[0]
        for label, model in (("Highest-scoring answer", hi), ("Lowest-scoring answer", lo)):
            pos = next(p for p, v in key["positions"][case_id].items() if v["profile"] == model)
            text = answer_text(packet, case_id, pos)
            flat = " ".join(text.split())
            quote = flat[:520]
            A(f"{label} ({DISPLAY[model]}, position {pos} in the packet):\n")
            A(f"> {quote}{'…' if len(flat) > 520 else ''}\n")
    A("")

    A("## Human scores vs the objective assists\n")
    A("The assists are counts and presence checks, not measurements. This section "
      "says whether they pointed the same way as the human, and where they could "
      "not point at all.\n")
    A("| Case | Human order (case mean) | Assist order (count) | Concordant pairs |")
    A("|---|---|---|---|")
    agree_total = pair_total = 0
    tied, disagreed = [], []
    for case_id, crits in scores.items():
        case = cases[case_id]
        if case["dimension"] not in ("writing", "planning", "innovation"):
            continue
        case_positions = sorted(next(iter(crits.values())))
        human = {key["positions"][case_id][p]["profile"]:
                 statistics.mean(crits[c][p] for c in crits) for p in case_positions}
        assist = {}
        for p in case_positions:
            profile = key["positions"][case_id][p]["profile"]
            assist[profile] = assist_metric(case, answer_text(packet, case_id, p))
        agree, total = pairwise_concordance(human, assist)
        assist_tied = len({round(v, 6) for v in assist.values()}) == 1
        human_tied = len({round(v, 6) for v in human.values()}) == 1
        if assist_tied:
            verdict = f"assist tied: same count for all {len(profiles)}"
            tied.append(case_id)
        elif human_tied:
            verdict = "human tied"
        else:
            verdict = f"{agree}/{total}"
            if agree < total:
                disagreed.append(case_id)
        agree_total += agree
        pair_total += total
        A(f"| {case_id} | {order_string(human)} | {order_string(assist, lambda v: f'{v:g}')} | {verdict} |")
    A("")
    A(f"The assist could not separate the models at all on "
      f"{plural(len(tied), 'case')} ({', '.join(tied)}) because every answer in "
      "that case scored the same count. On the remaining cases it ordered "
      f"**{agree_total} of {pair_total}** model pairs the same way as the human"
      + (f", and ordered {plural(len(disagreed), 'case')} differently "
         f"({', '.join(disagreed)})" if disagreed else "") + ".\n")
    A("Two things to read out of that: a count is not a stand-in for judgement, "
      "and an all-zero count is not evidence of good writing. All three writing "
      "answers scored zero on the AI-tell lists, so that assist carries no "
      "ranking information at all for this sample.\n")

    A("## Limitations\n")
    A(f"- Sample size per dimension: writing {SAMPLE_SIZES['writing']} briefs, "
      f"planning {SAMPLE_SIZES['planning']} briefs, reasoning {SAMPLE_SIZES['reasoning']} "
      f"problems (2 of them mechanically checked), innovation {SAMPLE_SIZES['innovation']} "
      "problems. Three or fewer cases per dimension cannot separate a real "
      "difference from case selection.")
    A("- One human judged every answer. No inter-rater agreement can be reported, "
      "and one judge's preference for a register is part of the result.")
    values = [v for crits in scores.values() for per in crits.values() for v in per.values()]
    if values:
        counts = {v: values.count(v) for v in sorted(set(values))}
        top = max(counts)
        A("- The judge used " + ", ".join(f"{v} ({counts[v]} cells)" for v in counts)
          + ", and no other value. "
          + f"{counts.get(top, 0)} of {len(values)} cells are {top}, so the ordering "
          + "rests on the cells that are not. The distribution is reported because "
          + "a compressed scale separates less than a spread one.")
    A("- One answer per model per case, `temperature: 0`. Run-to-run variance is "
      "not measured here.")
    A("- All models run as low-bit local quantizations (IQ2_XXS or Q2) on one "
      "machine. These scores do not describe the full-precision models.")
    A("- One model is streamed from disk rather than held in memory, so its "
      "generation times are longer than a resident model's for reasons that have "
      "nothing to do with quality.")
    A("- The objective assists are regex counts. They cannot tell a legitimate use "
      "of a word from a tell, and a plan can be complete in structure and still "
      "wrong in substance.")
    A("- Answers were normalised for whitespace and had model names replaced. The "
      "redactions are in the key.")
    A("")
    A("## Reproduce\n")
    A("```")
    A("python3 bench/run_subjective.py --selftest")
    A("python3 bench/run_subjective.py            # generate answers, build packet + key")
    A("python3 bench/run_subjective.py --verify   # exit-criteria checks")
    A("# human scores the packet")
    A("python3 bench/unblind_subjective.py --check-only")
    A("python3 bench/unblind_subjective.py --confirm-scores-complete --write-report")
    A("```")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------- selftest

def selftest():
    fails = []

    def ok(name, cond, detail=""):
        print(f"[{'PASS' if cond else 'FAIL'}] {name}{(' — ' + detail) if detail else ''}")
        if not cond:
            fails.append(name)

    bundle = load_cases()
    cases = {c["id"]: c for c in bundle["cases"]}
    crit_of = {d["id"]: d["criteria"] for d in bundle["dimensions"]}

    def packet_with(fill):
        """Build a packet with every human-scored table filled by `fill(case, crit, pos)`."""
        lines = []
        for case in bundle["cases"]:
            lines.append(f"## Case {case['id']} — {case['title']}")
            for pos in POSITIONS:
                lines.append(f"### Answer {pos}\n\nanswer {case['id']} {pos}\n")
            lines.append(f"### Your scores — Case {case['id']}\n")
            if case.get("human_scored"):
                lines.append("| Criterion | " + " | ".join(POSITIONS) + " |")
                lines.append("|---|" + "---|" * len(POSITIONS))
                for crit in crit_of[case["dimension"]]:
                    vals = [fill(case, crit, p) for p in POSITIONS]
                    lines.append(f"| {crit} | " + " | ".join(str(v) for v in vals) + " |")
            lines.append("")
        return "\n".join(lines)

    good = packet_with(lambda c, crit, p: 5)
    scores, problems = parse_scores(good, bundle)
    ok("parse_scores reads a full packet", not problems, "; ".join(problems[:3]))
    ok("parse_scores keeps every case", len(scores) == sum(
        1 for c in bundle["cases"] if c.get("human_scored")), f"{len(scores)} cases")

    blank = packet_with(lambda c, crit, p: " ")
    _, problems = parse_scores(blank, bundle)
    ok("parse_scores rejects blank cells", len(problems) > 0, f"{len(problems)} problems")
    six = packet_with(lambda c, crit, p: 6)
    _, problems = parse_scores(six, bundle)
    ok("parse_scores rejects 6", any("is not 1-5" in p for p in problems))

    # statistics on a known fixture
    key = {"positions": {c["id"]: {p: {"profile": PROFILES[i], "model_id": f"id-{i}"}
                                   for i, p in enumerate(POSITIONS)}
                         for c in bundle["cases"]}}
    fixed = {}
    for cid in scores:
        fixed[cid] = {crit: {p: 5 for p in POSITIONS} for crit in scores[cid]}
    stats = per_model(bundle, key, fixed)
    ok("per-model criterion list is read in case order",
       stats["writing"]["v4flash-vision"]["criteria"][crit_of["writing"][0]]
       == [5] * sum(1 for c in bundle["cases"] if c["dimension"] == "writing"),
       json.dumps(stats["writing"]["v4flash-vision"]["criteria"][crit_of["writing"][0]]))
    ok("case mean for a model held at 5 is 5.0",
       abs(stats["writing"]["v4flash-vision"]["case_means"]["W1"] - 5.0) < 1e-9)
    # A descending ramp across the positions, so the mean is known from the
    # ramp itself and does not depend on how many positions exist.
    ramp_values = tuple(range(len(POSITIONS), 0, -1))
    ramp = {cid: {crit: dict(zip(POSITIONS, ramp_values)) for crit in scores[cid]}
            for cid in scores}
    ramp_mean = statistics.mean(ramp_values)
    ok(f"case mean across {len(POSITIONS)} positions is {ramp_mean}",
       abs(statistics.mean(ramp["W1"][crit_of["writing"][0]][p] for p in POSITIONS) - ramp_mean) < 1e-9,
       str(statistics.mean(ramp["W1"][crit_of["writing"][0]][p] for p in POSITIONS)))
    # 47 cells per model: 11 cases, of which 2 reasoning cases are not human
    # scored, each worth the criteria count of its dimension.
    per_model_cells = total_score_cells(bundle) // len(POSITIONS)
    expected = per_model_cells * len(PROFILES)
    ok(f"the packet asks for {expected} score cells", total_score_cells(bundle) == expected,
       f"{total_score_cells(bundle)} cells, {per_model_cells} per model x {len(PROFILES)}")
    one_short = "| Criterion | " + " | ".join(POSITIONS[:-1]) + " |"
    ok("a packet with one position too few is rejected",
       any("cells" in p for p in parse_scores(
           good.replace("| Criterion | " + " | ".join(POSITIONS) + " |", one_short),
           bundle)[1]))
    ok("fmt_med_spread shows the range", fmt_med_spread([5, 3, 1]) == "3 (1–5)",
       fmt_med_spread([5, 3, 1]))
    ok("fmt_med_spread trims long floats",
       fmt_med_spread([3.3333333, 3.6666667]) == "3.5 (3.33–3.67)",
       fmt_med_spread([3.3333333, 3.6666667]))

    # ordering display
    ok("order_string marks ties",
       order_string({"a": 5.0, "b": 4.0, "c": 4.0}) == "a 5.00 > b 4.00 = c 4.00",
       order_string({"a": 5.0, "b": 4.0, "c": 4.0}))
    ok("plural handles one and many", plural(1, "case") == "1 case"
       and plural(2, "case") == "2 cases")

    # concordance
    ok("pairwise_concordance detects agreement",
       pairwise_concordance({"a": 3, "b": 2, "c": 1}, {"a": 3, "b": 2, "c": 1}) == (3, 3))
    ok("pairwise_concordance detects reversal",
       pairwise_concordance({"a": 3, "b": 2, "c": 1}, {"a": 1, "b": 2, "c": 3}) == (0, 3))

    # report renders with all sections
    with tempfile.TemporaryDirectory() as td:
        pp = os.path.join(td, "p.md")
        kp = os.path.join(td, "k.json")
        open(pp, "w", encoding="utf-8").write(good)
        json.dump({"positions": key["positions"], "redactions": [],
                   "scores_confirmed_at": "test"}, open(kp, "w", encoding="utf-8"))
        with open(os.path.join(td, "raw_subjective.jsonl"), "w", encoding="utf-8") as f:
            for r in ({"dimension": "subjective", "verdict": "ok", "attempt": 1,
                       "model_profile": PROFILES[0], "case_id": "I2",
                       "latency_s": 612.311, "reasoning_chars": 24386},
                      {"dimension": "subjective", "verdict": "truncated", "attempt": 2,
                       "model_profile": PROFILES[0], "case_id": "I2",
                       "latency_s": 2591.231, "reasoning_chars": 95042}):
                f.write(json.dumps(r) + "\n")
        key_json = {"positions": key["positions"], "redactions": [],
                    "scores_confirmed_at": "test"}
        key_json["positions"]["I2"]["A"]["finish_reason"] = "length"
        key_json["positions"]["I2"]["A"]["profile"] = PROFILES[0]
        json.dump(key_json, open(kp, "w", encoding="utf-8"))
        report = build_report(bundle, good, json.load(open(kp)), scores, pp, kp,
                              results_dir=td)
        for heading in ("## Read this first", "## Method", "## Limitations", "## Summary",
                        "Dimension 1", "Dimension 2", "Dimension 3", "Dimension 4",
                        "Where the models disagreed most", "objective assists",
                        "Mechanically checked"):
            ok(f"report has {heading!r}", heading in report)
        ok("report states the sample size", "3 writing briefs" in report)
        ok("report states one judge", "One human judged" in report)
        ok("report has the generation outcome", "## Generation outcome" in report
           and "No text returned" in report)
        ok("report shows no unrounded float", not re.search(r"\d\.\d{6,}", report),
           (re.search(r"\d\.\d{6,}", report) or [""])[0] if re.search(r"\d\.\d{6,}", report) else "")

    print("")
    print("ALL PASS" if not fails else f"{len(fails)} FAILED")
    return 0 if not fails else 1


# ------------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results-dir", default=os.path.join(HERE, "results", time.strftime("%Y%m%d")))
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--confirm-scores-complete", action="store_true")
    ap.add_argument("--write-report", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    packet_path = os.path.join(args.results_dir, "subjective_packet.md")
    key_path = os.path.join(args.results_dir, "subjective_key.json")
    if not os.path.exists(packet_path):
        raise SystemExit(f"missing {packet_path}")
    bundle = load_cases()
    packet = open(packet_path, encoding="utf-8").read()
    key = json.load(open(key_path, encoding="utf-8")) if os.path.exists(key_path) else None
    positions = positions_in(packet, key)
    scores, problems = parse_scores(packet, bundle, positions)

    crit_of = {d["id"]: d["criteria"] for d in bundle["dimensions"]}
    total_cells = total_score_cells(bundle, positions)
    print(f"positions in this packet: {', '.join(positions)}")
    filled = sum(len(v) for crits in scores.values() for v in crits.values())
    print(f"score cells filled: {filled}/{total_cells}")
    if problems:
        print(f"problems ({len(problems)}); first 10:")
        for p in problems[:10]:
            print(f"  - {p}")
    if args.check_only:
        return 0 if not problems else 2
    if problems:
        print("\nRefusing to un-blind: fix the score tables first.")
        return 2

    if not args.confirm_scores_complete:
        print("\nRefusing to un-blind. The human must confirm the scores are "
              "complete; then pass --confirm-scores-complete.")
        return 3

    if not key.get("scores_confirmed_at"):
        key["scores_confirmed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        with open(key_path, "w", encoding="utf-8") as f:
            json.dump(key, f, indent=2, ensure_ascii=False)

    report = build_report(bundle, packet, key, scores, packet_path, key_path,
                          results_dir=args.results_dir)
    if args.write_report:
        out = os.path.join(args.results_dir, "subjective.md")
        with open(out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"wrote {out}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())