---
name: 20261129-benchmark_objective
date: 2026-11-29
session_type: benchmark, objective dimensions
depends_on: repo at commit b54b58c or later, Qwen3.8 and V4 Flash Vision downloaded
---

# Task: objective benchmark of Qwen3.8 vs DeepSeek V4 Flash vs GLM 5.3 Flash

## Why this task exists

The repo runs three local models through one `ds4-server` on an AMD Ryzen AI
MAX+ 395 (Strix Halo, `gfx1151`, 125.12 GiB RAM, 110 GiB GPU shared pool). The
question is which one to reach for. This task measures the four dimensions that
can be scored without human taste:

1. Maximum usable context window
2. Token output speed
3. Coding
4. Visual skills

A separate task (`tasks/20261129-benchmark_subjective.md`) covers writing,
planning, research and innovation, which need human judgement. **Do not score
subjective quality in this session.**

## Models under test

Load each with the existing scripts. Never hardcode model ids: read them from
`GET /v1/models` after the server is up, and record the mapping.

| Profile | Model | Quant | Extra flags |
|---|---|---|---|
| `v4flash-vision` | DeepSeek V4 Flash Vision Exp | IQ2_XXS | `VISION=1` |
| `glm53-q2` | GLM 5.3 Flash | Q2 | `VISION=1`, `--mtp` |
| `qwen38-q2` | Qwen3.8 Flash Next | Q2 | `VISION=1`, `--mtp`, `--prefill-chunk 1024` |

Use `v4flash-vision` rather than `v4-flash` so the vision dimension is
comparable: the 0731 text checkpoint cannot take images at all.

One model runs at a time. One container name, one port. Always
`scripts/stop-ds4.sh` before starting the next profile.

## Method rules that apply to every dimension

- **Fixed sampling.** `temperature: 0`, a fixed `seed`, `max_tokens` fixed per
  task and recorded. Thinking on for coding, off for the speed reference run.
  Record `reasoning_effort` and whether reasoning tokens appeared.
- **Three runs per cell, minimum.** Report median and spread. A single run is
  not a result.
- **Raw data first.** Append every request and response to
  `bench/results/<YYYYMMDD>/raw.jsonl` with fields: `ts`, `model_profile`,
  `model_id`, `dimension`, `case_id`, `run`, `params`, `response_text`,
  `reasoning_chars`, `usage`, `latency_s`, `verdict`. Every number in the report
  must be recomputable from that file with a script.
- **Never quote a figure from memory.** Compute every table cell from
  `raw.jsonl`, paste the script output into the report.
- **Record failures as results.** A model that refuses, truncates or times out is
  a finding, not a reason to retry silently. Note the attempt count.

## Dimension 1 — maximum usable context window

"Maximum context" means the largest `--ctx` that both loads and still works. A
server that accepts a huge context and then loses the needle is not a result.

1. Probe upward in this order: 8192, 16384, 32768, 65536, 98304, 126000, 131072,
   196608, 262144. Stop at the first failure, then bisect once between the last
   pass and the first failure.
2. For each ctx: start the server, wait for `/v1/models`, then run a
   needle-in-haystack test. Filler text of roughly the target length with a
   random six-digit code planted at about 90% depth. Ask for the code only.
3. A ctx **passes** only if the server loads **and** the needle is returned
   exactly.
4. Record for each attempt: `ctx`, load time, planned memory from
   `podman logs`, `USED_GTT` from `amd-smi`, needle result, and the failure mode
   if any (OOM at load, refusal, wrong answer, timeout).
5. Also record the context the server advertises in `/v1/models`.

Cost warning: long-context prefills are slow, especially on ROCm. Budget real
time for this dimension and run it before the others so a long run cannot eat
the whole session.

## Dimension 2 — token output speed

1. One fixed prompt, one fixed output shape. Reuse `scripts/bench-ds4.sh`.
2. Three runs each, thinking on. Report median decode tok/s, time to first
   token, time to first answer token, and the spread across runs.
3. One extra reference run per model with thinking off
   (`reasoning_effort: none` or the equivalent the server accepts) so the
   thinking cost is visible separately.
4. Record prefill speed once per model using a fixed ~4k-token prompt.

## Dimension 3 — coding

1. Write 8 held-out tasks in `bench/cases/coding/`. Each is one file:
   a prompt, a function signature, and a hidden test suite.
2. **Do not use HumanEval, MBPP or other public items.** Write original tasks so
   memorised answers cannot inflate the score. Cover: string handling, a bug fix
   in given code, an off-by-one edge case, a small data-structure task, parsing,
   recursion with a base case, integer overflow awareness, and one task where the
   obvious solution is O(n^2) and must be improved.
3. Single shot per run: one prompt, one answer, no repair loop. Record whether
   the model produced runnable code at all.
4. Score mechanically: extract the code, run the hidden tests with `python3` in a
   temporary directory, record pass/fail per test. No model judges this.
5. Report pass rate per model and per task, plus the tasks every model failed.

## Dimension 4 — visual skills

1. **First probe the image input format.** The server is OpenAI-compatible, but
   confirm how it accepts an image before building cases: try a base64 data URL
   in a `content` array, and if that fails check `ds4-server --help` and the ds4
   docs for the accepted shape. Record the working format in the report. Do not
   guess.
2. Generate the images yourself with matplotlib or PIL so the correct answers are
   known exactly, in `bench/cases/vision/`:
   - a bar chart with five known values, ask for the largest
   - a line chart crossing a known axis value, ask at which x
   - a grid of N shapes of two kinds, ask how many of one kind
   - a rendered word, ask what it says
   - a simple flowchart, ask how many decision diamonds
3. **Include a control.** For each image, also send the same question with no
   image and no textual hint. If the model answers correctly without the image,
   the case proves nothing. Drop or flag such cases.
4. Score exact-match where the answer is a number or a word. For free-text
   description, grade with the `aiand` API model against a written reference
   answer, and record the model's verdict plus its reasoning so the score is
   auditable.
5. Record per case: model, image, question, reference answer, model answer,
   verdict, and whether the control answered correctly.

## Deliverables

- `bench/run_objective.py` (or a small set of scripts) that can re-run the whole
  objective benchmark from scratch.
- `bench/results/<YYYYMMDD>/raw.jsonl` — every request and response.
- `bench/results/<YYYYMMDD>/objective.md` — the report:
  - one summary table across the three models and four dimensions
  - one section per dimension with method, numbers, and what the numbers mean
  - a **Limitations** section that states plainly: one machine, one quantization
    per model (all low-bit, so these are not the models' best weights), ROCm
    only, three runs per cell, and that the vision dimension was graded partly
    by another model
  - a "what I would use this for" paragraph, one line per model
- `TODO.md` updated, and one commit for the harness plus one for the results.

## Exit criteria

- [ ] Every summary number recomputed from `raw.jsonl` by a script that is committed
- [ ] All three models loaded and answered at least once in every dimension
- [ ] Context dimension reports both "loads" and "passes needle" separately
- [ ] Vision dimension has a control result for every case
- [ ] No subjective quality claim anywhere in the report
- [ ] `git status` clean after the final commit

## Traps found the hard way in this repo

- `hf` writes to a hidden `.incomplete` file and batches chunks in its Xet cache,
  so progress sits still and then jumps. Trust the average rate.
- The container publishes the port as soon as it is created, before the model is
  loaded. Readiness means `/v1/models` answers, not that the port is open.
- `/v1/models` reports the **running** `--ctx`, not the model's architectural
  maximum. For GLM the log says `model max=1048576` while the API says 32768.
- A reasoning model with a small `max_tokens` spends the whole budget thinking
  and returns an empty answer with `finish_reason: length`. Always check
  `finish_reason` before scoring.
- `bench-ds4.sh` once had a base URL missing `/v1` and a decode window that
  excluded reasoning time. Both are fixed; do not reintroduce either pattern.