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
- **Stage 3b approved**: attempt ROCm vision for V4.1. If it fails, publish the
  text-only four-model result and record the failure with the error text. The
  text-only result is the deliverable either way; 3b can only add to it.
- **Repo names decided**: local folder `proj-ryzen-ai-halo-ds4-benchmarks` (the
  human renames it), public repo `ryzen-ai-halo-ds4-benchmarks`. The human creates
  the GitHub remote when this plan says the tree is ready, not before.
- The download and the implementation happen in the next session, not this one.

## Models under test

| Profile | Model | Regime | Vision on ROCm |
|---|---|---|---|
| `v4flash-vision` | DeepSeek V4 Flash Vision Exp IQ2_XXS | resident | yes |
| `glm53-q2` | GLM 5.3 Flash Q2 | resident | yes |
| `qwen38-q2` | Qwen3.8 Flash Next Q2 | resident | yes |
| `ds41f-q2` | DeepSeek V4.1 Flash 1017 IQ2_XXS/Q2_K | SSD streaming | **no** |

## Next session — stages 0, 2 and 1, in that order

The download blocks everything, so it starts first and runs in the background
while the harness work happens. Do not sit and wait for it.

1. **Stage 0 first:** check free disk, then start the download in the background
   with a log file. Record the PID and the log path.
2. **Stage 2 while it downloads:** the four-model harness changes and both
   selftests, one commit. This does not need the model on disk — build a packet
   from fixture answers to prove the four-position path works.
3. **Stage 0 exit checks**, then **Stage 1**, the validation gate.
4. Report the gate numbers. If the gate passes, start the Stage 3 objective run
   in the background (it is resumable) and report its log path. If it fails,
   stop and write the finding up as the result.

Not in this session: Stage 3b (it needs Stage 3's text-only result first),
Stage 4 (publish), the folder rename (the human does it), and any GitHub remote.

## Stage 0 — download, start this first

The download is the long pole and blocks everything. Start it before any code.

Driver: `scripts/pull-v41-set.sh`. Started 2026-12-02 12:45 PST as PID 2379088,
log at `logs/pull-v41-20261202.log`. The two encoders finished first, as planned.

**The language model download failed at about 80% and the partial file was
deleted.** At 21:20 PST the Hub's Xet path stopped with `RuntimeError: Task
error: File reconstruction error: CAS Client Error: Request middleware error:
error sending request for url (https://us.aws.cdn.hf.co/xorbs/default/2588daa...)`
and removed the `.incomplete` file on the way out, so about eight hours of
transfer were lost. The plain `hf` path is not an option for this file: it
refuses with "The file is too large to be downloaded using the regular download
method."

The signed CDN URL does serve HTTP byte ranges (`206` with
`content-range: bytes a-b/365713686528`), so the retry uses
`scripts/fetch-resumable.sh`: 8 contiguous parts, a fresh signed URL every pass,
then a byte-count and SHA-256 check against the Hub's LFS object id. Restarted
22:28 PST, log at `logs/pull-v41-model-20261202.log`.

**The first range run produced the right size and the wrong SHA-256.** At 09:53
on 2026-12-03 the eight parts assembled to exactly 365,713,686,528 bytes and
hashed to `5420ed66…`, not `5296e85f…`. Cause: the script appended curl's output
directly into the part file, and `curl --retry` re-sent the same range, so four
parts (1, 3, 4, 7) received a section twice, grew past their range, and were
truncated to the right size with wrong bytes inside. Fix: each attempt now writes
to a scratch file and appends at most the bytes the part still needs, so a
duplicate range cannot corrupt anything. The four suspect parts were deleted and
re-fetched; the other four were left in place because no overshoot was logged for
them. Repair started 10:01 on 2026-12-03, log at
`logs/pull-v41-repair-20261203.log`.

The mechanism was proved first on the 0.90 GiB encoder: killed at 27.85%,
resumed from disk, finished, hash matched.

- [x] Confirm free disk ≥ 400 GiB (`df -h ~`). 1.3 TiB available, 611 G used of
      1.9 T on `/`, so the requirement passes with room for the repo and results.
- [ ] `hf download antirez/deepseek-v4.1-flash-gguf DeepSeek-V4.1-Flash-1017-IQ2_XXS-Q2_K-imatrix.gguf --local-dir ~/ds4`
      first attempt failed at about 80% and deleted the partial; re-started with
      `scripts/fetch-resumable.sh` and 8 parts
- [x] `hf download antirez/deepseek-v4.1-flash-gguf DeepSeek-V4.1-Flash-Vision.gguf --local-dir ~/ds4`
- [x] `hf download kyuz0/deepseek-v4.1-flash-gguf DeepSeek-V4.1-Flash-1017-vision-BF16.gguf --local-dir ~/ds4`
- [x] Exit check: exact byte counts — 365,713,686,528 for the language model,
      970,555,552 for each encoder — GGUF magic bytes present. All three hashes
      equal the Hub's own LFS object ids, so this is the published file, not
      merely a file of the right size.
- [x] `sha256sum` the two encoders and compare. **They differ**: the antirez
      encoder is `cc283f03…` and the kyuz0 encoder is `861f1097…`. So Stage 3b
      cannot assume the antirez language file pairs with the kyuz0 patch. Note
      that the kyuz0 repo also publishes `DeepSeek-V4.1-Flash-Vision.gguf` and
      that file *is* byte-identical to the antirez encoder; the
      `-1017-vision-BF16` file is the one that differs. The decision stays with
      the human and stays out of this session.
- [x] Record the SHA-256 of every file in the runbook.

Start with the `antirez` pair. Do not switch the main profile to the `kyuz0`
1017 Q2 in this stage: it is a different quantization of the same checkpoint
and the `antirez` README documents the pairing the profile already names.

The `kyuz0` encoder is downloaded only because it is 0.90 GiB and its SHA-256
tells us whether Stage 3b can reuse the language file we already have. If the
encoders differ, Stage 3b needs the `kyuz0` 1017 Q2 (a second 340.60 GiB) or it
stays blocked — that decision is made with the hashes in hand, not before.

## Stage 1 — runtime validation, with a hard gate

Nothing below this line is worth doing if V4.1 is unusable on this box.

- [x] `scripts/start-ds4.sh ds41f-q2` with `CTX=4096` (the profile default).
- [x] Measure with one short prompt, thinking off: first-answer latency and
      decode tokens/s. `scripts/bench-ds4.sh` already measures both.
- [x] Try `CTX=32768`. Record whether it loads, and the memory numbers from
      `podman logs`.
- [x] Watch the disk while it decodes (`iostat -x 1`, or `amdgpu_top` for GTT).
      The point is whether Engram reads keep up, not just the token rate.
- [x] Try one vision request with `VISION=1` and the encoder, and record the
      exact error if it fails. This is the empirical test of the doc claim.
- [x] **Gate:** if decode is under ~2 tok/s, or the first answer at 4k takes
      more than ~5 minutes, stop the benchmark plan. Write the finding up as
      "not usable for interactive work on this box" and skip to Stage 4. That is
      a legitimate result and a useful one for AMD.

### Measured 2026-12-05, host clock 00:15 to 00:30 (UTC+8, printed as PST)

Neither `iostat` nor `amdgpu_top` is installed on this box, so the disk watch is
`scripts/watch-io.sh`, which reads sectors from `/proc/diskstats` and USED_GTT
from `amd-smi`. Both CSVs are in `logs/`.

| Measure | 4k | 32k |
|---|---|---|
| Load to listening | ~4 s (4.25 s measured by the harness) | ~4 s |
| Planned memory | 89.52 GiB | 90.89 GiB |
| USED_GTT during the run | 92,623 MB of 112,640 | 94,029 MB |
| Decode, thinking off | 8.06 tok/s | 8.56 tok/s |
| First answer, thinking off (21-token prompt) | 6.65 s | 5.60 s |
| Decode, thinking on (`bench-ds4.sh`) | 9.5 tok/s | 9.3 tok/s |
| First token / first answer, thinking on | 8.45 s / 75.38 s | 7.39 s / 41.81 s |
| Prefill at ~28k tokens | — | 319.6 tok/s (27,913 tokens in 87.3 s), needle code returned |
| Disk read during the run | median 502 MiB/s, max 8.1 GiB/s | median 564 MiB/s |

**The gate passes.** Decode is 8.1 to 9.5 tok/s against a 2 tok/s floor, and the
first answer at 4k is 6.65 s against a 5 minute ceiling. Load is about 4 s
because only 9.37 GiB of static weights are mapped; the 71.51 GiB expert cache
and the Engram tables stay on the disk. The disk is not the limit: it delivers a
median of about 500 MiB/s while the GPU decodes at 9 tok/s.

`scripts/bench-ds4.sh` had a bug that this stage exposed: its base URL already
ended in `/v1`, so the model-id lookup asked for `/v1/v1/models` and got a 404.
The 20261130 rows hid it because the harness always passes an explicit model id.
Fixed.

### The vision test contradicts the task file, and the human must decide

The task file was written on the premise that V4.1 vision is Metal-only on ROCm,
so the main table would print `n/a`. The empirical result is different:

- `VISION=1` with the profile's own antirez encoder does not start. The shipped
  image exits with `ds4: DeepSeek vision sidecar does not match the language
  checkpoint`. So the encoder and the checkpoint are validated as a pair.
- `VISION=1` with the kyuz0 `-1017-vision-BF16` encoder starts, maps a 0.90 GiB
  auxiliary model, and logs `vision embedding encoded; cache=3622530 bytes`.
- All six vision cases then returned the correct answer: `68`, `6`, `4`,
  `KESTREL`, `3`, and a correct trend sentence. One run per case, thinking on.
- The no-image control on `v1_bar_max` answered `0`, not `68`, so that case is
  measuring vision and not a lucky guess.

[Unverified] whether the shipped image already contains the
`vision-checkpoint-1017.patch` that the kyuz0 README says is needed. What is
verified is that the shipped image accepts the kyuz0 1017 encoder and returns
correct answers on six cases.

Two decisions follow, and both belong to the human:

1. Should the capability map flip to `vision: True` for `ds41f-q2`, with the
   kyuz0 encoder as its `MODEL_VISION_FILE`, so the main table measures V4.1
   vision instead of printing `n/a`? The 2026-12-02 decision was taken from
   documentation, and the documentation does not match this box.
2. Is Stage 3b (a patched build) still worth 4 to 8 hours, when the shipped image
   already answers six of six? Nothing in Stage 3b can change the main table
   either way.

## Stage 2 — harness changes

Four models means the position letter set grows and the capability map becomes
real. Enumerated, because these are easy to half-do:

`bench/run_objective.py`
- [x] `PROFILES` gains `ds41f-q2`.
- [x] Add a capability map: `vision` per profile, and `streaming` per profile.
      `start_server(..., vision=CAPS[p]["vision"])` — `start-ds4.sh` errors when
      `VISION=1` and the profile has no encoder.
- [x] `dim_vision` is skipped for a profile with no vision, and the report row
      says `n/a (no ROCm encoder for this checkpoint)`, not `0/18`.
- [x] The context ladder gets a per-model time budget; the existing
      `--context-budget-min` flag is per model already, but a streamed model
      needs its own number.
- [x] Every row records `regime: resident|streaming` so the report can label it.

The capability map lives in `bench/capabilities.py`, one module imported by all
five scripts, so no file can keep three models while another keeps four. It is
cross-checked against `MODEL_SSD` in `scripts/models.sh`, which is what the
server actually does.

`bench/report_objective.py` and `bench/report_template.md`
- [x] Fourth column, `n/a` cells for V4.1 vision, and a `Regime` column.
- [x] Prose that says a streaming number and a resident number are not the same
      measurement.

`bench/run_subjective.py`
- [x] `PROFILES` gains `ds41f-q2`; `POSITIONS = ("A", "B", "C", "D")`;
      `MIN_PER_POSITION = 2` (44 answers, 4 positions).
- [x] `_answer_block` regex `^### Answer [ABC]$` → `[A-D]`.
- [x] Packet instruction text: "labelled A, B, C" → "A to D".
- [x] Update the selftest fixtures for four columns.

`bench/unblind_subjective.py`
- [x] `parse_scores` expects 4 cells per row, not 3.
- [x] `total_cells` becomes 188 (was 141); the selftest fixtures need four
      columns.
- [x] Report tables gain a fourth column.

Also changed, because the fourth model made them wrong or made the gate
impossible to pass: `bench/check_report.py` (a profile with no vision is exempt
from the vision requirement, and the n/a cell is checked as a cell), and
`bench/ds4_client.py` (every chat row carries `regime`).

Proof, not a compile: `bench/selftest_four_models.py` builds a synthetic
`raw.jsonl` and `raw_subjective.jsonl` for the four profiles and runs the real
entry points against them. 33 checks, all pass, including two negative ones (a
blank packet is refused at 0/188, and `check_report.py` goes red when the vision
controls and the `regime` field are removed).

Run both `--selftest` suites before generating anything.

## Stage 3 — re-run both benchmarks

One results directory for the whole four-model run. Do not overwrite
`bench/results/20261130` or `bench/results/20261201`.

- [ ] `python3 bench/run_objective.py --results-dir bench/results/<newdate>`
      Budget 20-30 h. The three-model run took 16.4 h; the streamed model is
      unknown until Stage 1.
      **Started 2026-12-05 00:33 (host clock, UTC+8 printed as PST)** as systemd
      user unit `obj-20261205`, results in `bench/results/20261205`, log at
      `logs/objective-20261205.log`. Order is the three resident models, then
      `ds41f-q2`. Stop with `systemctl --user stop obj-20261205`; it resumes,
      because a `(profile, dimension)` pair that already has rows is skipped.
- [ ] `python3 bench/run_subjective.py --results-dir bench/results/<newdate>`
      44 generations, roughly 4-6 h.
- [x] Objective run finished 2026-12-05 17:24 in 16.84 h with 320 rows, then the
      V4.1 context ladder was re-run on its own after a harness fix and finished
      2026-12-06 01:52. 349 rows in total.
- [x] `report_objective.py` generated `bench/results/20261205/objective.md`, and
      `check_report.py` passes all 13 exit criteria.
- [ ] `python3 bench/run_subjective.py --verify` must pass every check.
- [x] The human scores the packet blind: 188 cells, about 1.5-2 h.
- [x] `python3 bench/unblind_subjective.py --check-only` → 188/188, then
      `--confirm-scores-complete --write-report`. `scores_confirmed_at`
      2026-12-08T22:15:57+0800. The judge used only 1, 3 and 5, with 143 of 188
      cells at 5, and the report states that.

## Stage 3b — ROCm vision for V4.1, approved — **dropped 2026-12-08**

Dropped by the human. The shipped image already answers six of six vision cases
with the kyuz0 1017 encoder, so the vision dimension is now measured in the main
table directly (see the note under Stage 1 and Stage 3). A patched build cannot
improve on a measurement that already exists, and mixing a patched runtime into a
table where the other three models use the shipped image would be a confound. The
patch attempt is not run.



Run this after Stage 3 has produced the text-only result, so a failure costs
nothing. The main table is never blocked by this stage.

- [ ] Clone `kyuz0/ds4` at `f46631e`, apply the three overlays in the order the
      model card lists, then `compatibility/vision-checkpoint-1017.patch`.
- [ ] Build for ROCm inside the toolbox. Record the build command and the
      resulting binary path.
- [ ] Run one vision case from `bench/cases/vision/` against the 1017 language
      model with `--vision` pointing at the matching encoder.
- [ ] Pass: record the case, the answer, and the exact commits and patch used.
- [ ] Fail: record the exact error, the attempt, and stop. Do not try a third
      patch.

Fallback, already decided: if it fails, the published result is the text-only
four-model benchmark with V4.1's vision cell `n/a`, plus a short note in the
report that the patched-build attempt was made and what it returned. The failure
is a finding, not a gap.

Two things this stage must not do:

- Do not put patched-build vision numbers into the main comparison table. The
  other three models run the shipped image; mixing runtimes is a confound.
- Do not claim ROCm vision works for V4.1 until a vision request actually passes.

## V4.1 vision goes into the table (decided 2026-12-08)

The human chose to measure it rather than print `n/a`. What changed:

- `bench/capabilities.py` now says `vision: True` for `ds41f-q2`.
- `scripts/models.sh` declares the kyuz0 `DeepSeek-V4.1-Flash-1017-vision-BF16.gguf`
  as that profile's encoder, because the image rejects the antirez encoder with
  `DeepSeek vision sidecar does not match the language checkpoint`.
- The profile's default context moved from 4096 to 32768, because three subjective
  cases ask for up to 16384 output tokens and 4096 would have truncated that model
  while the other three ran at 32k or 126k.
- The vision dimension was re-run for `ds41f-q2` only: 36 rows, 15 of 18 case runs
  passed. The three failures are all `v6_trend`, where the answer names the rising
  trend and the July dip but omits the reference's magnitude, which is the same
  reason V4 Flash Vision fails that case.
- `objective.md` regenerated from 386 rows, and `check_report.py` passes. It now
  runs 12 checks instead of 13, because the `n/a` check only applies when a
  profile has no vision path and none is in that state now.

## Stage 3c — Qwen4-35B-A3B, probe only (decided 2026-12-07)

Qwen4-35B-A3B was published on 2026-12-04, after this plan was written. The human
chose Option A: download it and probe whether it loads, but keep it out of the
four-model table.

What is verified about it:

| Fact | Evidence |
|---|---|
| `Qwen/Qwen4-35B-A3B`, created 2026-12-03, Apache-2.0 | Hugging Face API |
| ~35B main parameters, ~3.8B active, ~20.5B per-layer n-gram parameters, 256 routed experts, 1M context, native text/image/video | `huggingface.co/blog/qwen4`, published 2026-12-04 |
| Qwen3.8 Flash Next is the architectural preview of Qwen4 | same blog post |
| ds4 GGUF: `antirez/qwen4-35b-a3b-gguf`, `Qwen4-35B-A3B-Q4_K-Routed-BF16.gguf`, 65,350,746,112 bytes, SHA-256 `53075caa…`, of which 38.15 GiB is the BF16 n-gram table | Hugging Face API and the repo README |
| The header's architecture key is `qwen4exp`, the same string Qwen3.8 uses here | read from the first 16 MiB of the file |

What makes it a probe and not a measurement: the engine support is not published.
The header carries `qwen4exp.attention.recurrent_layers` (41 entries),
`qwen4exp.rope.dimension_sections`, `ds4.qwen4.routed_down_type`, and a different
n-gram scheme (`ple.heads_per_ngram`, `ple.layers`, `ple.head_offsets`,
`ple.head_vocab_sizes`) instead of Qwen3.8's `ple.row_count`, `ple.row_dimension`,
`ple.seed`, `ple.vocab_base`, `ple.vocab_divisor`. `antirez/ds4` main was last
pushed 2026-12-02, before the model, and it has no `qwen4-35b` branch although the
GGUF README names one. The local image is dated 2026-11-15 and the newest
published tag is 2026-11-30, so both predate the model. The README says the file
was tested on ROCm hardware, so a working build exists somewhere that I could not
find. [Unverified]

- [x] Decision: probe only, four-model table unchanged, subjective packet stays at
      four positions and 188 cells
- [x] Download finished 2026-12-07 08:22 as systemd unit `pull-qwen4`, log
      `logs/pull-qwen4-20261207.log`. 65,350,746,112 bytes, SHA-256 `53075caa…`,
      which is the Hub's own LFS id
- [x] Load attempted with the installed image and with the newest published one.
      **Both refuse it, with the same message:**

      ```
      ds4: unsupported qwen4exp embedding_length 2048
      ```

      The installed image is `rocm-10.0` built 2026-11-15. The newest published
      tag `rocm-10.0_20261130T050527` was pulled under its dated name, so the
      `rocm-10.0` tag the four-model run used was not touched, and it gives the
      identical error. So no published build loads this file, which matches the
      engine evidence above. Qwen4 stays out of the table until a build exists.

The header difference that explains the refusal, read from both files:

| Key | Qwen4-35B-A3B | Qwen3.8 Flash Next |
|---|---|---|
| `qwen4exp.embedding_length` | 2048 | 2560 |
| `qwen4exp.block_count` | 41 | 49 |
| `qwen4exp.expert_count` | 256 | 512 |
| `qwen4exp.attention.head_count` | 16 | 24 |
| `qwen4exp.context_length` | 1,048,576 | 262,144 |
| `qwen4exp.vocab_size` | absent | 248,320 |

The file itself is sound: it downloads and verifies against the Hub's hash. The
blocker is the engine, and the message names the exact check that fails, which is
the useful part for the ds4 author.

## Stage 4 — public repo

- [x] `LICENSE`: MIT, with the copyright holder name supplied by the human
      (do not invent one). Michael Ignacio, year 2026.
- [x] Top-level `README.md`: what this is, **what it is not** (one machine, one
      judge, low-bit quantizations, not a leaderboard), hardware, how to
      reproduce, results index, licence, and a line saying no credentials are in
      the repo.
- [x] Scrub absolute user paths. Known hits: `bench/results/20261201/subjective_key.json`
      (`results_dir`) and `bench/results/20261130/raw-attempt1-budget2048.jsonl`
      (a traceback inside a model's output). Use a scripted `/home/<user>` →
      `/home/user` substitution, count the replacements, and record the
      substitution in `bench/results/PROVENANCE.md` so the edit is auditable.
      Done by `scripts/scrub-paths.sh`: 4 replacements in 3 files, including the
      new `bench/results/20261205/subjective_key.json`.
- [x] Secret scan of the **full history**, not just the tree:
      `git log -p --all | grep -cE '<patterns>'`, print counts only. 0 hits for
      AWS keys, OpenAI-style keys, HF tokens, GitHub tokens and PATs, JWTs,
      private key blocks, bearer literals, password assignments and API-key
      assignments. The two `~/.pi/agent/auth.json` hits are the path in
      `bench/run_objective.py` and this task file describing it.
- [x] Note in the README that `pi/models.ds4.json` contains the placeholder key
      `dsv4-local`, which is a local dummy, not a credential.
- [x] Check the repo name: the folder becomes `proj-ryzen-ai-halo-ds4-benchmarks`
      (the human renames it) and the public repo is
      `ryzen-ai-halo-ds4-benchmarks`. Re-run the selftests after the rename — the
      key files hold an absolute `results_dir` path that goes stale. Folder is
      renamed, selftests re-run and passing, and the path is scrubbed.
- [x] Tag `v1.0.0` so published numbers map to a commit.
- [x] **Then** tell the human to create the empty GitHub repo
      `ryzen-ai-halo-ds4-benchmarks`. Do not ask earlier: an empty remote invites a
      push of a tree that still has absolute paths in it.
- [x] Add the remote, push the branch and the tag, and confirm the pushed tree
      matches `git rev-parse HEAD`. Pushed `master` and `v1.0.0` to
      `https://github.com/mqignacio/ryzen-ai-halo-ds4-benchmarks`. Fetch uses
      HTTPS, push uses SSH, so no token is in any URL. Remote branch head and tag
      both equal `24780e3`.
- [x] Verified from a fresh clone: all four self-tests pass, `check_report.py`
      passes 12 of 12, the packet reads 188/188, there are no weights and no
      absolute home path in the tree.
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
- [ ] Stage 3b outcome recorded either way: a passing vision case with its
      commits and patch, or the exact error and the text-only fallback

## Time budget

| Stage | Machine time | Human time |
|---|---|---|
| 0 download | 12-14 h | ~5 min of checks |
| 1 validation | 1-2 h | reads the gate result |
| 2 harness | ~30 min of test runs | 1 session |
| 3 objective | 20-30 h | none |
| 3 subjective | 4-6 h | 1.5-2 h of scoring |
| 4 publish | minutes | ~1 session |
| 3b | 4-8 h build, no download if the encoder hashes match | decision only |

## What not to do

- Do not retrain or requantize anything.
- Do not overwrite the 20261130 or 20261201 results.
- Do not merge the old subjective scores with the new ones.
- Do not publish model weights.
- Do not claim V4.1 vision on ROCm works until a vision request actually passes.