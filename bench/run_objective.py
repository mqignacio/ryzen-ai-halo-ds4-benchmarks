#!/usr/bin/env python3
"""Objective benchmark driver for the five local models.

Four dimensions, no human judgement and no model judgement except one free-text
vision case that the `aiand` API model grades against a written reference.

  context  how many tokens each model can actually be used at on this machine
  speed    decode tokens per second, time to first token, prefill
  coding   eight original tasks, hidden tests, mechanical scoring
  vision   six generated images with known answers, plus a no-image control

Four models are not four of the same thing. Three run resident and one runs from
disk with `--ssd-streaming`, so every row records `regime` and the report labels
it. One profile has no working ROCm image path, so its vision dimension is not
run and its cell reads `n/a` with a reason, never `0/18`.

Every request and response is appended to `bench/results/<date>/raw.jsonl`.
Nothing in the report is typed by hand: `bench/report_objective.py` recomputes
every number from that file.

Examples
--------
    # everything, one model at a time
    python3 bench/run_objective.py

    # one model, one dimension
    python3 bench/run_objective.py --profiles glm53-q2 --dimensions coding

    # re-run a dimension that already has rows
    python3 bench/run_objective.py --dimensions vision --force
"""

import argparse
import base64
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import capabilities as caps    # noqa: E402
import ds4_client as ds4  # noqa: E402
import gguf_meta          # noqa: E402

PROFILES = caps.PROFILES

# Which engine produced a row. None means "ask scripts/models.sh per profile".
# The value lives in ds4_client, because that is where most rows are written.
ENGINE_OVERRIDE = None


def engine_for(profile):
    """The engine image a row from this profile was measured on."""
    return ds4.engine_for(profile)

# Fixed sampling. The server ignores client sampling knobs while thinking is on
# (its own docs say so), so `temperature` and `seed` are recorded as sent.
SEED = 20261130
# `max_tokens` is a cap, not a target. It must be generous because thinking-on
# cells count reasoning tokens against it: at 2048 the first c4 run spent the
# whole budget thinking (8246 reasoning chars) and was cut off mid-code.
MAX_TOKENS = {"speed": 1200, "speed_ref": 1200, "prefill": 16, "needle": 32,
              "coding": 4096, "vision": 1536, "control": 1536}

# The ladder from the task file, plus each model's architectural maximum.
LADDER = [8192, 16384, 32768, 65536, 98304, 126000, 131072, 196608, 262144, 393216, 524288]
BISECT_RESOLUTION = 16384
FILL_FRACTION = 0.97          # aim here; jitter of ~1% must not fall under 0.95
TOLERABLE_TTFT_S = 60.0       # "tolerable" time to first answer

SPEED_PROMPT = "Count from 1 to 60 in words, separated by commas. Nothing else."
CODING_WRAPPER = ("\n\nReturn exactly one fenced Python code block containing the complete "
                  "solution, and nothing else. Do not include tests or example output.")


# --------------------------------------------------------------------- helpers

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def write_row(log_, row, profile):
    """Every row this script writes carries the regime and the engine image."""
    row.setdefault("regime", caps.regime(profile))
    row.setdefault("engine", engine_for(profile))
    return log_.write(row)


def profile_model_file(profile):
    res = subprocess.run(
        ["bash", "-c", f'source scripts/models.sh && load_model_profile {profile} && echo "$MODEL_FILE"'],
        cwd=REPO_DIR, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"unknown profile {profile}: {res.stderr[-300:]}")
    return res.stdout.strip()


def architectural_max(profile):
    """(context limit, metadata key) read from the GGUF header.

    The key matters: most files carry `<arch>.context_length`, and V4.1 carries
    `deepseek41.max_position_embeddings` instead. Both are recorded so the report
    can name the source.
    """
    path = os.path.join(os.path.expanduser("~/ds4"), profile_model_file(profile))
    _arch, ctx, key = gguf_meta.architectural_context_with_source(path)
    return ctx, key


def code_blocks(text):
    return re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)


def extract_code(text):
    """Longest fenced block wins.

    A run that hits `max_tokens` never emits the closing fence, so an opening
    fence with no partner still counts as code; the truncation itself is
    recorded through `finish_reason`, not through a fake extraction failure.
    """
    blocks = code_blocks(text)
    if blocks:
        return max(blocks, key=len).strip(), "fence"
    m = re.search(r"```(?:python|py)?\s*\n(.*)$", text, re.S)
    if m:
        body = m.group(1).strip()
        if body.endswith("```"):
            body = body[:-3].strip()
        return body, "fence_truncated"
    if re.search(r"^\s*(def |class |import |from )", text, re.M):
        return text.strip(), "unfenced"
    return None, "none"


def numbers_in(text):
    """Distinct numeric values in the text, integral values as ints."""
    out = set()
    for token in re.findall(r"-?\d+(?:\.\d+)?", text.replace(",", "")):
        value = float(token)
        out.add(int(value) if abs(value - round(value)) < 1e-9 else value)
    return out


# Words that carry no answer. A model that says "There are 4 triangles" read the
# image correctly; the scorer must not fail it for adding those words.
_STOPWORDS = set("""
    the a an is are was were it its this that these those there here of and or
    in on at to for with from by as be been being
    says read reads show shows shown display displays displayed image picture figure
    chart graph plot diagram flowchart bar bars line shapes shape
    word words text answer number numbers count
    only just exactly total largest maximum max biggest highest value values
    i can see we you one has have had
    triangles triangle circles circle squares square diamonds diamond decisions decision
    boxes box rectangles rectangle
""".split())


def _word_tokens(answer):
    return {t for t in re.findall(r"[a-z]+", answer.lower()) if t not in _STOPWORDS}


def score_exact(kind, expected, answer):
    """Mechanical exact-match scoring for the short-answer vision cases.

    Content, not phrasing: for a number, the set of numeric values in the answer
    must be exactly {expected}; for a word, the set of content words must be
    exactly {expected}. That passes "There are 4 triangles" and fails "68 is not
    the largest, 47 is" and "it says SPARROW, not KESTREL". Every answer is
    recorded, so any verdict can be audited.
    """
    if not answer or not answer.strip():
        return False, "empty answer", False
    if kind == "exact_number":
        want = int(expected)
        found = numbers_in(answer)
        ok = found == {want}
        present = want in found
        return ok, f"numbers {sorted(found)} vs expected {{{want}}}", present
    want = expected.lower()
    found = _word_tokens(answer)
    ok = found == {want}
    return ok, f"content words {sorted(found)} vs expected {{{want!r}}}", (want in found)


def aiand_grade(question, reference, answer):
    """Grade a free-text answer against a written reference with the aiand model.

    The verdict and the grader's reasoning are both returned so the score is
    auditable. The API key is read from the pi auth file and never printed.
    """
    import urllib.request
    try:
        with open(os.path.expanduser("~/.pi/agent/auth.json"), encoding="utf-8") as f:
            key = json.load(f)["aiand"]["key"]
    except Exception as exc:
        return {"verdict": "grader_error", "reason": f"no aiand key: {exc}", "raw": None}

    prompt = (
        "You are grading one answer against a reference answer. Judge only whether the "
        "answer captures the reference's key facts (direction of the trend, the dip, "
        "rough magnitude). Ignore wording and length.\n\n"
        f"QUESTION: {question}\n"
        f"REFERENCE ANSWER: {reference}\n"
        f"CANDIDATE ANSWER: {answer or '(empty)'}\n\n"
        'Reply with JSON only: {"verdict":"pass" or "fail","reason":"one sentence"}'
    )
    body = json.dumps({"model": "deepseek-ai/deepseek-v4.1-flash-1017",
                       "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0, "max_tokens": 300}).encode()
    req = urllib.request.Request("https://api.aiand.com/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            payload = json.load(r)
        text = payload["choices"][0]["message"].get("content") or ""
    except Exception as exc:
        return {"verdict": "grader_error", "reason": f"{type(exc).__name__}: {str(exc)[:200]}",
                "raw": None}

    verdict, reason = None, ""
    try:
        m = re.search(r"\{.*\}", text, re.S)
        parsed = json.loads(m.group(0)) if m else {}
        verdict = str(parsed.get("verdict", "")).strip().lower()
        reason = str(parsed.get("reason", ""))[:400]
    except Exception:
        pass
    if verdict not in ("pass", "fail"):
        low = text.lower()
        verdict = "pass" if '"pass"' in low else ("fail" if '"fail"' in low else "grader_unparsed")
    return {"verdict": verdict, "reason": reason, "raw": text[:800]}


# ------------------------------------------------------------------ dimensions

def measure_prefill(profile, model, log_, target_tokens, tokens_per_word, dimension):
    """One long prompt, thinking off. Returns (rate_tok_s, tokens_per_word).

    `tokens_per_word` is calibrated here and reused for the needle prompts, so
    the filler really does fill the window instead of merely being large.
    """
    n_words = int(target_tokens / tokens_per_word)
    prompt = ds4.filler_words(n_words, SEED + 7) + "\n\nQuestion: reply with the single word: ok"
    row = ds4.chat(model, [{"role": "user", "content": prompt}],
                   max_tokens=MAX_TOKENS["prefill"], thinking=False, seed=SEED,
                   profile=profile, dimension=dimension, case_id="prefill",
                   run=1, log=log_,
                   params={"target_prompt_tokens": target_tokens, "filler_words": n_words,
                           "purpose": "prefill throughput"})
    usage = row.get("usage") or {}
    pt = usage.get("prompt_tokens") or 0
    if not pt or not row.get("ttft_s"):
        return None, None
    rate = pt / row["ttft_s"]
    measured = pt / n_words
    row["verdict"] = "ok"
    row["params"]["prefill_tok_s"] = round(rate, 2)
    row["params"]["tokens_per_word"] = round(measured, 4)
    log_.flush()
    log(f"    prefill: {pt} tokens in {row['ttft_s']:.1f}s = {rate:.0f} tok/s "
        f"({measured:.3f} tokens/word from {n_words} words)")
    return rate, measured


def dim_speed(profile, model, log_, prefill_rate, tokens_per_word, runs=3):
    """Three runs thinking on, one reference run thinking off, prefill at ~4k."""
    if prefill_rate is None:
        prefill_rate, tokens_per_word = measure_prefill(profile, model, log_, 4096, 1.6, "speed")
    else:
        measure_prefill(profile, model, log_, 4096, tokens_per_word, "speed")

    for run in range(1, runs + 1):
        row = ds4.chat(model, [{"role": "user", "content": SPEED_PROMPT}],
                       max_tokens=MAX_TOKENS["speed"], thinking=True, seed=SEED,
                       profile=profile, dimension="speed", case_id="count_1_to_60",
                       run=run, log=log_)
        row["verdict"] = "ok" if row.get("decode_tok_s") else "error"
        log_.flush()
        log(f"    run {run}: {row.get('decode_tok_s')} tok/s, "
            f"ttft {row.get('ttft_s')}s, answer at {row.get('ttft_content_s')}s, "
            f"out {((row.get('usage') or {}).get('completion_tokens'))} tokens")

    row = ds4.chat(model, [{"role": "user", "content": SPEED_PROMPT}],
                   max_tokens=MAX_TOKENS["speed_ref"], thinking=False, seed=SEED,
                   profile=profile, dimension="speed", case_id="count_1_to_60_nothink",
                   run=1, log=log_)
    row["verdict"] = "ok" if row.get("decode_tok_s") else "error"
    log_.flush()
    log(f"    thinking off: {row.get('decode_tok_s')} tok/s, answer at {row.get('ttft_content_s')}s")

    # Cross-check with the repo's own script, so the historical numbers stay comparable.
    res = subprocess.run(["scripts/bench-ds4.sh", model], cwd=REPO_DIR,
                         capture_output=True, text=True, timeout=3600)
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model_profile": profile,
           "model_id": model, "dimension": "speed", "case_id": "bench_ds4_script",
           "run": 1, "params": {"script": "scripts/bench-ds4.sh"},
           "response_text": (res.stdout or "")[-1500:], "reasoning_chars": 0,
           "usage": None, "latency_s": None,
           "verdict": "ok" if res.returncode == 0 else "error"}
    write_row(log_, row, profile)
    log("    bench-ds4.sh cross-check recorded")


def dim_coding(profile, model, log_, results_dir, runs=3, only_cases=None):
    case_root = os.path.join(HERE, "cases", "coding")
    cases = sorted(d for d in os.listdir(case_root)
                   if os.path.isdir(os.path.join(case_root, d)) and not d.startswith("_"))
    if only_cases:
        cases = [c for c in cases if c in only_cases]
    for case in cases:
        with open(os.path.join(case_root, case, "prompt.md"), encoding="utf-8") as f:
            prompt = f.read()
        version_path = os.path.join(case_root, case, "version.txt")
        version = open(version_path, encoding="utf-8").read().strip() if os.path.exists(version_path) else "v1"
        for run in range(1, runs + 1):
            row = ds4.chat(model, [{"role": "user", "content": prompt + CODING_WRAPPER}],
                           max_tokens=MAX_TOKENS["coding"], thinking=True,
                           seed=SEED + run, profile=profile, dimension="coding",
                           case_id=case, run=run, log=log_,
                           params={"case_file": f"cases/coding/{case}/prompt.md",
                                   "prompt_version": version})
            code, how = extract_code(row.get("response_text") or "")
            row["produced_code"] = code is not None
            row["code_source"] = how
            row["code_chars"] = len(code or "")
            if code is None:
                row["verdict"] = "fail"
                row["fail_reason"] = "no runnable code produced"
                log_.flush()
                log(f"    {case} run {run}: FAIL no code (finish={row.get('finish_reason')})")
                continue

            with tempfile.TemporaryDirectory() as tmp:
                solution_path = os.path.join(tmp, "solution.py")
                with open(solution_path, "w", encoding="utf-8") as f:
                    f.write(code)
                res = subprocess.run([sys.executable, os.path.join(HERE, "coding_runner.py"),
                                      os.path.join(case_root, case), solution_path],
                                     capture_output=True, text=True, timeout=300)
            try:
                detail = json.loads(res.stdout)
            except Exception:
                detail = {"import_ok": False, "tests": [], "passed": 0, "total": 0,
                          "error": (res.stderr or res.stdout or "")[-500:]}
            row["tests"] = detail.get("tests", [])
            row["tests_passed"] = detail.get("passed", 0)
            row["tests_total"] = detail.get("total", 0)
            row["import_ok"] = detail.get("import_ok", False)
            if detail.get("error"):
                row["runner_error"] = detail["error"][:600]
            all_pass = (detail.get("import_ok") and detail.get("total", 0) > 0
                        and detail.get("passed") == detail.get("total"))
            row["verdict"] = "pass" if all_pass else "fail"
            if not all_pass:
                failed = [t["test"] for t in detail.get("tests", []) if not t["pass"]]
                row["fail_reason"] = ("tests failed: " + ",".join(failed)) if failed else "no tests ran"
            log_.flush()
            log(f"    {case} run {run}: {row['verdict']} "
                f"{detail.get('passed')}/{detail.get('total')} tests"
                + ("" if all_pass else f" ({row.get('fail_reason', '')[:60]})"))


def dim_vision(profile, model, log_, runs=3, only_cases=None):
    with open(os.path.join(HERE, "cases", "vision", "cases.json"), encoding="utf-8") as f:
        cases = json.load(f)
    if only_cases:
        cases = [c for c in cases if c["case_id"] in only_cases]

    for case in cases:
        image_path = os.path.join(HERE, case["image"])
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        data_url = f"data:image/png;base64,{b64}"

        for run in range(1, runs + 1):
            messages = [{"role": "user", "content": [
                {"type": "text", "text": case["question"]},
                {"type": "image_url", "image_url": {"url": data_url}},
            ]}]
            row = ds4.chat(model, messages, max_tokens=MAX_TOKENS["vision"], thinking=True,
                           seed=SEED + run, profile=profile, dimension="vision",
                           case_id=case["case_id"], run=run, log=log_,
                           params={"image": case["image"], "image_bytes": case["image_bytes"],
                                   "reference_answer": case["answer"], "kind": case["kind"],
                                   "control": False})
            answer = (row.get("response_text") or "").strip()
            if case["kind"] == "free_text":
                grade = aiand_grade(case["question"], case["answer"], answer)
                row["grader"] = grade
                row["verdict"] = grade["verdict"]
            else:
                ok, why, present = score_exact(case["kind"], case["answer"], answer)
                row["score_detail"] = why
                row["expected_present"] = present
                row["verdict"] = "pass" if ok else "fail"
            row["answer_normalised"] = answer[:300]
            log_.flush()
            log(f"    {case['case_id']} run {run}: {row['verdict']} "
                f"answer={answer[:60]!r} finish={row.get('finish_reason')}")

        # Control: same question, same max_tokens, no image. If the model answers
        # correctly here, the case proves nothing about vision.
        for run in range(1, runs + 1):
            row = ds4.chat(model, [{"role": "user", "content": case["question"]}],
                           max_tokens=MAX_TOKENS["control"], thinking=True,
                           seed=SEED + run, profile=profile, dimension="vision",
                           case_id=case["case_id"] + "_control", run=run, log=log_,
                           params={"image": None, "reference_answer": case["answer"],
                                   "kind": case["kind"], "control": True})
            answer = (row.get("response_text") or "").strip()
            if case["kind"] == "free_text":
                grade = aiand_grade(case["question"], case["answer"], answer)
                row["grader"] = grade
                control_ok = grade["verdict"] == "pass"
            else:
                ok, why, present = score_exact(case["kind"], case["answer"], answer)
                row["score_detail"] = why
                row["expected_present"] = present
                control_ok = ok
            # A control that answers correctly is the failure: the case is not
            # measuring vision. A truncated, empty answer is a control pass.
            row["control_answered_correctly"] = control_ok
            row["verdict"] = "pass" if not control_ok else "fail"
            row["answer_normalised"] = answer[:300]
            log_.flush()
            log(f"    {case['case_id']} control run {run}: "
                f"{'ANSWERED (bad for the case)' if control_ok else 'did not answer (good)'} "
                f"finish={row.get('finish_reason')} chars={len(answer)}")


def dim_context(profile, model, log_, arch_max, budget_min, runs=3, ladder=None, vision=True,
                advertised_ctx=None):
    """Find the largest context that loads *and* returns the planted code.

    The caller leaves a server running at the profile default ctx: the prefill
    measurement needs it. Every rung then restarts the server at its own ctx.

    The prefill probe is sized to fit the context that is actually running. A
    profile whose default ctx is 4096 cannot accept an 8k probe: on 2026-12-05
    that made the server answer HTTP 400 and the whole ladder for `ds41f-q2` was
    skipped.
    """
    started = time.time()
    budget_s = budget_min * 60
    running_ctx = int(advertised_ctx or 8192)
    prefill_target = max(1024, min(8192, int(running_ctx * 0.9)))
    log(f"    prefill probe sized to {prefill_target} tokens for the running ctx {running_ctx}")
    prefill_rate, tokens_per_word = measure_prefill(profile, model, log_, prefill_target, 1.6,
                                                   "context")
    if not prefill_rate:
        log("    cannot measure prefill; context dimension skipped")
        return

    rungs = [r for r in (ladder or LADDER) if r <= arch_max] + [arch_max]
    rungs = sorted(set(rungs))

    load_hint_s = {}
    last_pass, first_fail = None, None

    tpv_samples = [tokens_per_word]

    def attempt(ctx, run, seed_offset=0):
        """One needle attempt at `ctx`. Returns (row, passed).

        The filler is sized from the calibrated tokens-per-word ratio. If the
        first sizing misses (over the context limit, or under 95% filled) the
        size is corrected once and the attempt is resent; the miss is logged as
        a result, not hidden.
        """
        nonlocal tokens_per_word, prefill_rate
        target = int(ctx * FILL_FRACTION)
        code = f"{(SEED + run * 7919 + ctx) % 900000 + 100000:06d}"
        n_words = max(64, int(target / tokens_per_word))
        row, passed = None, False
        for sizing in range(1, 3):
            prompt = ds4.needle_prompt(n_words, code, SEED + run * 13 + seed_offset)
            row = ds4.chat(model, [{"role": "user", "content": prompt}],
                           max_tokens=MAX_TOKENS["needle"], thinking=False, seed=SEED,
                           profile=profile, dimension="context", case_id=f"needle_{ctx}",
                           run=run, log=log_,
                           params={"requested_ctx": ctx, "architectural_max": arch_max,
                                   "target_prompt_tokens": target, "filler_words": n_words,
                                   "tokens_per_word": round(tokens_per_word, 4),
                                   "sizing_attempt": sizing,
                                   "needle_code": code, "needle_depth": 0.90,
                                   "fill_fraction_target": FILL_FRACTION,
                                   "fill_fraction_min": 0.95,
                                   "load_s": load_hint_s.get("load_s"),
                                   "planned_gib": load_hint_s.get("planned_gib"),
                                   "used_gtt_mb": load_hint_s.get("used_gtt_mb"),
                                   "free_gtt_mb": load_hint_s.get("free_gtt_mb")})
            usage = row.get("usage") or {}
            achieved = usage.get("prompt_tokens") or 0
            row["params"]["achieved_prompt_tokens"] = achieved
            row["params"]["cached_tokens"] = row.get("cached_tokens")
            answer = (row.get("response_text") or "").strip()
            row["answer_normalised"] = answer[:200]
            underfilled = 0 < achieved < 0.95 * ctx

            if row.get("error"):
                row["verdict"] = "fail"
                row["fail_reason"] = "request error: " + row["error"][:200]
                m = re.search(r"Prompt has (\d+) tokens", row["error"])
                if m and sizing == 1 and int(m.group(1)) > ctx:
                    # Too big: rescale down to just under the target.
                    n_words = max(64, int(n_words * (0.94 * ctx) / int(m.group(1))))
                    log(f"    ctx {ctx} run {run}: prompt over the context limit, "
                        f"resizing to {n_words} words")
                    continue
            elif underfilled:
                row["verdict"] = "fail"
                row["fail_reason"] = (f"underfilled: {achieved} prompt tokens is "
                                      f"{achieved / ctx:.1%} of {ctx}")
                if sizing == 1:
                    n_words = max(64, int(n_words * (target / achieved) * 1.005))
                    log(f"    ctx {ctx} run {run}: underfilled, resizing to {n_words} words")
                    continue
            elif code in answer:
                row["verdict"] = "pass"
            elif row.get("finish_reason") == "length" and not answer:
                row["verdict"] = "fail"
                row["fail_reason"] = "empty answer, finish_reason=length"
            else:
                row["verdict"] = "fail"
                row["fail_reason"] = "wrong answer"
            passed = row["verdict"] == "pass"
            if achieved:
                tpv_samples.append(achieved / n_words)
                tokens_per_word = statistics.median(tpv_samples)
            # Re-measure prefill throughput at the size that just ran. The first
            # probe is small (it must fit the profile's default ctx, which for a
            # streamed model can be 4096), and this server's prefill is about 97
            # tok/s on 3.6k tokens but 320 tok/s on 28k. Extrapolating every rung
            # from the small probe made the budget estimate three times too
            # expensive and stopped the ladder far below the real ceiling.
            if achieved and row.get("ttft_s"):
                prefill_rate = achieved / row["ttft_s"]
            log_.flush()
            log(f"    ctx {ctx} run {run}: {row['verdict']} "
                f"prompt_tokens={achieved} ({achieved / ctx:.1%}) "
                f"ttft={row.get('ttft_s')}s cached={row.get('cached_tokens')} "
                f"answer={answer[:20]!r}" + ("" if passed else f" [{row.get('fail_reason')}]"))
            break
        return row, passed

    def load_and_probe(ctx, runs):
        nonlocal last_pass, first_fail
        info = ds4.start_server(profile, ctx=ctx, vision=vision, image=ENGINE_OVERRIDE)
        elapsed = time.time() - started
        if not info.get("ready"):
            row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model_profile": profile,
                   "model_id": model, "dimension": "context", "case_id": f"load_{ctx}",
                   "run": 0, "params": {"requested_ctx": ctx, "architectural_max": arch_max,
                                        "load_s": info.get("load_s"),
                                        "planned_gib": info.get("planned_gib"),
                                        "env": info.get("env")},
                   "response_text": "", "reasoning_chars": 0, "usage": None,
                   "latency_s": info.get("load_s"), "verdict": "fail",
                   "fail_reason": info.get("failure") or "load failed",
                   "log_tail": (info.get("log_tail") or "")[-1500:]}
            write_row(log_, row, profile)
            log(f"    ctx {ctx}: LOAD FAILED ({row['fail_reason']}) after "
                f"{info.get('load_s')}s, oom={info.get('oom')}")
            ds4.stop_server()
            if first_fail is None:
                first_fail = ctx
            return False

        load_hint_s.update({"load_s": info.get("load_s"), "planned_gib": info.get("planned_gib"),
                            "used_gtt_mb": info.get("used_gtt_mb"),
                            "free_gtt_mb": info.get("free_gtt_mb")})
        log(f"    ctx {ctx}: loaded in {info.get('load_s')}s, planned "
            f"{info.get('planned_gib')} GiB, USED_GTT {info.get('used_gtt_mb')} MB")
        any_pass = False
        for run in range(1, runs + 1):
            _row, passed = attempt(ctx, run)
            any_pass = any_pass or passed
        if any_pass:
            last_pass = ctx
        elif first_fail is None:
            first_fail = ctx
        ds4.stop_server()
        time.sleep(3)
        return any_pass

    for rung in rungs:
        if time.time() - started > budget_s:
            log(f"    budget of {budget_min} min reached before rung {rung}; "
                f"recording it as not attempted")
            log_.write({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model_profile": profile,
                        "regime": caps.regime(profile),
                        "model_id": model, "dimension": "context",
                        "case_id": f"needle_{rung}", "run": 0,
                        "params": {"requested_ctx": rung, "architectural_max": arch_max},
                        "response_text": "", "reasoning_chars": 0, "usage": None,
                        "latency_s": None, "verdict": "skipped_budget",
                        "fail_reason": f"not attempted: {budget_min} min budget used up"})
            break

        est_s = runs * (FILL_FRACTION * rung / prefill_rate) + (load_hint_s.get("load_s") or 90)
        used_s = time.time() - started
        if used_s + est_s > budget_s:
            log(f"    rung {rung} would cost ~{est_s / 60:.0f} min and only "
                f"{(budget_s - used_s) / 60:.0f} min of budget is left; stopping")
            log_.write({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model_profile": profile,
                        "regime": caps.regime(profile),
                        "model_id": model, "dimension": "context",
                        "case_id": f"needle_{rung}", "run": 0,
                        "params": {"requested_ctx": rung, "architectural_max": arch_max,
                                   "estimated_cost_s": round(est_s)},
                        "response_text": "", "reasoning_chars": 0, "usage": None,
                        "latency_s": None, "verdict": "skipped_budget",
                        "fail_reason": "estimated cost exceeded the remaining time budget"})
            break

        if rung > arch_max:
            log_.write({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model_profile": profile,
                        "regime": caps.regime(profile),
                        "model_id": model, "dimension": "context",
                        "case_id": f"needle_{rung}", "run": 0,
                        "params": {"requested_ctx": rung, "architectural_max": arch_max},
                        "response_text": "", "reasoning_chars": 0, "usage": None,
                        "latency_s": None, "verdict": "fail",
                        "fail_reason": "above the model's architectural maximum"})
            log(f"    ctx {rung}: skipped, above architectural max {arch_max}")
            continue

        log(f"  rung {rung} (est ~{est_s / 60:.0f} min, {used_s / 60:.0f} min used)")
        load_and_probe(rung, runs=runs)

        if first_fail is not None:
            # Stop at the first failure, then bisect once down to 16k.
            if last_pass is not None and first_fail - last_pass > BISECT_RESOLUTION:
                lo, hi = last_pass, first_fail
                log(f"  bisecting between {lo} and {hi}")
                while hi - lo > BISECT_RESOLUTION:
                    mid = ((lo + hi) // 2) // 4096 * 4096
                    if mid <= lo or mid >= hi:
                        break
                    if time.time() - started + 1 * (FILL_FRACTION * mid / prefill_rate) + 90 > budget_s:
                        log(f"    budget stops the bisect before {mid}")
                        break
                    log(f"  bisect rung {mid}")
                    passed = load_and_probe(mid, runs=1)
                    if passed:
                        lo = mid
                        last_pass = mid
                    else:
                        hi = mid
                        first_fail = mid
            break

    log(f"  context done: last pass {last_pass}, first fail {first_fail}, "
        f"{(time.time() - started) / 60:.0f} min used of {budget_min}")


# ------------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profiles", default=",".join(PROFILES))
    ap.add_argument("--dimensions", default="speed,coding,vision,context")
    ap.add_argument("--results-dir", default=os.path.join(
        HERE, "results", time.strftime("%Y%m%d")))
    ap.add_argument("--context-budget-min", type=int, default=330,
                    help="per-model time budget for the context ladder of a resident model "
                         "(default 330 = 5.5 h)")
    ap.add_argument("--streaming-context-budget-min", type=int, default=None,
                    help="same budget for a streamed model, which reads from disk while it "
                         "prefills; default comes from bench/capabilities.py")
    ap.add_argument("--force", action="store_true", help="re-run dimensions that already have rows")
    ap.add_argument("--skip-context", action="store_true")
    ap.add_argument("--runs", type=int, default=3, help="runs per cell (default 3)")
    ap.add_argument("--only-cases", default=None,
                    help="comma list of case ids to restrict coding/vision to (harness smoke test)")
    ap.add_argument("--image", default=None,
                    help="force one engine image for every profile (default: the image "
                         "scripts/models.sh gives each profile)")
    ap.add_argument("--ladder", default=None,
                    help="comma list of ctx rungs to override the built-in ladder (smoke test)")
    args = ap.parse_args()
    global ENGINE_OVERRIDE
    ENGINE_OVERRIDE = args.image
    ds4.ENGINE_OVERRIDE = args.image
    only_cases = [c.strip() for c in args.only_cases.split(",")] if args.only_cases else None
    ladder = [int(x) for x in args.ladder.split(",")] if args.ladder else None

    os.makedirs(args.results_dir, exist_ok=True)
    raw_path = os.path.join(args.results_dir, "raw.jsonl")
    log_ = ds4.RawLog(raw_path)
    profiles = [p.strip() for p in args.profiles.split(",") if p.strip()]
    dims = [d.strip() for d in args.dimensions.split(",") if d.strip()]
    if args.skip_context:
        dims = [d for d in dims if d != "context"]

    log(f"results dir: {args.results_dir}")
    log(f"profiles: {profiles}  dimensions: {dims}")

    for profile in profiles:
        log(f"=== {profile} ===")
        arch_max, arch_key = architectural_max(profile)
        log(f"  architectural max from GGUF: {arch_max} ({arch_key})")
        vision_ok = caps.has_vision(profile)
        budget_min = caps.context_budget(profile, args.context_budget_min,
                                        args.streaming_context_budget_min)
        log(f"  regime: {caps.regime(profile)}  vision: "
            f"{'yes' if vision_ok else 'no'}  context budget: {budget_min} min")
        log(f"  engine: {engine_for(profile)}")

        def need(dim):
            if args.force:
                return True
            return not any(r.get("model_profile") == profile and r.get("dimension") == dim
                           for r in log_.read())

        todo = [d for d in ("speed", "coding", "vision") if d in dims and need(d)]
        if "vision" in todo and not vision_ok:
            # Not a zero. The dimension cannot run on this box for this
            # checkpoint, so the row records the reason and the report prints n/a.
            log("  dimension: vision skipped, no ROCm image path for this checkpoint")
            todo = [d for d in todo if d != "vision"]
            log_.write({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                        "model_profile": profile, "regime": caps.regime(profile),
                        "engine": engine_for(profile),
                        "model_id": None, "dimension": "capability",
                        "case_id": "vision", "run": 0,
                        "params": {"vision": False,
                                   "reason": caps.VISION_NA_LONG},
                        "response_text": "", "reasoning_chars": 0, "usage": None,
                        "latency_s": None, "verdict": "n/a",
                        "fail_reason": caps.VISION_NA_LONG})
        ctx_needed = "context" in dims and need("context")

        prefill_rate = words_per_token = None
        info = {}
        if todo:
            log(f"  loading {profile} at its profile default ctx")
            info = ds4.start_server(profile, ctx=None, vision=vision_ok, image=ENGINE_OVERRIDE)
            if not info.get("ready"):
                log(f"  LOAD FAILED: {info.get('failure')} :: {(info.get('log_tail') or '')[-300:]}")
                ds4.stop_server()
                continue
            model = info["model_ids"][0]
            log(f"  model id {model}, advertised ctx {info.get('advertised_ctx')}, "
                f"load {info.get('load_s')}s, planned {info.get('planned_gib')} GiB")
            log_.write({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model_profile": profile,
                        "regime": caps.regime(profile), "engine": engine_for(profile),
                        "model_id": model, "dimension": "load", "case_id": "profile_default",
                        "run": 0, "params": {"requested_ctx": None, "env": info.get("env"),
                                             "regime": caps.regime(profile),
                                             "vision": vision_ok,
                                             "architectural_max": arch_max,
                                             "architectural_max_source": arch_key,
                                             "advertised_ctx": info.get("advertised_ctx"),
                                             "load_s": info.get("load_s"),
                                             "planned_gib": info.get("planned_gib"),
                                             "kv_gib": info.get("kv_gib"),
                                             "resident_gib": info.get("resident_gib"),
                                             "used_gtt_mb": info.get("used_gtt_mb"),
                                             "free_gtt_mb": info.get("free_gtt_mb"),
                                             "model_ids": info.get("model_ids"),
                                             "model_name": info.get("model_name")},
                        "response_text": "", "reasoning_chars": 0, "usage": None,
                        "latency_s": info.get("load_s"), "verdict": "ok"})
            if "speed" in todo:
                log("  dimension: speed")
                dim_speed(profile, model, log_, None, None, runs=args.runs)
            if "coding" in todo:
                log("  dimension: coding")
                dim_coding(profile, model, log_, args.results_dir, runs=args.runs,
                           only_cases=only_cases)
            if "vision" in todo:
                log("  dimension: vision")
                dim_vision(profile, model, log_, runs=args.runs, only_cases=only_cases)
            if not ctx_needed:
                ds4.stop_server()
                time.sleep(3)
        else:
            model = None

        if ctx_needed:
            log("  dimension: context")
            if model is None:
                info = ds4.start_server(profile, ctx=None, vision=vision_ok, image=ENGINE_OVERRIDE)
                if not info.get("ready"):
                    log(f"  LOAD FAILED: {info.get('failure')}")
                    ds4.stop_server()
                    continue
                model = info["model_ids"][0]
            # The server is deliberately left running: the prefill measurement
            # needs it, and the first ladder rung restarts it anyway.
            dim_context(profile, model, log_, arch_max, budget_min,
                        runs=args.runs, ladder=ladder, vision=vision_ok,
                        advertised_ctx=info.get("advertised_ctx"))
        ds4.stop_server()

    log("all requested work finished")
    log(f"raw log: {raw_path}")


if __name__ == "__main__":
    main()