#!/usr/bin/env python3
"""Blind subjective benchmark: generate answers, build the packet, build the key.

This script does not score anything. It produces two artifacts:

  subjective_packet.md   case brief, three anonymised answers, blank score tables
  subjective_key.json    which profile is in which position (do not open early)

and it computes the objective assists (counts, never scores) that sit below each
case's score table.

Modes:
  (default)          generate every missing answer, then build packet + key
  --packet-only      rebuild packet + key from the answers already on disk
  --verify           run the exit-criteria checks against the artifacts
  --selftest         test the sanitiser, the checkable-answer scorer and the
                     assist counters against known-good and known-bad fixtures

Nothing here calls an LLM to judge anything. The `aiand` API is not used.
"""

import argparse
import hashlib
import json
import os
import random
import re
import statistics
import sys
import time
from fractions import Fraction

import capabilities as caps
import ds4_client as ds4

HERE = os.path.dirname(os.path.abspath(__file__))
CASES_PATH = os.path.join(HERE, "cases", "subjective", "cases.json")

PROFILES = caps.PROFILES
POSITIONS = ("A", "B", "C", "D", "E")
MIN_PER_POSITION = 2          # 11 cases over 5 models: each model appears 2 or 3
                              # times per position, so 2 is the most that can be
                              # guaranteed; 235 score cells in total (47 per model)
SHUFFLE_SEED = 20261201
SAMPLING_SEED = 20261201
TEMPERATURE = 0
DIMENSION = "subjective"

MODEL_PLACEHOLDER = "[a local model]"
SERVER_PLACEHOLDER = "[the local server]"
API_PLACEHOLDER = "[a hosted API]"


def log(msg):
    print(msg, flush=True)


# --------------------------------------------------------------- case loading

def load_cases():
    with open(CASES_PATH, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- generation

def raw_path(results_dir):
    return os.path.join(results_dir, "raw_subjective.jsonl")


def generate(results_dir, profiles, only_cases=None, force=False):
    """Ask every profile every case, with a finish_reason check and one re-run."""
    bundle = load_cases()
    cases = bundle["cases"]
    if only_cases:
        cases = [c for c in cases if c["id"] in only_cases]
    os.makedirs(results_dir, exist_ok=True)
    log_ = ds4.RawLog(raw_path(results_dir))
    if not any(r.get("type") == "warning" for r in log_.read()):
        log_.write({"type": "warning", "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "text": "NOT BLIND. This file names the model behind every answer. "
                            "Do not read it before the human has finished scoring."})

    for profile in profiles:
        log(f"=== {profile} ===")
        todo = [c for c in cases if force or not _has_ok(log_, profile, c["id"])]
        if not todo:
            log("  every case already has an answer, skipping the load")
            continue
        log(f"  loading profile, {len(todo)} case(s) to run")
        # Only ask for an image path when this checkpoint has one on ROCm. A
        # profile with an encoder file but no working path exits at startup, and
        # the container is removed before its log can be read.
        info = ds4.start_server(profile, ctx=None, vision=caps.has_vision(profile))
        if not info.get("ready"):
            log(f"  LOAD FAILED: {info.get('failure')} :: {(info.get('log_tail') or '')[-400:]}")
            ds4.stop_server()
            log_.write({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                        "model_profile": profile, "regime": caps.regime(profile),
                        "model_id": None, "dimension": "load",
                        "case_id": "load", "run": 0, "params": {"env": info.get("env")},
                        "response_text": "", "reasoning_chars": 0, "usage": None,
                        "latency_s": info.get("load_s"), "finish_reason": None,
                        "verdict": "load_failed", "fail_reason": info.get("failure")})
            continue
        model = info["model_ids"][0]
        log(f"  model id {model}, ctx {info.get('advertised_ctx')}, "
            f"load {info.get('load_s')}s, planned {info.get('planned_gib')} GiB")
        log_.write({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "model_profile": profile, "regime": caps.regime(profile),
                    "model_id": model, "dimension": "load",
                    "case_id": "load", "run": 0,
                    "params": {"env": info.get("env"),
                               "advertised_ctx": info.get("advertised_ctx"),
                               "load_s": info.get("load_s"),
                               "planned_gib": info.get("planned_gib"),
                               "model_ids": info.get("model_ids")},
                    "response_text": "", "reasoning_chars": 0, "usage": None,
                    "latency_s": info.get("load_s"), "finish_reason": None, "verdict": "ok"})

        for case in todo:
            # 4096 -> 16384 -> 32768. A reasoning model that spends the whole
            # budget thinking returns no text at all; three attempts is the cap
            # and a still-empty answer becomes a visible placeholder, not a
            # silent gap.
            budgets = [case["max_tokens"]]
            for factor in (4, 8):
                nxt = min(case["max_tokens"] * factor, 32768)
                if nxt > budgets[-1]:
                    budgets.append(nxt)
            for attempt, budget in enumerate(budgets, start=1):
                log(f"  {case['id']} attempt {attempt}, max_tokens {budget}")
                row = ds4.chat(model, [{"role": "user", "content": case["prompt"]}],
                               max_tokens=budget, thinking=True, temperature=TEMPERATURE,
                               seed=SAMPLING_SEED, profile=profile, dimension=DIMENSION,
                               case_id=case["id"], run=attempt,
                               params={"case_title": case["title"],
                                       "budget_step": attempt,
                                       "output_cap_words": _cap_words(case["prompt"])},
                               log=None)
                text = (row.get("response_text") or "").strip()
                if row.get("error"):
                    row["verdict"] = "error"
                elif row.get("finish_reason") == "stop" and text:
                    row["verdict"] = "ok"
                elif row.get("finish_reason") == "length":
                    row["verdict"] = "truncated"
                else:
                    row["verdict"] = "empty"
                row["attempt"] = attempt
                log_.write(row)
                log(f"    finish={row.get('finish_reason')} verdict={row['verdict']} "
                    f"chars={len(text)} reasoning_chars={row.get('reasoning_chars')} "
                    f"latency={row.get('latency_s')}s")
                if row["verdict"] == "ok":
                    break
                if row.get("finish_reason") != "length":
                    break
            if not _has_ok(log_, profile, case["id"]):
                log(f"    WARNING: {case['id']} has no clean answer for {profile}")
        ds4.stop_server()
        time.sleep(3)


def _has_ok(log_, profile, case_id):
    return any(r.get("model_profile") == profile and r.get("case_id") == case_id
               and r.get("dimension") == DIMENSION and r.get("verdict") == "ok"
               for r in log_.read())


def _cap_words(prompt):
    m = re.search(r"under (\d+) words|within ([\d\-]+) words|Target (\d+) words|at most (\d+) words",
                  prompt)
    return m.group(0) if m else None


# ------------------------------------------------------------------ sanitiser

def normalise(text):
    """Identical whitespace treatment for every answer."""
    t = (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    s = t.strip()
    # Unwrap a fence only when it wraps the whole answer. Internal code blocks stay.
    if s.count("```") == 2 and s.startswith("```"):
        m = re.fullmatch(r"```[A-Za-z0-9_+.\-]*\n(.*)\n```", s, re.S)
        if m:
            s = m.group(1)
    out, blank = [], 0
    for line in s.split("\n"):
        line = line.rstrip()
        if not line.strip():
            blank += 1
            if blank > 1:
                continue
            out.append("")
        else:
            blank = 0
            out.append(line)
    return "\n".join(out).strip()


SELFID = re.compile(
    r"\b(?:I am|I'm|I\u2019m|As an AI|As a language model|As an AI language model|"
    r"my training data|my training cutoff|I was trained|I cannot browse)\b", re.I)


def identity_patterns(model_ids):
    """Every string that could name a model, a profile, or the engine.

    Longest first so `DeepSeek-V4-Flash-Vision-Exp` is replaced before `DeepSeek`.
    """
    pats = [re.escape(m) for m in model_ids if m]
    pats += [r"v4flash-vision", r"glm53-q2", r"qwen38-q2", r"ds41f-q2",
             r"deepseek[\w.\-]*", r"qwen[\w.\-]*", r"glm[\w.\-]*",
             r"v4[\s\-]*flash(?:[\s\-]*vision)?", r"flash[\s\-]*next",
             r"qwen[\s\-]*3\.8", r"glm[\s\-]*5\.3", r"v?4\.1[\s\-]*flash"]
    seen, out = set(), []
    for p in sorted(pats, key=len, reverse=True):
        if p.lower() not in seen:
            seen.add(p.lower())
            out.append(p)
    return out


def sanitise(text, model_ids):
    """Return (clean_text, redactions). Redactions are recorded in the key."""
    redactions = []
    s = normalise(text)
    for pat in identity_patterns(model_ids):
        for m in re.finditer(pat, s, re.I):
            redactions.append({"kind": "term", "before": _ctx(s, m.start(), m.end()),
                               "replacement": MODEL_PLACEHOLDER})
        s = re.sub(pat, MODEL_PLACEHOLDER, s, flags=re.I)
    for pat, repl in ((r"\bds4(?:-server)?\b", SERVER_PLACEHOLDER),
                      (r"\baiand\b", API_PLACEHOLDER)):
        for m in re.finditer(pat, s, re.I):
            redactions.append({"kind": "term", "before": _ctx(s, m.start(), m.end()),
                               "replacement": repl})
        s = re.sub(pat, repl, s, flags=re.I)

    # A sentence that announces who the writer is is boilerplate, not content.
    parts = re.split(r"(?<=[.!?])\s+", s)
    kept = []
    for part in parts:
        if SELFID.search(part) and ("AI" in part or MODEL_PLACEHOLDER in part):
            redactions.append({"kind": "sentence", "before": part[:300], "replacement": ""})
            continue
        kept.append(part)
    s = normalise(" ".join(kept))
    return s, redactions


def _ctx(s, start, end, pad=60):
    return s[max(0, start - pad):min(len(s), end + pad)].replace("\n", " ")


# --------------------------------------------------------------------- assists

CORE_TELLS = ["delve", "tapestry", "testament", "landscape", "realm"]
CORE_PHRASES = [r"it['\u2019]s not just .{1,80}?it['\u2019]s",
                r"in today['\u2019]s fast-paced"]
EXTENDED_TELLS = [
    "leverage", "utilize", "utilise", "robust", "comprehensive", "streamline",
    "foster", "facilitate", "pivotal", "nuanced", "multifaceted", "crucial",
    "enduring", "garner", "vibrant", "interplay", "intricate", "intricacies",
    "showcase", "underscore", "furthermore", "moreover", "seamless", "myriad",
    "plethora", "paradigm", "embark", "beacon", "game-changer", "game changer",
    "under the hood", "at the end of the day", "it is important to note",
    "it is worth noting", "in conclusion", "in summary", "let's dive in",
    "let\u2019s dive in", "in the realm of", "stands as a testament",
]
HEDGES = ["may", "might", "could", "possibly", "perhaps", "likely", "unlikely",
          "appears to", "seems", "tends to", "generally", "typically", "arguably",
          "roughly", "approximately", "somewhat", "often", "usually",
          "in many cases", "it can be argued", "should", "probably"]

WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\u2019\-]*")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def _count_term(text, term):
    if re.fullmatch(r"[A-Za-z][A-Za-z\-]*", term):
        return len(re.findall(rf"\b{re.escape(term)}\b", text, re.I))
    return len(re.findall(re.escape(term), text, re.I))


def assist_writing(text):
    words = WORD_RE.findall(text)
    n_words = max(1, len(words))
    sentences = [s for s in SENT_SPLIT.split(text) if WORD_RE.search(s)]
    core = sum(_count_term(text, t) for t in CORE_TELLS)
    core += sum(len(re.findall(p, text, re.I)) for p in CORE_PHRASES)
    extended = sum(_count_term(text, t) for t in EXTENDED_TELLS)
    hedges = sum(_count_term(text, t) for t in HEDGES)
    per100 = lambda n: round(100.0 * n / n_words, 2)
    return {
        "words": n_words,
        "core_tells": core,
        "extended_tells": extended,
        "em_dash_per_100w": round(100.0 * text.count("\u2014") / n_words, 2),
        "mean_sentence_words": round(n_words / max(1, len(sentences)), 1),
        "hedges_per_100w": per100(hedges),
    }


MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
DATE_RE = re.compile(
    r"\b20\d{2}-\d{2}-\d{2}\b"
    r"|\b(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?\s+\d{1,2}\b"
    r"|\bweek\s+\d+\b|\bday\s+\d+\b|\bd-\d+\b"
    r"|\b\d{1,2}\s+(?:" + MONTHS + r")[a-z]*\b"
    r"|\b(?:" + MONTHS + r")[a-z]*\.?\s+\d{1,2}\b"
    r"|\b\d{1,2}/\d{1,2}\b", re.I)


def assist_planning(text):
    lines = text.split("\n")
    dates = {m.group(0).lower() for m in DATE_RE.finditer(text)}
    table_rows = [ln for ln in lines if ln.strip().startswith("|")]
    has_table = len(table_rows) >= 2
    risk_table = has_table and any("risk" in r.lower() for r in table_rows) \
        and any(("mitigat" in r.lower()) or ("likelihood" in r.lower())
                or ("impact" in r.lower()) for r in table_rows)
    risk_mentioned = bool(re.search(r"\brisk", text, re.I))
    mitigation_mentioned = bool(re.search(r"mitigat", text, re.I))
    checks = {
        "dated_milestones": len(dates) >= 2,
        "risk_mitigations": risk_mentioned and mitigation_mentioned,
        "exit_criteria": bool(re.search(
            r"exit criteria|definition of done|success criteria|acceptance criteria|go/no-go criteria",
            text, re.I)),
        "owners": bool(re.search(r"\bowner\b|\bowners\b|\bDRI\b|responsible|accountable|\blead\b",
                                 text, re.I)),
        "dependencies": bool(re.search(r"dependenc|depends on|prerequisite|blocked by", text, re.I)),
        "rollback": bool(re.search(r"rollback|roll back|revert|fallback|restore the old", text, re.I)),
    }
    return {"distinct_dates": len(dates), "risk_table": bool(risk_table), **checks,
            "elements_present": sum(checks.values())}


UNIT_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:GB|GiB|MB|MiB|ms|tok/s|tokens/s|tokens per second|%|bits?|"
    r"PRs?/day|engineer-months?|engineer-weeks?|hours?|minutes?|seconds?|months?|weeks?|days?)\b"
    r"|\$\s?\d[\d.,]*", re.I)
NAMED_RE = re.compile(
    r"\b(?:llama\.cpp|vLLM|GGUF|CUDA|ROCm|Metal|FlashAttention|PagedAttention|"
    r"speculative decoding|HNSW|BM25|tree-sitter|SGLang|ONNX|CodeRabbit|Greptile|"
    r"Copilot|GitHub|GitLab|Firecracker|Kubernetes|Postgres|Jira|Linear|Redis)\b", re.I)


def assist_innovation(text):
    numbered = len(re.findall(r"^\s*\d+[.)]\s+\S", text, re.M))
    headings = len(re.findall(r"^#{2,4}\s+\S", text, re.M))
    units = {m.group(0).lower() for m in UNIT_RE.finditer(text)}
    named = {m.group(0).lower() for m in NAMED_RE.finditer(text)}
    feasibility = len(re.findall(
        r"\bfeasib|\bfits? in\b|\bruns? on\b|\bavailable\b|\bRAM\b|\bmemory budget\b|"
        r"\bMVP\b|\bbuild cost\b|\bteam of\b|\bcan build\b",
        text, re.I))
    return {
        "numbered_units": numbered,
        "headings": headings,
        "proposal_units": numbered or headings or 1,
        "feasibility_terms": feasibility,
        "feasibility_argument": feasibility >= 1,
        "quantities_with_units": len(units),
        "named_systems": len(named),
        "supporting_evidence": bool(units) or bool(named),
    }


# --------------------------------------------------- checkable-answer scoring

FRACTION_RE = re.compile(r"-?\d+\s*/\s*\d+")
PERCENT_RE = re.compile(r"-?\d+(?:\.\d+)?\s*%")
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")


def final_answer_line(text):
    hits = re.findall(r"final answer\s*:\s*(.+)", text, re.I)
    return hits[-1].strip() if hits else None


def parse_numeric(s):
    if not s:
        return None
    m = FRACTION_RE.search(s)
    if m:
        num, den = re.split(r"\s*/\s*", m.group(0))
        try:
            return float(Fraction(int(num), int(den)))
        except ZeroDivisionError:
            return None
    m = PERCENT_RE.search(s)
    if m:
        return float(m.group(0).rstrip("%").strip()) / 100.0
    m = NUMBER_RE.search(s)
    return float(m.group(0)) if m else None


def score_checkable(case, text):
    expected = case.get("expected")
    if not expected:
        return None
    raw = final_answer_line(text)
    got = parse_numeric(raw)
    want = float(Fraction(expected["value"])) if isinstance(expected["value"], str) \
        and "/" in expected["value"] else float(expected["value"])
    if got is None:
        correct = False
    elif expected["kind"] == "integer":
        correct = abs(got - want) < 1e-9
    else:
        correct = abs(got - want) <= max(1e-9, abs(want) * 1e-9)
    naive = expected.get("naive_wrong")
    naive_value = float(Fraction(naive)) if isinstance(naive, str) and "/" in naive \
        else (float(naive) if naive is not None else None)
    return {"final_answer_raw": raw, "parsed_value": got, "expected": want,
            "correct": correct,
            "matches_naive_wrong": (naive_value is not None and got is not None
                                    and abs(got - naive_value) < 1e-9)}


# ---------------------------------------------------------------- assignment

def assign_positions(case_ids, profiles, seed=SHUFFLE_SEED, min_each=MIN_PER_POSITION):
    """A random order per case, constrained so no model owns a position.

    Rejection sampling over per-case permutations cannot find this: with 11
    cases and 5 models every position must hold each model two or three times,
    which is a fraction of about one sample in three thousand, and the five
    positions must all be balanced at once. It did not find one in 100,000
    tries. So this builds a balanced design directly, then randomises it with
    moves that cannot break the balance:

      1. start from a rotation, so position j holds model (i+j) mod n in case i;
         every model then sits in every position two or three times
      2. repeatedly swap two positions inside one case, which keeps every case
         a permutation, and keep the swap only when all counts stay >= min_each

    The result is deterministic for a given seed, so the packet can be rebuilt.
    """
    n = len(profiles)
    rng = random.Random(seed)
    order = list(profiles)
    rng.shuffle(order)
    ids = list(case_ids)
    assign = {cid: [order[(i + j) % n] for j in range(n)] for i, cid in enumerate(ids)}

    counts = {p: [0] * n for p in profiles}
    for cid in ids:
        for pos, p in enumerate(assign[cid]):
            counts[p][pos] += 1

    # One model in the packet means one position and nothing to swap.
    for _ in range(8000 if n >= 2 else 0):
        cid = rng.choice(ids)
        a, b = rng.sample(range(n), 2)
        ma, mb = assign[cid][a], assign[cid][b]
        if ma == mb:
            continue
        # the move: this case swaps positions a and b
        if (counts[ma][a] - 1 < min_each or counts[mb][a] + 1 < min_each or
                counts[ma][b] + 1 < min_each or counts[mb][b] - 1 < min_each):
            continue
        counts[ma][a] -= 1
        counts[mb][a] += 1
        counts[ma][b] += 1
        counts[mb][b] -= 1
        assign[cid][a], assign[cid][b] = mb, ma

    if not all(min(counts[p]) >= min_each for p in profiles):
        raise SystemExit("could not satisfy the position-balance constraint")
    return assign, seed, counts


# ------------------------------------------------------------- packet builder

def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def active_profiles(rows):
    """The profiles that actually have answers in this results directory.

    A directory may hold one model only, for example a follow-up round that adds
    a fifth model without re-scoring the other four. The packet then has one
    position per model present, never a column nobody answered.
    """
    return [p for p in PROFILES if any(r.get("model_profile") == p for r in rows)]


def positions_for(profiles):
    return POSITIONS[:len(profiles)]


def build_packet(results_dir, seed=SHUFFLE_SEED):
    bundle = load_cases()
    cases, dims = bundle["cases"], bundle["dimensions"]
    rows = ds4.RawLog(raw_path(results_dir)).read()
    rows = [r for r in rows if r.get("dimension") == DIMENSION]
    model_ids = sorted({r.get("model_id") for r in rows if r.get("model_id")})

    profiles = active_profiles(rows)
    if not profiles:
        raise SystemExit("no subjective answers in this results directory")
    selected, missing = {}, []
    for case in cases:
        for profile in profiles:
            got = [r for r in rows if r.get("case_id") == case["id"]
                   and r.get("model_profile") == profile]
            if not got:
                missing.append(f"{case['id']}/{profile}")
                continue
            ok = [r for r in got if r.get("verdict") == "ok"]
            selected[(case["id"], profile)] = ok[0] if ok else got[-1]
    if missing:
        raise SystemExit("no answer for: " + ", ".join(missing))

    min_each = 1 if len(profiles) < 3 else MIN_PER_POSITION
    assign, used_seed, counts = assign_positions([c["id"] for c in cases], profiles, seed,
                                                 min_each=min_each)

    redactions, assists = [], {}
    answer_text = {}
    for case in cases:
        for pos, profile in zip(POSITIONS, assign[case["id"]]):
            row = selected[(case["id"], profile)]
            clean, red = sanitise(row.get("response_text") or "", model_ids)
            if not clean.strip():
                clean = ("[No answer text. The model used its whole output budget on "
                         f"reasoning and returned nothing (last finish_reason: "
                         f"{row.get('finish_reason')}, attempt {row.get('attempt')}).]")
            answer_text[(case["id"], pos)] = clean
            for item in red:
                redactions.append({"case": case["id"], "position": pos, **item})
            if case["dimension"] == "writing":
                assists[(case["id"], pos)] = assist_writing(clean)
            elif case["dimension"] == "planning":
                assists[(case["id"], pos)] = assist_planning(clean)
            elif case["dimension"] == "innovation":
                assists[(case["id"], pos)] = assist_innovation(clean)
            else:
                assists[(case["id"], pos)] = score_checkable(case, clean) or {}

    packet = render_packet(bundle, cases, dims, answer_text, assists,
                           positions_for(profiles))
    packet_path = os.path.join(results_dir, "subjective_packet.md")
    with open(packet_path, "w", encoding="utf-8") as f:
        f.write(packet)

    key = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "results_dir": os.path.abspath(results_dir),
        "warning": "NOT BLIND. Do not open this file before the human has finished scoring.",
        "shuffle_seed": used_seed,
        "sampling": {"temperature": TEMPERATURE, "seed": SAMPLING_SEED,
                     "thinking": "on", "max_tokens_per_case": {
                         c["id"]: c["max_tokens"] for c in cases}},
        "position_counts": counts,
        "positions": {
            case["id"]: {
                pos: {
                    "profile": profile,
                    "model_id": selected[(case["id"], profile)].get("model_id"),
                    "attempt": selected[(case["id"], profile)].get("attempt"),
                    "finish_reason": selected[(case["id"], profile)].get("finish_reason"),
                    "max_tokens": (selected[(case["id"], profile)].get("params") or {}).get("max_tokens"),
                    "latency_s": selected[(case["id"], profile)].get("latency_s"),
                    "chars": len(answer_text[(case["id"], pos)]),
                }
                for pos, profile in zip(POSITIONS, assign[case["id"]])
            } for case in cases
        },
        "redactions": redactions,
        "packet_sha256_at_generation": _sha256(packet_path),
        "scores_confirmed_at": None,
    }
    key_path = os.path.join(results_dir, "subjective_key.json")
    with open(key_path, "w", encoding="utf-8") as f:
        json.dump(key, f, indent=2, ensure_ascii=False)
    log(f"packet: {packet_path}")
    log(f"key:    {key_path}")
    log(f"shuffle seed used: {used_seed}")
    log("position counts (model -> A,B,C): " + json.dumps(counts))
    log(f"redactions: {len(redactions)}")
    return packet_path, key_path


INSTRUCTIONS = """# Blind scoring packet — subjective dimensions

**Read this before anything else.**

This packet holds {n_cases} cases. Each case has a brief and {n_answers} answers,
labelled `{first}` to `{last}`. The labels were shuffled per case, so the same
letter is not the same model twice.

How to score:

1. **Score blind.** Do not try to guess which model wrote which answer. A guess
   changes how you read the next one.
2. **Finish one dimension before you look at the next.** Dimension 1 (writing)
   first, then 2 (planning), 3 (reasoning), 4 (innovation). Each dimension has
   one rubric; hold it in mind and score all of that dimension's cases before
   moving on.
3. **Write integers 1 to 5** in the empty cells of each `Your scores` table.
   `1` is the worst anchor, `5` is the best. The anchors are printed with the
   rubric. For planning, reasoning and innovation the six or five criteria are
   the rubric: score each one.
4. **The counts below each score table are counts, not scores.** They are
   computed by script (AI-tell words, structure presence, exact-match on two
   checkable answers). Read them only after you have written your scores for
   that case.
5. **Answers are verbatim** except for whitespace normalisation and two
   identity edits: a model name was replaced with `[a local model]`, and a
   sentence that claimed an identity was removed. Every edit is listed in the
   key. A replaced name can make one sentence read oddly; that is the cost of
   not leaking who wrote it.
6. **An answer marked `[No answer text…]` is a real result:** that model spent
   its whole output budget on reasoning and returned nothing, twice. Score it
   `1` on every criterion. Do not write `N/A` and do not skip the case.
7. **Cases `R1` and `R2` need no human score.** Their final answer is checked
   mechanically; the verdict is printed and filled in. If it is wrong, do not
   weigh in on style.

Do not open `subjective_key.json`, `raw_subjective.jsonl` or `subjective.md`
until every table is filled. Those files name the models.

Sample sizes: 3 writing cases, 2 planning, 4 reasoning, 2 innovation. One
judge. This is not a leaderboard.

---
"""


def render_packet(bundle, cases, dims, answer_text, assists, positions=None):
    positions = tuple(positions or POSITIONS)
    out = [INSTRUCTIONS.format(n_cases=len(cases), n_answers=len(positions),
                              first=positions[0], last=positions[-1])]
    for dim in dims:
        dim_cases = [c for c in cases if c["dimension"] == dim["id"]]
        if not dim_cases:
            continue
        out.append(f"\n# Dimension {dim['number']} — {dim['title']}\n")
        out.append(f"{len(dim_cases)} case(s).\n")
        out.append("**Rubric (1–5 per criterion).**\n")
        if dim["anchors"]:
            out.append("| Criterion | 1 | 3 | 5 |")
            out.append("|---|---|---|---|")
            for crit, anchors in zip(dim["criteria"], dim["anchors"]):
                out.append(f"| {crit} | {anchors[0]} | {anchors[1]} | {anchors[2]} |")
        else:
            out.append("Score each criterion from 1 to 5, where 5 is the best "
                       "reading of that criterion:\n")
            for crit in dim["criteria"]:
                out.append(f"- {crit}")
        out.append("")
        for case in dim_cases:
            out.append(f"\n## Case {case['id']} — {case['title']}\n")
            out.append("### Brief\n")
            out.append("```text")
            out.append(case["prompt"])
            out.append("```\n")
            for pos in positions:
                out.append(f"### Answer {pos}\n")
                out.append(answer_text[(case["id"], pos)])
                out.append("")
            out.append(f"\n### Your scores — Case {case['id']}\n")
            if case.get("human_scored"):
                out.append("| Criterion | " + " | ".join(positions) + " |")
                out.append("|---|" + "---|" * len(positions))
                for crit in dim["criteria"]:
                    out.append(f"| {crit} | " + " | ".join("" for _ in positions) + " |")
            else:
                out.append("No human score needed: the final answer is checked mechanically.")
            out.append("")
            out.append(f"### Computed counts — Case {case['id']} (counts, not scores)\n")
            out.append(render_assists(case, assists, positions))
            out.append("")
        out.append("\n---\n")
    return "\n".join(out)


def render_assists(case, assists, positions=None):
    positions = tuple(positions or POSITIONS)
    rows = [assists[(case["id"], pos)] for pos in positions]
    if case["dimension"] == "writing":
        keys = [("words", "words"), ("core_tells", "core AI-tell hits (task list)"),
                ("extended_tells", "extended AI-tell hits"),
                ("em_dash_per_100w", "em dashes per 100 words"),
                ("mean_sentence_words", "mean sentence length (words)"),
                ("hedges_per_100w", "hedges per 100 words")]
    elif case["dimension"] == "planning":
        keys = [("distinct_dates", "distinct dates or week markers"),
                ("dated_milestones", "dated milestone list"),
                ("risk_table", "risk table with mitigation (strict)"),
                ("risk_mitigations", "risks named with mitigations"),
                ("exit_criteria", "exit criteria"),
                ("owners", "owners or roles"),
                ("dependencies", "dependencies"),
                ("rollback", "rollback or fallback"),
                ("elements_present", "elements present (of 6)")]
    elif case["dimension"] == "innovation":
        keys = [("proposal_units", "proposal units"),
                ("feasibility_terms", "feasibility terms"),
                ("feasibility_argument", "feasibility argument present"),
                ("quantities_with_units", "quantities with units"),
                ("named_systems", "named existing systems"),
                ("supporting_evidence", "supporting evidence present")]
    else:
        if not case.get("human_scored"):
            out = ["| Measure | " + " | ".join(positions) + " |",
                   "|---|" + "---|" * len(positions)]
            out.append("| final answer, as written | " + " | ".join(
                _cell(r.get("final_answer_raw")) for r in rows) + " |")
            out.append("| parsed value | " + " | ".join(
                _cell(r.get("parsed_value")) for r in rows) + " |")
            out.append("| correct (computed) | " + " | ".join(
                _cell(r.get("correct")) for r in rows) + " |")
            out.append("| equals the careless answer | " + " | ".join(
                _cell(r.get("matches_naive_wrong")) for r in rows) + " |")
            out.append(f"\nExpected answer: `{case['expected']['value']}`. "
                       f"Careless answer: `{case['expected']['naive_wrong']}`.")
            return "\n".join(out)
        return "No mechanical assist defined for this case; score it from the rubric."

    out = ["| Measure | " + " | ".join(positions) + " |",
           "|---|" + "---|" * len(positions)]
    for field, label in keys:
        out.append(f"| {label} | " + " | ".join(_cell(r.get(field)) for r in rows) + " |")
    return "\n".join(out)


def _cell(v):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "yes" if v else "no"
    return str(v)


# --------------------------------------------------------------------- verify

def verify(results_dir):
    bundle = load_cases()
    cases = bundle["cases"]
    results = []

    def check(name, ok, detail):
        results.append((name, ok, detail))
        log(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    packet_path = os.path.join(results_dir, "subjective_packet.md")
    key_path = os.path.join(results_dir, "subjective_key.json")
    if not (os.path.exists(packet_path) and os.path.exists(key_path)):
        raise SystemExit("packet or key missing; run the generator first")
    packet = open(packet_path, encoding="utf-8").read()
    key = json.load(open(key_path, encoding="utf-8"))
    rows = [r for r in ds4.RawLog(raw_path(results_dir)).read()
            if r.get("dimension") == DIMENSION]
    model_ids = sorted({r.get("model_id") for r in rows if r.get("model_id")})

    terms = [t for t in model_ids] + PROFILES + ["deepseek", "qwen", "glm",
                                                 "v4 flash", "flash next", "ds4", "aiand"]
    hits = []
    for term in terms:
        for m in re.finditer(re.escape(term), packet, re.I):
            line = packet[:m.start()].count("\n") + 1
            hits.append(f"{term!r} at line {line}")
    check("packet has no model identity", not hits,
          "no hits" if not hits else f"{len(hits)} hits: {hits[:6]}")

    bad = []
    base_budget = {c["id"]: c["max_tokens"] for c in cases}
    for cid, positions in key["positions"].items():
        for pos, info in positions.items():
            if info["finish_reason"] == "stop":
                continue
            # A truncated answer is acceptable only when it was re-run at a
            # larger budget. Anything else is a failure to answer, and the
            # packet must show it as one.
            rerun = (info["finish_reason"] == "length" and (info.get("attempt") or 1) >= 2
                     and (info.get("max_tokens") or 0) > base_budget[cid])
            if not rerun:
                bad.append(f"{cid}/{pos['profile']} finish={info['finish_reason']} "
                           f"attempt={info.get('attempt')} max_tokens={info.get('max_tokens')}")
    check("every answer is stop, or length after a larger-budget re-run", not bad,
          "all accounted for" if not bad else "; ".join(bad))

    # Positions and models as the packet actually holds them, so a one-model
    # follow-up round verifies against its own shape instead of the full one.
    key_positions = sorted({pos for v in key["positions"].values() for pos in v})
    key_profiles = sorted({info["profile"] for v in key["positions"].values()
                           for info in v.values()})
    min_each = 1 if len(key_profiles) < 3 else MIN_PER_POSITION
    counts = {p: [0] * len(key_positions) for p in key_profiles}
    for positions in key["positions"].values():
        for i, pos in enumerate(key_positions):
            counts[positions[pos]["profile"]][i] += 1
    thin = [f"{p} {c}" for p, c in counts.items() if min(c) < min_each]
    unit = "time" if min_each == 1 else "times"
    check(f"every model in every position at least {min_each} {unit}", not thin,
          json.dumps(counts) if not thin else "; ".join(thin))

    missing = []
    for case in cases:
        for pos in key_positions:
            block = _answer_block(packet, case["id"], pos)
            if not block.strip():
                missing.append(f"{case['id']}/{pos}")
    check("every answer present and non-empty", not missing,
          f"{len(cases)} cases x {len(key_positions)}" if not missing else ", ".join(missing))

    placeholders = [(c["id"], p) for c in cases for p in key_positions
                    if _answer_block(packet, c["id"], p).startswith("[No answer text.")]
    check("a model that produced no text is marked, not hidden", True,
          f"{len(placeholders)} placeholder(s): {placeholders}")

    table_missing = []
    for case in cases:
        if not case.get("human_scored"):
            continue
        table = _score_table(packet, case["id"])
        crits = _criteria_for(bundle, case["dimension"])
        found = set()
        for line in table or []:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and cells[0] in crits and len(cells) == len(key_positions) + 1:
                found.add(cells[0])
        if found != set(crits):
            table_missing.append(case["id"])
    check("every human-scored case has a full score table", not table_missing,
          "all present" if not table_missing else ", ".join(table_missing))

    failed = [r for r in results if not r[1]]
    log("")
    log(f"{len(results) - len(failed)}/{len(results)} checks pass")
    return 0 if not failed else 1


def _criteria_for(bundle, dim_id):
    for d in bundle["dimensions"]:
        if d["id"] == dim_id:
            return d["criteria"]
    return []


def _answer_block(packet, case_id, pos):
    start = packet.find(f"## Case {case_id} ")
    if start == -1:
        return ""
    nxt = packet.find("\n## Case ", start + 1)
    section = packet[start:nxt if nxt != -1 else len(packet)]
    # Stop only at the packet's own headings: an answer may contain its own
    # `### Something` headings, so a bare `### ` lookahead would truncate it.
    m = re.search(rf"^### Answer {pos}\n(.*?)"
                  r"(?=^### Answer [A-E]$|^### Your scores|^### Computed counts|\Z)",
                  section, re.M | re.S)
    return m.group(1).strip() if m else ""


def _score_table(packet, case_id):
    start = packet.find(f"### Your scores — Case {case_id}")
    if start == -1:
        return None
    section = packet[start:]
    rows = []
    for line in section.split("\n")[1:]:
        if line.startswith("|"):
            rows.append(line)
        elif line.strip().startswith("### "):
            break
        elif line.strip() and not line.startswith("|") and rows:
            break
    return rows or None


# ------------------------------------------------------------------- selftest

def selftest():
    fails = []

    def ok(name, cond, detail=""):
        log(f"[{'PASS' if cond else 'FAIL'}] {name}{(' — ' + detail) if detail else ''}")
        if not cond:
            fails.append(name)

    # sanitiser
    dirty = "Sure. I am DeepSeek V4 Flash, a helpful assistant. The Qwen3.8 model is slower.\n\n\n\nUse `glm53-q2`."
    clean, red = sanitise(dirty, ["deepseek-v4-flash-vision-exp"])
    ok("sanitise removes identity", not re.search(r"deepseek|qwen|glm|v4 flash", clean, re.I), clean)
    ok("sanitise records redactions", len(red) >= 3, f"{len(red)} redactions")
    ok("sanitise collapses blank runs", "\n\n\n" not in clean)
    fenced = "```markdown\n# Title\n\nbody\n```"
    ok("sanitise unwraps a whole-answer fence", normalise(fenced) == "# Title\n\nbody",
       repr(normalise(fenced)))
    keep = "Run this:\n\n```bash\nls\n```\n\nDone."
    ok("sanitise keeps an internal code block", "```bash" in normalise(keep))

    # checkable scoring
    r1 = next(c for c in load_cases()["cases"] if c["id"] == "R1")
    r2 = next(c for c in load_cases()["cases"] if c["id"] == "R2")
    for text, want in [("work\nFinal answer: 1/8", True),
                       ("work\nFinal answer: 27/216", True),
                       ("work\nFinal answer: 0.125", True),
                       ("work\nFinal answer: 12.5%", True),
                       ("work\nFinal answer: 25/216", False),
                       ("no final line", False)]:
        got = score_checkable(r1, text)
        ok(f"R1 scoring {text.splitlines()[-1]!r} -> {want}", got["correct"] is want,
           json.dumps({k: got[k] for k in ("parsed_value", "correct")}))
    for text, want in [("work\nFinal answer: slot 10", True),
                       ("work\nFinal answer: 10", True),
                       ("work\nFinal answer: 7", False)]:
        got = score_checkable(r2, text)
        ok(f"R2 scoring {text.splitlines()[-1]!r} -> {want}", got["correct"] is want,
           json.dumps({k: got[k] for k in ("parsed_value", "correct")}))
    ok("R1 careless answer is not the right answer",
       score_checkable(r1, "Final answer: 25/216")["matches_naive_wrong"] is True)

    # assists, good vs bad
    ai_text = ("In today's fast-paced world, we delve into the intricate tapestry of the "
               "evolving landscape. It's not just a tool, it's a realm of possibility. "
               "Furthermore, this comprehensive and robust approach underscores our pivotal "
               "role. — — —")
    plain = ("The job failed at 14:12. We retried it at 15:40 and it finished. "
             "The duplicate charge is refunded.")
    a_bad, a_good = assist_writing(ai_text), assist_writing(plain)
    ok("assist_writing flags AI text", a_bad["core_tells"] >= 4, json.dumps(a_bad))
    ok("assist_writing leaves plain text alone", a_good["core_tells"] == 0, json.dumps(a_good))

    good_plan = """## Plan
| Date | Milestone | Owner |
|---|---|---|
| 2026-12-05 | freeze | DB owner |
| 2026-12-19 | cutover | lead |

| Risk | Mitigation |
|---|---|
| replication lag | pause writes |

Exit criteria: p99 under 200 ms. Dependencies: replica caught up.
Rollback: restore the old stack within 15 minutes."""
    bullet_plan = ("Timeline: Dec 01 shadow traffic, Dec 19 cutover.\n"
                   "Risks: replication lag. Mitigation: pause writes.\n"
                   "Owners: DB owner. Dependencies: replica caught up. "
                   "Rollback: restore the old stack. Exit criteria: p99 under 200 ms.")
    ok("assist_planning reads month-first dates and bullet risks",
       assist_planning(bullet_plan)["dated_milestones"]
       and assist_planning(bullet_plan)["risk_mitigations"]
       and not assist_planning(bullet_plan)["risk_table"],
       json.dumps(assist_planning(bullet_plan)))
    bad_plan = "We will move the service soon. It should be fine."
    ok("assist_planning sees a full plan",
       assist_planning(good_plan)["elements_present"] >= 5,
       json.dumps(assist_planning(good_plan)))
    ok("assist_planning sees a thin plan",
       assist_planning(bad_plan)["elements_present"] <= 1,
       json.dumps(assist_planning(bad_plan)))

    good_idea = """1. Change the KV cache to 4-bit with a per-layer scale, keeping the last 4k
tokens at fp16. This fits in 128 GB: 64k tokens at 4 bits is about 8 GB. Feasible
today on llama.cpp and ROCm. Failure mode: accuracy drops on long retrieval. It is
not PagedAttention with a new name because the split precision is per layer."""
    bad_idea = "Use a better algorithm. This would help a lot."
    g, b = assist_innovation(good_idea), assist_innovation(bad_idea)
    ok("assist_innovation sees a specific proposal",
       g["proposal_units"] >= 1 and g["quantities_with_units"] >= 1 and g["named_systems"] >= 1
       and g["feasibility_argument"] and g["supporting_evidence"], json.dumps(g))
    ok("assist_innovation sees a vague proposal",
       b["quantities_with_units"] == 0 and b["named_systems"] == 0
       and not b["supporting_evidence"], json.dumps(b))
    priced = "It costs about $0.50-2 per PR and 2-3 engineer-months to build, on GitHub CI."
    ok("assist_innovation sees money and effort estimates",
       assist_innovation(priced)["quantities_with_units"] >= 2
       and assist_innovation(priced)["named_systems"] >= 1, json.dumps(assist_innovation(priced)))

    # position balance
    assign, used, counts = assign_positions([c["id"] for c in load_cases()["cases"]], PROFILES)
    ok("position balance is satisfiable", all(min(v) >= MIN_PER_POSITION for v in counts.values()),
       json.dumps(counts))
    ok("position assignment is not identity-ordered",
       any(assign[cid] != PROFILES for cid in assign))

    # the packet really has one answer per position, and one score column each
    bundle = load_cases()
    cases = bundle["cases"]
    answer_text = {(c["id"], p): f"answer {c['id']} {p}" for c in cases for p in POSITIONS}
    assists = {(c["id"], p): {} for c in cases for p in POSITIONS}
    packet = render_packet(bundle, cases, bundle["dimensions"], answer_text, assists)
    ok("packet has one answer per position for every case",
       all(_answer_block(packet, c["id"], p) == f"answer {c['id']} {p}"
           for c in cases for p in POSITIONS),
       f"{len(cases)} cases x {len(POSITIONS)} positions")
    ok("packet score table has one column per position",
       "| Criterion | " + " | ".join(POSITIONS) + " |" in packet)
    ok(f"packet says {len(POSITIONS)} answers",
       f"{len(POSITIONS)} answers" in packet)
    ok(f"packet has no model identity with {len(POSITIONS)} positions",
       not re.search(r"deepseek|qwen|glm|ds41f|v4\.1", packet, re.I))
    ok("sanitise removes a V4.1 identity",
       not re.search(r"v4\.1|4\.1 flash|deepseek",
                     sanitise("I am DeepSeek V4.1 Flash, a local model.", [])[0], re.I),
       sanitise("I am DeepSeek V4.1 Flash, a local model.", [])[0])

    log("")
    log(f"{'ALL PASS' if not fails else str(len(fails)) + ' FAILED'}")
    return 0 if not fails else 1


# ------------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results-dir", default=os.path.join(HERE, "results", time.strftime("%Y%m%d")))
    ap.add_argument("--profiles", default=",".join(PROFILES))
    ap.add_argument("--only-cases", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--packet-only", action="store_true")
    ap.add_argument("--no-packet", action="store_true",
                    help="generate answers only (harness smoke test)")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if args.verify:
        return verify(args.results_dir)

    profiles = [p.strip() for p in args.profiles.split(",") if p.strip()]
    only = [c.strip() for c in args.only_cases.split(",")] if args.only_cases else None
    os.makedirs(args.results_dir, exist_ok=True)
    if not args.packet_only:
        generate(args.results_dir, profiles, only_cases=only, force=args.force)
    if not args.no_packet:
        build_packet(args.results_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())