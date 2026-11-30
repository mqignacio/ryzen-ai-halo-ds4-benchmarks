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

**The question this answers:** at how many tokens can each model actually be
used on this machine, right now, with 125.12 GiB of RAM and a 110 GiB GPU
shared pool? The answer is one number per model. It is not the model's
architectural maximum and it is not what the spec sheet claims.

Three separate numbers exist and they must not be confused:

| Number | Where it comes from | What it means |
|---|---|---|
| Architectural max | the GGUF / server log (`GLM session ctx=... (model max=1048576)`) | what the model was trained for |
| Advertised ctx | `GET /v1/models` -> `context_length` | what this server was started with |
| **Usable local max** | this dimension | **the largest ctx that loads and still answers correctly here** |

The deliverable is the third one. Report the other two beside it so the gap is
visible.

### Procedure

1. **Measure prefill throughput first**, with one ~8k-token prompt. Long prefills
   are slow on ROCm and this number decides how far up the ladder you can afford
   to go. Record it.
2. **Probe upward:** 8192, 16384, 32768, 65536, 98304, 126000, 131072, 196608,
   262144, 393216, 524288, then the architectural max. Stop at the first
   failure and bisect once between the last pass and that failure, to within 16k.
3. **Fill the window, do not just set it.** The needle test must use filler that
   reaches at least 95% of the requested ctx, confirmed by `prompt_tokens` in the
   response `usage` block. A 5k prompt sent to a server started with `--ctx
   262144` proves nothing about 262144. Record the achieved `prompt_tokens` for
   every attempt.
4. **The needle** is a random six-digit code planted at about 90% depth in the
   filler. Ask for the code only, `max_tokens` 32, thinking off.
5. **A ctx passes only if** the server loads, the prefill completes, and the code
   comes back exactly. Loading is not passing.
6. **Record per attempt:** requested ctx, achieved `prompt_tokens`, load time,
   planned memory from `podman logs`, `USED_GTT` and `FREE_GTT` from `amd-smi`,
   prefill seconds, needle answer, pass or fail, and the failure mode (OOM at
   load, allocation refused, wrong answer, timeout).

### Time budget

This dimension can run for hours if left unguarded. Estimate the cost of each
rung from the measured prefill rate before starting it, and give each model a
budget of about 90 minutes. If the budget runs out:

- Report the largest ctx that **passed**, not the largest that was attempted.
- State plainly that the ceiling found was **time, not memory**, and that a
  larger ctx may still work.
- Never round a partial probe up into a claim.

### What to report per model

One headline row per model:

| Model | Usable local max | Architectural max | Advertised ctx | Memory at max | Prefill at max | First answer at max |
|---|---|---|---|---|---|---|

Then one line of plain English per model, for example: "GLM 5.3 Flash is usable
up to about N tokens here; beyond that the load fails with X. At N the first
answer takes about Y seconds because the prefill dominates."

### The practical caveat to state in the report

A context that loads is not automatically a context you want to sit in front of.
Report time to first answer at the max ctx. If prefill at that size takes longer
than a few minutes, say so, and say that the practical working context is lower
than the usable maximum. Give both numbers: usable maximum, and the largest size
that still answers in a tolerable time. Say what "tolerable" was taken to mean
(for example, under 60 seconds to first answer).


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

1. **The image input format is already confirmed** — do not re-probe it. The
   server accepts the standard OpenAI shape: a `content` array with a
   `{"type":"text"}` part and an
   `{"type":"image_url","image_url":{"url":"data:image/png;base64,..."}}` part.
   Verified on `qwen3.8-flash-next` with `VISION=1`: a 480x200 PNG reading
   "7391" came back as `7391`, `finish_reason: stop`, 160 prompt tokens.
   Start each profile with `VISION=1 scripts/start-ds4.sh <profile>`, or the
   image part is ignored.
2. Generate the images yourself with matplotlib or PIL so the correct answers are
   known exactly, in `bench/cases/vision/`:
   - a bar chart with five known values, ask for the largest
   - a line chart crossing a known axis value, ask at which x
   - a grid of N shapes of two kinds, ask how many of one kind
   - a rendered word, ask what it says
   - a simple flowchart, ask how many decision diamonds
3. **Include a control, and give it the same `max_tokens` as the real case.** For
   each image, send the same question with no image and no textual hint. If the
   model answers correctly without the image, the case proves nothing. Note that
   a reasoning model may burn the whole budget thinking about the missing image
   and return empty text with `finish_reason: length`; that is a pass for the
   control (it did not answer) but it must be recorded as such, not silently
   treated as an error. This already happened once on Qwen: 300 tokens, 1285
   reasoning chars, empty content.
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
- [ ] Context dimension gives one **usable local max** per model, with the
      architectural max and advertised ctx beside it, and the achieved
      `prompt_tokens` recorded for every attempt
- [ ] If any model's probe stopped on the time budget, the report says the ceiling
      was time, not memory, and does not round up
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