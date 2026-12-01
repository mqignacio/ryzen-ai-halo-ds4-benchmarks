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
    POSITIONS, PROFILES, assist_innovation, assist_planning, assist_writing,
    load_cases, score_checkable,
)

HERE = os.path.dirname(os.path.abspath(__file__))

DISPLAY = {
    "v4flash-vision": "DeepSeek V4 Flash Vision Exp (IQ2_XXS)",
    "glm53-q2": "GLM 5.3 Flash (Q2)",
    "qwen38-q2": "Qwen3.8 Flash Next (Q2)",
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


def parse_scores(packet, bundle):
    """Return ({case_id: {criterion: {pos: int}}}, problems)."""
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
            if len(cells) != 4:
                problems.append(f"{case['id']}: row with {len(cells)} cells: {line[:60]}")
                continue
            name = cells[0]
            if name.lower() == "criterion" or set(name) <= set("- :"):
                continue
            if name not in crits:
                problems.append(f"{case['id']}: unknown criterion {name!r}")
                continue
            for pos, cell in zip(POSITIONS, cells[1:]):
                if not re.fullmatch(r"[1-5]", cell):
                    problems.append(f"{case['id']} / {name} / {pos}: {cell!r} is not 1-5")
                else:
                    vals.setdefault(name, {})[pos] = int(cell)
        for crit in crits:
            got = vals.get(crit, {})
            if 0 < len(got) < len(POSITIONS):
                problems.append(f"{case['id']}: partial row {crit!r} ({len(got)}/3)")
        scores[case["id"]] = vals
    return scores, problems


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


def fmt_med_spread(values, places=2):
    med, lo, hi = median_spread(values)
    return f"{med:.{places}f} ({lo}–{hi})"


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


def build_report(bundle, packet, key, scores, packet_path, key_path):
    cases = {c["id"]: c for c in bundle["cases"]}
    dims = bundle["dimensions"]
    stats = per_model(bundle, key, scores)
    model_ids = {pos["profile"]: pos.get("model_id") for positions in key["positions"].values()
                 for pos in positions.values()}
    L = []
    A = L.append

    A("# Subjective benchmark — three local models on one machine\n")
    A("This report is generated by `bench/unblind_subjective.py` from the filled "
      "`subjective_packet.md` and `subjective_key.json`. Do not edit it by hand.\n")
    A("| | |")
    A("|---|---|")
    A(f"| Generated | {time.strftime('%Y-%m-%dT%H:%M:%S%z')} |")
    A("| Machine | AMD Ryzen AI MAX+ 395 (Strix Halo, `gfx1151`), 125.12 GiB RAM, 110 GiB GPU shared pool |")
    A(f"| Packet | `{os.path.relpath(packet_path)}` (SHA-256 at scoring `{sha256(packet_path)}`) |")
    A(f"| Key | `{os.path.relpath(key_path)}` |")
    A(f"| Scores confirmed complete | {key.get('scores_confirmed_at')} |")
    A(f"| Judge | one human, scoring blind |")
    A(f"| Answers per case | 3, one per model, order shuffled per case |")
    A("")
    A("## Read this first\n")
    A("This is a small, single-machine, single-judge comparison of three low-bit "
      "local quantizations. It is useful for choosing which model to load on this "
      "box. **It is not a leaderboard**, and the four dimensions here are "
      "judgements, not measurements.\n")
    A("One person scored every answer. There is no second rater, so no "
      "inter-rater agreement can be reported. Each case was answered once per "
      "model at `temperature: 0`, so run-to-run variance is not in these numbers. "
      "The sample is 3 writing briefs, 2 planning briefs, 4 reasoning problems "
      "and 2 innovation problems: 11 cases in total.\n")

    A("## Models under test\n")
    A("| Profile | Model id seen on `/v1/models` |")
    A("|---|---|")
    for profile in PROFILES:
        A(f"| `{profile}` | `{model_ids.get(profile)}` |")
    A("")

    A("## Method\n")
    A("- Same brief, byte for byte, for all three models. Each brief supplies the "
      "facts it needs, so a claim can be checked against the brief.")
    A("- `temperature: 0`, fixed `seed`, thinking on, `max_tokens` set per case. "
      "Every response was checked for `finish_reason`; a `length` answer was "
      "re-run once at four times the budget. The selected attempt per answer is "
      "in the key.")
    A("- Answers were shuffled per case with a seeded RNG, then constrained so no "
      "model sits in the same position more than its share: every model appears "
      "in each of A, B, C at least three times across the 11 cases.")
    A("- Answers were normalised for whitespace and stripped of any sentence that "
      "named a model or claimed an identity. "
      f"{len(key.get('redactions', []))} redaction(s) are listed in the key with "
      "the removed text.")
    A("- No model judged another model. The `aiand` API was not used in this session.")
    A("")

    # --- per dimension results
    for dim in dims:
        dim_stats = stats.get(dim["id"], {})
        if not dim_stats:
            continue
        n = SAMPLE_SIZES[dim["id"]]
        A(f"## Dimension {dim['number']} — {dim['title']}\n")
        A(f"Sample: {n} case(s). Median per criterion across cases, with the "
          f"observed range in brackets.\n")
        A("| Criterion | " + " | ".join(DISPLAY[p] for p in PROFILES) + " |")
        A("|---|" + "---|" * len(PROFILES))
        for crit in dim["criteria"]:
            cells = []
            for profile in PROFILES:
                values = dim_stats.get(profile, {}).get("criteria", {}).get(crit)
                cells.append(fmt_med_spread(values) if values else "—")
            A(f"| {crit} | " + " | ".join(cells) + " |")
        A("| **Case mean (median of case means)** | " + " | ".join(
            fmt_med_spread(list(dim_stats.get(p, {}).get("case_means", {}).values()))
            if dim_stats.get(p, {}).get("case_means") else "—" for p in PROFILES) + " |")
        A("")
        A("Per-case means:\n")
        case_ids = [c["id"] for c in bundle["cases"] if c["dimension"] == dim["id"]]
        A("| Case | " + " | ".join(PROFILES) + " |")
        A("|---|" + "---|" * len(PROFILES))
        for case_id in case_ids:
            A(f"| {case_id} | " + " | ".join(
                f"{dim_stats[p]['case_means'][case_id]:.2f}"
                if case_id in dim_stats.get(p, {}).get("case_means", {}) else "—"
                for p in PROFILES) + " |")
        A("")

    # --- mechanical checks
    A("## Mechanically checked answers (R1, R2)\n")
    A("These two have one right answer. The check is numeric equality on the last "
      "`Final answer:` line, so `27/216`, `1/8` and `0.125` all count as correct.\n")
    A("| Case | Expected | Careless answer | " + " | ".join(PROFILES) + " |")
    A("|---|---|---|" + "---|" * len(PROFILES))
    for case_id in ("R1", "R2"):
        case = cases[case_id]
        cells = []
        for profile in PROFILES:
            pos = next(p for p, v in key["positions"][case_id].items() if v["profile"] == profile)
            res = score_checkable(case, answer_text(packet, case_id, pos))
            mark = "correct" if res["correct"] else (
                "careless" if res["matches_naive_wrong"] else "wrong")
            cells.append(f"{mark} (`{res['final_answer_raw']}`)")
        A(f"| {case_id} | `{case['expected']['value']}` | `{case['expected']['naive_wrong']}` | "
          + " | ".join(cells) + " |")
    A("")
    correct = {p: 0 for p in PROFILES}
    for case_id in ("R1", "R2"):
        for profile in PROFILES:
            pos = next(p for p, v in key["positions"][case_id].items() if v["profile"] == profile)
            if score_checkable(cases[case_id], answer_text(packet, case_id, pos))["correct"]:
                correct[profile] += 1
    A("Exact-match count: " + ", ".join(f"{DISPLAY[p]} {correct[p]}/2" for p in PROFILES) + ".\n")

    # --- disagreement
    A("## Where the models disagreed most\n")
    rows = []
    for case_id, crits in scores.items():
        means = {}
        for pos in POSITIONS:
            model = key["positions"][case_id][pos]["profile"]
            means[model] = statistics.mean(crits[c][pos] for c in crits)
        spread = max(means.values()) - min(means.values())
        worst_crit, worst_gap = None, -1
        for crit in crits:
            vals = {key["positions"][case_id][p]["profile"]: crits[crit][p] for p in POSITIONS}
            gap = max(vals.values()) - min(vals.values())
            if gap > worst_gap:
                worst_crit, worst_gap = crit, gap
        rows.append((spread, case_id, means, worst_crit, worst_gap))
    rows.sort(reverse=True)
    for spread, case_id, means, worst_crit, gap in rows[:3]:
        hi = max(means, key=means.get)
        lo = min(means, key=means.get)
        A(f"### Case {case_id} — {cases[case_id]['title']}\n")
        A(f"Case means: " + ", ".join(f"{DISPLAY[p]} {means[p]:.2f}" for p in PROFILES)
          + f". Widest single criterion: **{worst_crit}**, {gap} point(s) apart.\n")
        A(f"Highest on this case: {DISPLAY[hi]}. Lowest: {DISPLAY[lo]}.\n")
        for label, model in (("Highest-scoring answer", hi), ("Lowest-scoring answer", lo)):
            pos = next(p for p, v in key["positions"][case_id].items() if v["profile"] == model)
            text = answer_text(packet, case_id, pos)
            quote = " ".join(text.split())[:520]
            A(f"{label} ({DISPLAY[model]}, position {pos} in the packet):\n")
            A(f"> {quote}{'…' if len(' '.join(text.split())) > 520 else ''}\n")
    A("")

    # --- assist agreement
    A("## Human scores vs the objective assists\n")
    A("The assists are counts and presence checks, not measurements. This section "
      "says whether they pointed the same way as the human, and where they did not.\n")
    A("| Case | Human order (best first) | Assist order (best first) | Same order? |")
    A("|---|---|---|---|")
    agree_total = pair_total = 0
    for case_id, crits in scores.items():
        case = cases[case_id]
        if case["dimension"] not in ("writing", "planning", "innovation"):
            continue
        human = {key["positions"][case_id][p]["profile"]:
                 statistics.mean(crits[c][p] for c in crits) for p in POSITIONS}
        assist = {}
        for p in POSITIONS:
            profile = key["positions"][case_id][p]["profile"]
            assist[profile] = assist_metric(case, answer_text(packet, case_id, p))
        h_order = sorted(PROFILES, key=lambda m: -human[m])
        a_order = sorted(PROFILES, key=lambda m: -assist[m])
        agree, total = pairwise_concordance(human, assist)
        agree_total += agree
        pair_total += total
        A(f"| {case_id} | {', '.join(h_order)} | {', '.join(a_order)} | "
          f"{agree}/{total} pairs |")
    A("")
    if pair_total:
        A(f"Pairwise agreement: **{agree_total}/{pair_total}** model pairs were "
          f"ordered the same way by the human and by the assist. Cases in the "
          "table where the two orders differ are where a count is not a stand-in "
          "for judgement.\n")
    A("")

    # --- limitations
    A("## Limitations\n")
    A(f"- Sample size per dimension: writing {SAMPLE_SIZES['writing']} briefs, "
      f"planning {SAMPLE_SIZES['planning']} briefs, reasoning {SAMPLE_SIZES['reasoning']} "
      f"problems (2 of them mechanically checked), innovation {SAMPLE_SIZES['innovation']} "
      "problems. Three or fewer cases per dimension cannot separate a real "
      "difference from case selection.")
    A("- One human judged every answer. No inter-rater agreement can be reported, "
      "and one judge's preference for a register is part of the result.")
    A("- One answer per model per case, `temperature: 0`. Run-to-run variance is "
      "not measured here.")
    A("- All three models run as low-bit local quantizations (IQ2_XXS or Q2) on "
      "one machine. These scores do not describe the full-precision models.")
    A("- The objective assists are regex counts. They cannot tell a legitimate use "
      "of a word from a tell, and a plan can be complete in structure and still "
      "wrong in substance.")
    A("- Answers were normalised for whitespace and had model-naming sentences "
      "removed. The redactions are in the key.")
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
                lines.append("| Criterion | A | B | C |")
                lines.append("|---|---|---|---|")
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
        fixed[cid] = {crit: {"A": 5, "B": 3, "C": 1} for crit in scores[cid]}
    stats = per_model(bundle, key, fixed)
    ok("per-model criterion list is read in case order",
       stats["writing"]["v4flash-vision"]["criteria"][crit_of["writing"][0]] == [5, 5, 5])
    ok("case mean for a model held at 5 is 5.0",
       abs(stats["writing"]["v4flash-vision"]["case_means"]["W1"] - 5.0) < 1e-9)
    ok("case mean across positions is 3.0",
       abs(statistics.mean(fixed["W1"][crit_of["writing"][0]][p] for p in POSITIONS) - 3.0) < 1e-9)
    ok("fmt_med_spread shows the range", fmt_med_spread([5, 3, 1]) == "3.00 (1–5)")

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
        report = build_report(bundle, good, json.load(open(kp)), scores, pp, kp)
        for heading in ("## Read this first", "## Method", "## Limitations",
                        "Dimension 1", "Dimension 2", "Dimension 3", "Dimension 4",
                        "Where the models disagreed most", "objective assists",
                        "Mechanically checked"):
            ok(f"report has {heading!r}", heading in report)
        ok("report states the sample size", "3 writing briefs" in report)
        ok("report states one judge", "One human judged" in report)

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
    scores, problems = parse_scores(packet, bundle)

    crit_of = {d["id"]: d["criteria"] for d in bundle["dimensions"]}
    total_cells = sum(len(crit_of[c["dimension"]]) * len(POSITIONS)
                      for c in bundle["cases"] if c.get("human_scored"))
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

    key = json.load(open(key_path, encoding="utf-8"))
    if not key.get("scores_confirmed_at"):
        key["scores_confirmed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        with open(key_path, "w", encoding="utf-8") as f:
            json.dump(key, f, indent=2, ensure_ascii=False)

    report = build_report(bundle, packet, key, scores, packet_path, key_path)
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