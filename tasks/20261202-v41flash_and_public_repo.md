---
name: 20261202-v41flash_and_public_repo
date: 2026-12-02
session_type: benchmark, four-model re-run, public repo
depends_on: repo at commit ecf8a1b or later, ~400 GiB free disk, 12-14 h of bandwidth
---

# Task: add DeepSeek V4.1 Flash, re-run both benchmarks, publish the repo

## Why this task exists

The repo currently compares three models that all fit the box resident:
DeepSeek V4 Flash Vision, GLM 5.3 Flash, Qwen3.8 Flash Next. The human wants to
add DeepSeek V4.1 Flash 1017, re-run both benchmarks with four models, and
publish the repo publicly (shared with AMD and the DS4 author).

V4.1 Flash is not a like-for-like swap. It is 340.60 GiB, it cannot be resident,
and it runs from disk with `--ssd-streaming`. Any report that puts its numbers
next to the resident models' numbers without saying so is misleading.

## The vision question, answered on 2026-12-02

The question was: is there a V4.1 Flash 1017 model with vision? Answer: **the
weights exist; the supported ROCm path does not.**

| Fact | Evidence |
|---|---|
| A 1017 vision encoder exists | `antirez/deepseek-v4.1-flash-gguf` → `DeepSeek-V4.1-Flash-Vision.gguf`, 970,555,552 bytes. Its README pairs it with the 1017 IQ2_XXS/Q2_K imatrix file. |
| A ROCm-tested 1017 pair also exists | `kyuz0/deepseek-v4.1-flash-gguf` → `DeepSeek-V4.1-Flash-1017-Q2.gguf` (365,713,686,528 bytes) + `DeepSeek-V4.1-Flash-1017-vision-BF16.gguf` (970,555,552 bytes). |
| Upstream says V4.1 vision is Metal-only | `antirez/ds4` `docs/MODELS.md`: "V4.1 Flash vision is currently Metal-only"; "vision requires Metal". `docs/STRIX_HALO.md`: "V4.1 vision and network TP are not supported on ROCm." |
| A fork claims ROCm vision with a patch | `kyuz0/deepseek-v4.1-flash-gguf` README: tested on gfx1151 + ROCm 10.0 with `kyuz0/ds4` at `f46631e` plus three overlays; **1017 vision additionally needs `compatibility/vision-checkpoint-1017.patch` applied before building**. |
| The installed toolbox image is prebuilt | `ds4-server --help` inside `kyuz0/strix-halo-ds4-toolbox:rocm-10.0` exposes `--vision` and `--ssd-streaming`, but nothing in the image proves the 4.1 vision patch is in it. `[Unverified]` until Stage 1 tries it. |

Sources read on 2026-12-02:
`huggingface.co/api/models/antirez/deepseek-v4.1-flash-gguf`,
`huggingface.co/api/models/kyuz0/deepseek-v4.1-flash-gguf`,
`raw.githubusercontent.com/antirez/ds4/master/docs/MODELS.md`,
`raw.githubusercontent.com/antirez/ds4/master/docs/STRIX_HALO.md`.

Consequence: the main benchmark runs V4.1 as **text-only**, and its vision cell
is `n/a` with a reason, never `0/18`. Stage 3b is the separate, optional attempt
to get ROCm vision working from a patched build. It does not touch the main
table.

## Decisions already taken

- **Option A**: keep all four models. V4 Flash Vision stays as the resident
  DeepSeek comparison; V4.1 Flash is a fourth column.
- **Single judge** for the subjective packet, with the limitation stated.
- **MIT licence**.
- The download and the implementation happen in the next session, not this one.

## Models under test

| Profile | Model | Regime | Vision on ROCm |
|---|---|---|---|
| `v4flash-vision` | DeepSeek V4 Flash Vision Exp IQ2_XXS | resident | yes |
| `glm53-q2` | GLM 5.3 Flash Q2 | resident | yes |
| `qwen38-q2` | Qwen3.8 Flash Next Q2 | resident | yes |
| `ds41f-q2` | DeepSeek V4.1 Flash 1017 IQ2_XXS/Q2_K | SSD streaming | **no** |

## Stage 0 — download, start this first

The download is the long pole and blocks everything. Start it before any code.

- [ ] Confirm free disk ≥ 400 GiB (`df -h ~`). The model is 340.60 GiB and the
      repo plus results need the rest.
- [ ] `hf download antirez/deepseek-v4.1-flash-gguf DeepSeek-V4.1-Flash-1017-IQ2_XXS-Q2_K-imatrix.gguf --local-dir ~/ds4`
- [ ] `hf download antirez/deepseek-v4.1-flash-gguf DeepSeek-V4.1-Flash-Vision.gguf --local-dir ~/ds4`
- [ ] Exit check: exact byte counts 365,713,686,528 and 970,555,552, GGUF magic
      bytes present, `hf` reported no error.
- [ ] Record the SHA-256 of both files in the runbook.

Do not switch the profile to the `kyuz0` 1017 Q2 in this stage. The existing
`ds41f-q2` profile already names the `antirez` file and its bytes, and the
`antirez` README documents that exact pairing. The `kyuz0` pair is only for
Stage 3b, and only if Stage 3b is approved — it is a different quantization of
the same checkpoint and would need a second 340 GiB download.

## Stage 1 — runtime validation, with a hard gate

Nothing below this line is worth doing if V4.1 is unusable on this box.

- [ ] `scripts/start-ds4.sh ds41f-q2` with `CTX=4096` (the profile default).
- [ ] Measure with one short prompt, thinking off: first-answer latency and
      decode tokens/s. `scripts/bench-ds4.sh` already measures both.
- [ ] Try `CTX=32768`. Record whether it loads, and the memory numbers from
      `podman logs`.
- [ ] Watch the disk while it decodes (`iostat -x 1`, or `amdgpu_top` for GTT).
      The point is whether Engram reads keep up, not just the token rate.
- [ ] Try one vision request with `VISION=1` and the encoder, and record the
      exact error if it fails. This is the empirical test of the doc claim.
- [ ] **Gate:** if decode is under ~2 tok/s, or the first answer at 4k takes
      more than ~5 minutes, stop the benchmark plan. Write the finding up as
      "not usable for interactive work on this box" and skip to Stage 4. That is
      a legitimate result and a useful one for AMD.

## Stage 2 — harness changes

Four models means the position letter set grows and the capability map becomes
real. Enumerated, because these are easy to half-do:

`bench/run_objective.py`
- [ ] `PROFILES` gains `ds41f-q2`.
- [ ] Add a capability map: `vision` per profile, and `streaming` per profile.
      `start_server(..., vision=CAPS[p]["vision"])` — `start-ds4.sh` errors when
      `VISION=1` and the profile has no encoder.
- [ ] `dim_vision` is skipped for a profile with no vision, and the report row
      says `n/a (no ROCm encoder for this checkpoint)`, not `0/18`.
- [ ] The context ladder gets a per-model time budget; the existing
      `--context-budget-min` flag is per model already, but a streamed model
      needs its own number.
- [ ] Every row records `regime: resident|streaming` so the report can label it.

`bench/report_objective.py` and `bench/report_template.md`
- [ ] Fourth column, `n/a` cells for V4.1 vision, and a `Regime` column.
- [ ] Prose that says a streaming number and a resident number are not the same
      measurement.

`bench/run_subjective.py`
- [ ] `PROFILES` gains `ds41f-q2`; `POSITIONS = ("A", "B", "C", "D")`;
      `MIN_PER_POSITION = 2` (44 answers, 4 positions).
- [ ] `_answer_block` regex `^### Answer [ABC]$` → `[A-D]`.
- [ ] Packet instruction text: "labelled A, B, C" → "A to D".
- [ ] Update the selftest fixtures for four columns.

`bench/unblind_subjective.py`
- [ ] `parse_scores` expects 4 cells per row, not 3.
- [ ] `total_cells` becomes 188 (was 141); the selftest fixtures need four
      columns.
- [ ] Report tables gain a fourth column.

Run both `--selftest` suites before generating anything.

## Stage 3 — re-run both benchmarks

One results directory for the whole four-model run. Do not overwrite
`bench/results/20261130` or `bench/results/20261201`.

- [ ] `python3 bench/run_objective.py --results-dir bench/results/<newdate>`
      Budget 20-30 h. The three-model run took 16.4 h; the streamed model is
      unknown until Stage 1.
- [ ] `python3 bench/run_subjective.py --results-dir bench/results/<newdate>`
      44 generations, roughly 4-6 h.
- [ ] `python3 bench/run_objective.py --verify` equivalent / `report_objective.py`
- [ ] `python3 bench/run_subjective.py --verify` must pass every check.
- [ ] The human scores the packet blind: 188 cells, about 1.5-2 h.
- [ ] `python3 bench/unblind_subjective.py --check-only` → 188/188, then
      `--confirm-scores-complete --write-report`.

## Stage 3b — optional, needs a decision first

Only if the human wants ROCm vision for V4.1 badly enough to leave the prebuilt
image. This does not touch the main benchmark table.

- [ ] Clone `kyuz0/ds4` at `f46631e`, apply the three overlays in the order the
      model card lists, then `compatibility/vision-checkpoint-1017.patch`.
- [ ] Build for ROCm inside the toolbox, run one vision case, record pass/fail.
- [ ] If it works, publish it as its own short note with the exact commit and
      patch, and say that it is a source build, not the shipped image.

Cost: a source build plus a second 340 GiB download if the `kyuz0` language file
is required. Do not start it without an explicit yes.

## Stage 4 — public repo

- [ ] `LICENSE`: MIT, with the copyright holder name supplied by the human
      (do not invent one).
- [ ] Top-level `README.md`: what this is, **what it is not** (one machine, one
      judge, low-bit quantizations, not a leaderboard), hardware, how to
      reproduce, results index, licence, and a line saying no credentials are in
      the repo.
- [ ] Scrub absolute user paths. Known hits: `bench/results/20261201/subjective_key.json`
      (`results_dir`) and `bench/results/20261130/raw-attempt1-budget2048.jsonl`
      (a traceback inside a model's output). Use a scripted `/home/<user>` →
      `/home/user` substitution, count the replacements, and record the
      substitution in `bench/results/PROVENANCE.md` so the edit is auditable.
- [ ] Secret scan of the **full history**, not just the tree:
      `git log -p --all | grep -cE '<patterns>'`, print counts only. The only
      known hit today is the `~/.pi/agent/auth.json` *path* in
      `bench/run_objective.py`, which is fine; a key value is not.
- [ ] Note in the README that `pi/models.ds4.json` contains the placeholder key
      `dsv4-local`, which is a local dummy, not a credential.
- [ ] Check the repo name: the folder still says `proj-deepseek-v4-flash-ds4`
      while the content now covers four models. Suggest `strix-halo-ds4-benchmarks`.
- [ ] Tag `v1.0.0` so published numbers map to a commit.
- [ ] Do not publish weights (already gitignored) or any HF token.

## Exit criteria

- [ ] V4.1 loads on ROCm with SSD streaming; decode tok/s and first-answer
      latency recorded, or a documented "not usable" with the measurement behind it
- [ ] V4.1's vision cell reads `n/a` with a reason, never `0/18`
- [ ] All four models in one results directory; every report number recomputed by
      script from the raw logs
- [ ] Subjective packet: four positions, no model identity (grep check), every
      model in every position at least twice
- [ ] 188/188 score cells filled before un-blinding; `scores_confirmed_at` set
- [ ] Report states single judge, sample sizes per dimension, low-bit
      quantizations, and that resident and streaming numbers are not comparable
- [ ] MIT `LICENSE` with a real copyright holder, top-level `README.md`
- [ ] No absolute user paths; secret scan of full history clean; `v1.0.0` tagged

## Time budget

| Stage | Machine time | Human time |
|---|---|---|
| 0 download | 12-14 h | ~5 min of checks |
| 1 validation | 1-2 h | reads the gate result |
| 2 harness | ~30 min of test runs | 1 session |
| 3 objective | 20-30 h | none |
| 3 subjective | 4-6 h | 1.5-2 h of scoring |
| 4 publish | minutes | ~1 session |
| 3b (optional) | 4-8 h build + 14 h download | decision only |

## What not to do

- Do not retrain or requantize anything.
- Do not overwrite the 20261130 or 20261201 results.
- Do not merge the old subjective scores with the new ones.
- Do not publish model weights.
- Do not claim V4.1 vision on ROCm works until a vision request actually passes.