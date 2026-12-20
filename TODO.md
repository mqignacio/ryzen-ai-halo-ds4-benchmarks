# TODO — DeepSeek V4 Flash on the AMD Ryzen AI Halo

## Goal

Run DeepSeek V4 Flash locally on this machine with the `ds4` engine, expose an
OpenAI-compatible endpoint on `127.0.0.1:8000`, and let the `pi` coding agent use
it as provider `ds4`.

Source: the AMD playbook `https://developer.amd.com/playbooks/deepseek-v4-flash-ds4/`
(last validated by AMD: August 2026).

## Approach

This is one task session, not a project. The deliverable is machine state, not a
code base. So: a session plan, scripts that hold the load-bearing commands, a
runbook, and git — no project scaffolding.

The playbook drives `ai-toolbox-cockpit`, a terminal menu. An agent cannot drive
that menu reliably. Instead the scripts run the exact same commands that
`ai-toolbox-cockpit` builds internally. Those command lines were read from its
source at
`~/.local/share/pipx/venvs/ai-toolbox-cockpit/lib/python3.13/site-packages/ai_toolbox_cockpit/`
(`backends/ds4/server_runner.py`, `runtime/interactive.py`, `runtime/toolboxes.py`,
`assets/toolboxes.json`, `assets/models.json`).

## Machine baseline (measured 2026-11-18)

| Item | Value |
|---|---|
| CPU / GPU | AMD Ryzen AI MAX+ 395, Strix Halo, `gfx1151` |
| RAM | 125.12 GiB |
| OS | AMD Ryzen AI Developer Platform 1 (rex) |
| ROCm | 10.0.0 |
| podman / distrobox / pipx | 5.4.2 rootless / present / present |
| `ai-toolbox-cockpit` | already installed |
| GPU in rootless podman | verified: `gfx1151`, GTT 102,908 MB visible |
| GPU shared memory before | 100.50 GiB (26,344,625 pages) |
| Free disk | 1.7 TB |
| `sudo` | needs a password (human must run the memory step) |

## Stages

### Stage 0 — repo baseline — `[completed]`
- [x] `git init`, `.gitignore`
- [x] `scripts/pull-model.sh`, `create-toolbox.sh`, `start-ds4.sh`, `stop-ds4.sh`, `verify-ds4.sh`, `install-pi-provider.sh`
- [x] `pi/models.ds4.json` provider fragment
- [x] `runbook.md`
- [x] Validate: bash syntax check on every script, JSON parse on the fragment
- [x] Commit `0959f00`. `verify-ds4.sh` dry-run against a dead port fails cleanly;
      `install-pi-provider.sh` tested against a copy of the live config and kept
      `aiand` and `lemonade`.

### Stage 1 — model download — `[completed]`
- [x] `hf download antirez/deepseek-v4-gguf` IQ2_XXS imatrix into `~/ds4`
- [x] Exit check: file is exactly 86,720,111,488 bytes (80.76 GiB), GGUF magic bytes present
- Took 3 h 21 min at 57.5 Mbit/s average.

### Stage 2 — image and toolbox — `[completed]`
- [x] `podman pull docker.io/kyuz0/strix-halo-ds4-toolbox:rocm-10.0` — 6.23 GB on disk
- [x] `distrobox create ds4-rocm-10.0` with the `amd-rocm` profile flags
- [x] Exit check: `ds4-server --help` runs inside the toolbox
- [x] Extra check: `rocminfo` inside the ds4 image lists `gfx1151` with the exact
      flags `start-ds4.sh` uses
- [x] Verified every flag `start-ds4.sh` passes exists in `ds4-server --help`:
      `-m/--model`, `-c/--ctx`, `--host`, `--port`, `--kv-disk-dir`,
      `--kv-disk-space-mb`. `ds4-server` also serves Anthropic and Responses
      APIs, which matches the playbook.

### Stage 3 — GPU shared memory, then reboot — `[completed]`
- [x] Human ran `sudo amd-ttm --set 110`
- [x] Human answered yes to the reboot prompt
- [x] Exit check after reboot: `amd-ttm` reports 110.00 GB (28,835,840 pages),
      `/etc/modprobe.d/ttm.conf` holds the new value, `amd-smi` shows
      TOTAL_GTT 112,640 MB, machine up 4 minutes on 2026-11-19
- Why 110: playbook minimum for IQ2_XXS at 126k context. 110 GiB leaves 15.12 GiB
  for the OS. `amd-ttm` warns above 90% of RAM, which is 112.61 GiB, so 110 passes
  without a warning.

### Stage 4 — start server, wire pi — `[completed]`
- [x] Confirm Lemonade has no model loaded: `lemond` active but zero
      `llama-server` processes, `USED_GTT` only 192 MB
- [x] `scripts/start-ds4.sh` (ctx 126000, port 8000, loopback only)
- [x] `scripts/install-pi-provider.sh` — backed up to `models.json.bak-20261119-053210`,
      `aiand` and `lemonade` preserved, `ds4` added
- [x] Exit check: `podman logs ds4-server` shows the model loaded and
      `listening on http://0.0.0.0:8000`
- Server picked the ROCm backend on its own: `ROCm backend initialized on AMD
  Radeon 8060S Graphics (sm_115)`. No `--rocm` flag needed, same as the cockpit.
- Load numbers from the log: 80.76 GiB of tensor spans prepared in 13.972 s;
  planned memory 83.69 GiB = resident 80.76 + KV 1.97 + buffers 0.96;
  `ctx=126000 prefill_cap=4096`. After load: `USED_GTT` 90,235 MB,
  `FREE_GTT` 22,405 MB.

### Stage 5 — verification — `[completed]`
- [x] `scripts/verify-ds4.sh`: `/v1/models` returns `deepseek-v4-flash` and
      `deepseek-v4-pro`; a chat completion returns `server ok` with
      `finish_reason: stop` and reasoning enabled
- [x] Streaming: first token 0.82 s, first visible answer token 32.11 s
      (the model thinks before answering), decode 87.0 chars/s
- [x] `pi --list-models ds4` shows `deepseek-v4-flash`, 126K context,
      65.5K max output, thinking yes
- [x] `pi -p` with the bash tool ran `uname -s` and answered `Linux`
- [x] `pi -p` with write then read created `note.txt` and read it back
- Thinking is on by default and dominates latency. `--thinking off` in pi
  makes a short turn finish in a few seconds instead of ~30 s.

## Stages 6-9 — two more models (2026-11-19)

Chosen by the human: GLM 5.3 Flash in this session (D1 revised). DeepSeek V4.1
Flash was deferred on 2026-11-19 because it has no model of comparable size to
V4 Flash (stage 8); that decision was reversed on 2026-12-02 and V4.1 Flash is
now stage 19.

### Stage 6 — model profiles — `[completed]`
- [x] `scripts/models.sh`: one profile per GGUF (repo, exact bytes, ctx, streaming, mtp)
- [x] `pull-model.sh` and `start-ds4.sh` take `<profile>`, plus `--list`
- [x] `start-ds4.sh` gained `DRY_RUN=1` and the `--ssd-streaming` / `--mtp` flags
- [x] Dry-run all three profiles; the `v4-flash` command is byte-identical to the
      one already running
- [x] Update runbook, commit

### Stage 7 — GLM 5.3 Flash Q2 — `[completed]`
- [x] Downloaded 89.88 GiB, exact size 96,505,816,384 bytes, GGUF magic
- [x] Started **resident** at ctx 32768 with `--mtp` — no fallback to streaming needed
- [x] Load: 89.87 GiB of tensor spans in 15.5 s. Planned memory 93.21 GiB
      = resident 89.87 + KV 0.37 + buffers 2.98. `USED_GTT` 96,232 MB of
      112,640 MB. GLM uses a compact DSA KV cache, so KV is only 0.37 GiB.
- [x] `/v1/models` offers three ids: `glm-5.3-flash`, `glm-5.3-flash-chat`
      (no thinking), `glm-5.3-flash-reasoner` (thinking). All answered 17*23=391.
- [x] `verify-ds4.sh`: `server ok`, `finish_reason: stop`
- [x] pi: bash tool ran `uname -s`; write+read created and read back `note.txt`;
      a FizzBuzz task wrote `fizz.py`, ran it, and its quoted output matched the
      real run. It also ran `git init` and committed on its own, following the
      global agent instructions.

### Stage 8 — DeepSeek V4.1 Flash 1017 — `[reversed 2026-12-02]`
Dropped by the human on 2026-11-29: there is no V4.1 Flash model of comparable
size to V4 Flash. **Reversed on 2026-12-02**: the human chose Option A, so V4.1
Flash joins the comparison as a fourth, streaming-only column. Its size did not
change; the decision did. Every main V4.1 Flash GGUF is 340.60 GiB (V4 Flash is
80.76 GiB), and the three Q2 candidates are distinct checkpoints, not
duplicates:

| File | Bytes | SHA-256 |
|---|---|---|
| `antirez/…-1017-IQ2_XXS-Q2_K-imatrix.gguf` | 365,713,686,528 | `5296e85f…` |
| `antirez/…-Flash-Q2.gguf` | 365,713,686,528 | `1ce6a8f8…` |
| `kyuz0/…-1017-Q2.gguf` | 365,713,686,528 | `53656290…` |

Only the non-1017 `DeepSeek-V4.1-Flash-Q2.gguf` is byte-identical across the two
repos. Revisit only after GLM is judged, and pick one checkpoint deliberately.
- [ ] Download 340.60 GiB (`ds41f-q2`), ~12-14 h
- [ ] Start with `--ssd-streaming --ctx 4096`, then try 32768
- [ ] Record load time and decode speed; check that Engram reads on btrfs keep up
- [ ] `verify-ds4.sh` and a pi tool test

### Stage 9 — pi wiring and results — `[completed]`
- [x] `pi/models.ds4.json` now carries four ids: `deepseek-v4-flash` plus the
      three GLM ids. `glm-5.3-flash-chat` is marked `reasoning: false`.
- [x] `scripts/bench-ds4.sh` measures decode speed from the server's own usage
      block. Two bugs fixed: a missing `/v1` in the base URL, and a decode window
      that started at the first *answer* token, which divided all tokens
      (reasoning included) by part of the time.

## Decisions

- **Scripts instead of the cockpit menu.** Same commands, reproducible, reviewable.
- **The playbook's model**: plain IQ2_XXS imatrix. `ai-toolbox-cockpit` flags the
  *vision experimental* file as recommended; that is a different checkpoint.
- **pi `contextWindow` is 126000, not the playbook's 131072.** The server runs
  `--ctx 126000`. If pi believes it has more room than the server, it overflows.
- **Lemonade is stopped while ds4 runs.** Both engines share one 125 GiB pool.
- **Web UI skipped.** `pi` plus the existing local tools are enough.
- **Port 8000 bound to loopback only** (`-p 127.0.0.1:8000:8000`), so the server
  is not exposed on the network.
- **One model loaded at a time.** One 110 GiB pool, one container name, one port.
  The scripts stop the old server before starting another.
- **Resident before streaming.** The upstream docs say resident is faster, so a
  model that fits runs resident; SSD streaming is the fallback.
- **"Latest V4.1 Flash" is the 1017 build**, taken from the `antirez` repo because
  `docs/MODELS.md` names that exact filename.

## Results (measured 2026-11-29)

Decode speed is completion tokens divided by the window from the first token of
any kind, so reasoning time counts. GLM numbers are the mean of 3 runs, V4 Flash
is 1 run. Same prompt and same 629-character answer for both.

| Model | Resident | Planned memory | First token | First answer | Decode |
|---|---|---|---|---|---|
| DeepSeek V4 Flash, ctx 126000 | 80.76 GiB | 83.69 GiB | 0.78 s | 16.57 s | 14.7 tok/s |
| GLM 5.3 Flash, ctx 32768, `--mtp` | 89.87 GiB | 93.21 GiB | 1.09 s | 2.46 s | 15.1 tok/s |

What the numbers say:

- **Decode speed is nearly the same** (15.1 vs 14.7 tok/s, about 3%).
- **GLM answers far sooner** because it thinks for ~2.5 s where V4 Flash thinks
  for ~16.5 s. It also used 174 output tokens against V4 Flash's 388 for the
  same task.
- **`--mtp` is worth keeping on.** 15.07 tok/s with it, 13.77 without, 3 runs
  each, so about **+9.4%**.

## Stages 10-13 — Qwen3.8 and the benchmark handoff (2026-11-29)

Chosen by the human: buy the DeepSeek vision checkpoint too (D1-B), Qwen Q2
(D2-A), start Qwen at ctx 32768 (D3-A), the `aiand` API model grades objective
work while a human grades subjective work (D4), and the benchmark runs as two
sessions split by objective vs subjective (D5).

### Stage 10 — scripts — `[completed]`
- [x] `models.sh` gains `qwen38-q2` and `v4flash-vision`, and a vision-encoder
      triple per profile. `glm53-q2` gains its encoder.
- [x] `pull-model.sh` takes `--vision`
- [x] `start-ds4.sh` takes `PREFILL_CHUNK` and `VISION=1`, and refuses `VISION=1`
      on a profile with no encoder
- [x] Dry-runs: `v4-flash` and `glm53-q2` commands byte-identical to before
- [x] Commit `b54b58c`

### Stage 11 — downloads — `[completed]`
All six files for the three benchmark profiles are on disk and each one is
verified by exact byte count against `scripts/models.sh` (310.23 GiB total).
- [x] GLM vision encoder — 1,127,280,960 bytes
- [x] Qwen mmproj — 616,703,104 bytes
- [x] DeepSeek V4 Flash Vision encoder — 932,857,760 bytes
- [x] Qwen3.8 Q2 — 147,207,127,040 bytes
- [x] DeepSeek V4 Flash Vision checkpoint — 86,720,111,776 bytes
- [x] GLM 5.3 Flash Q2 — 96,505,816,384 bytes

### Stage 12 — bring Qwen up — `[completed]`
- [x] Start `qwen38-q2` with `VISION=1`. The GitHub docs say Metal/CUDA only, but
      the shipped image contains `ds4_gpu_qwen4_vision_encode` and the message
      "Qwen3.8 requires Metal or single-GPU CUDA/ROCm". Confirm empirically.
- [x] It runs on ROCm. Log: `Qwen BF16 n-grams: 95.37 GiB, disk reads only`, 41.72 GiB of tensor spans in 7.484 s, 0.57 GiB auxiliary vision model, planned 44.02 GiB = resident 41.72 + KV 1.04 + buffers 1.26. `USED_GTT` 46,088 MB of 112,640 MB, so it leaves 66 GiB spare.
- [x] `verify-ds4.sh`: `server ok`, `finish_reason: stop`. Decode 34.6 / 34.6 / 32.3 tok/s over three runs, median 34.6 — about 2.3x V4 Flash and GLM.
- [x] Ids: `qwen3.8-flash-next`, `-chat`, `-reasoner`, all at ctx 32768. Added to pi with image input enabled.
- [x] pi: bash tool ran `uname -s`; write+read created and read back `note.txt`.
- [x] Vision verified end to end: a 480x200 PNG reading 7391 came back as 7391. The no-image control returns empty text with `finish_reason: length`, so the case is meaningful.

### Stage 13 — benchmark task instructions — `[completed]`
- [x] `tasks/20261129-benchmark_objective.md` — context, speed, coding, vision.
      Machine-scored; the `aiand` model only grades free-text vision answers
      against a reference.
- [x] `tasks/20261129-benchmark_subjective.md` — writing, planning, research,
      innovation. Human-judged through a blind packet; the `aiand` model is
      explicitly barred from judging these.

## Stages 14-16 — the objective benchmark (2026-11-30)

Decisions taken by the human for this run: the full ladder with **3 runs per
rung** (about 5.5 h per model), so the task file's 90-minute per-model context
budget is raised to 330 minutes and that deviation is stated in the report; and
**one free-text vision case** is added so the `aiand` grader is actually
exercised.

### Stage 14 — benchmark harness — `[completed]`
- [x] `bench/ds4_client.py` — profile start/stop, readiness on `/v1/models`,
      load numbers parsed from `podman logs`, GPU memory, streaming request,
      raw log
- [x] `bench/gguf_meta.py` — architectural max read from the GGUF header, since
      the server does not print it and `/v1/models` only reports the running ctx
- [x] `bench/cases/coding/` — 8 original tasks with hidden tests
- [x] `bench/cases/vision/` — 6 generated images with known answers, one of them
      free text
- [x] `bench/run_objective.py`, `bench/report_objective.py`,
      `bench/report_template.md`, `bench/README.md`
- [x] `bench/selfcheck_cases.py`: 57 hidden tests pass a correct solution and
      every suite fails a wrong one. It caught three wrong tests of mine
      (`parse_fields` quoting, `count_paths` route count, `count_pairs` negatives)
- [x] Smoke run on `qwen38-q2` caught two harness bugs: an inverted
      tokens-per-word ratio (a 20k prompt sent to an 8k ctx) and rows written
      before the caller annotated them, so verdicts never reached disk
- [x] Measured on this box: Qwen prefill 433-453 tok/s at 4-8k, 289 tok/s at
      253k; V4 Flash Vision prefill 237 tok/s; Qwen load 8.3 s

### Stage 15 — objective benchmark run — `[completed]`
- [x] `v4flash-vision`, `glm53-q2`, `qwen38-q2`: speed, coding, vision, context
- [x] `bench/results/20261130/raw.jsonl` — 308 rows, 20:51 on 2026-11-30 to
      13:15 on 2026-12-01, about 15.2 h
- [x] First pass archived as `raw-attempt1-budget2048.jsonl`: the coding cap of
      2048 was eaten by reasoning, so it measured the cap, not the model
- [x] Context ladders: 27 rungs loaded and ran the needle test, 0 failed to
      load, 0 loaded and answered wrongly
- [x] Two prompts revised after diagnosis, then re-run on all three models

### Stage 16 — objective report — `[completed]`
- [x] `bench/results/20261130/objective.md` generated from `raw.jsonl`
- [x] every summary number recomputed by `bench/report_objective.py`, and
      cross-checked against a separate one-off recomputation
- [x] `bench/check_report.py`: all 10 exit-criteria checks pass

### Stage 17 — objective results, in one place
| | V4 Flash Vision | GLM 5.3 Flash | Qwen3.8 Flash Next |
|---|---|---|---|
| Usable local ctx | 393,216 | 196,608 | 262,144 (its architectural max) |
| Ceiling found | time budget | time budget | the model |
| Decode tok/s (median) | 15.0 | 15.5 | 35.6 |
| First answer, fixed short prompt | 4.01 s | 2.37 s | 14.92 s |
| Coding task runs passed | 21/24 | 24/24 | 19/24 |
| Vision case runs passed | 15/18 | 18/18 | 18/18 |
| Controls that answered | 0/18 | 0/18 | 0/18 |

What the numbers say: GLM is the most reliable on short tasks and the quickest to
start answering, but its prefill is the slowest, so its practical window is the
smallest. V4 Flash Vision reaches the largest window and is the only model still
correct past 262k, but at that size the first answer takes about 47 minutes. Qwen
decodes more than twice as fast as either and its usable window is its full
architectural window, at the cost of long thinking and two reasoning runaways on
the coding tasks. No model is good for a task that is long and interactive at
once.

### Stage 18 — subjective benchmark — `[completed]`
`tasks/20261129-benchmark_subjective.md`. Blind packet, 11 cases, one judge.
Report: `bench/results/20261201/subjective.md`.

| | V4 Flash Vision | GLM 5.3 Flash | Qwen3.8 Flash Next |
|---|---|---|---|
| Writing (median case mean, 3 briefs) | 3.8 | 4.6 | 5.0 |
| Planning (2 briefs) | 3.5 | 4.17 | 4.0 |
| Reasoning (2 human-scored of 4) | 5.0 | 4.6 | 4.4 |
| Innovation (2 problems) | 2.6 | 4.2 | 4.8 |
| Checkable answers correct | 2/2 | 2/2 | 2/2 |
| Cases with no answer at all | 1 (I2) | 0 | 0 |

What the numbers say: Qwen scored highest on writing and innovation, GLM on
planning, V4 Flash Vision on the two human-scored reasoning problems. All three
answered both checkable problems correctly, so those two cases separate nothing.
The one hard failure of the whole benchmark is V4 Flash Vision on I2: it spent
53 minutes and 119,428 reasoning characters over two attempts and returned no
text, so that case is scored 1 and it sets the bottom of its innovation range.

The objective assists mostly did not agree with the judge. All three writing
answers scored zero on the AI-tell lists, so that count carried no ranking
information at all. The structure counts tied on 4 of 7 assisted cases and
ordered 4 of 6 model pairs the same way as the human. A count is not a score.

Caveats, stated in the report: 3 writing / 2 planning / 4 reasoning / 2
innovation cases, one judge, one machine, low-bit quantizations, one answer per
case. Not a leaderboard.
- [x] `bench/cases/subjective/cases.json`, `bench/run_subjective.py`,
      `bench/unblind_subjective.py`; both self-tests pass
- [x] generation: 39 rows, 6 re-runs after `finish_reason: length`, 1 no-answer
- [x] packet has no model identity (grep check), every model in every position
      ≥3 times, 6/6 exit checks pass
- [x] 141/141 score cells filled before un-blinding; `scores_confirmed_at`
      recorded in the key
- [x] every report number recomputed independently from the packet and key

## Out of scope

- Multi-node clustering (needs two Halo devices).
- Q4 / Hybrid Q2/Q4 / MXFP4 quantizations (153 GiB+ or less context room).
- MTP speculative decoding and DSpark support weights.
- KV cache disk offload (script supports it via `KV_CACHE=1`, off by default).
- HuggingFace chat-ui web front end.
- Qwen4-35B-A3B in the *v1.0.0* table. It was published 2026-12-04, after the
  plan. The human chose to probe it only (2026-12-07): the ds4 GGUF is downloaded
  and one load is attempted, and it joins the comparison only after a published
  engine build loads it. See Stage 3c in the task file. **Superseded on
  2026-12-18**: a newer published build exists, so Qwen4 is now Stage 23-28.
  Qwen4-Max is still out of scope for good: 2.4T parameters, no open weights,
  API-only.

## Stages 19-22 — V4.1 Flash, four-model re-run, public repo (planned)
Plan: `tasks/20261202-v41flash_and_public_repo.md`. Nothing here is started.

### Stage 19 — DeepSeek V4.1 Flash on the box — `[completed]`
Download the 340.60 GiB 1017 model and both 0.90 GiB encoders (the second one
only to compare hashes), then a hard validation gate: decode tok/s and
first-answer latency at 4k and 32k. If it is not usable interactively, the
finding is the deliverable and Stage 20 is skipped.
Vision: the 1017 encoder exists, but upstream ds4 documents V4.1 vision as
Metal-only and `STRIX_HALO.md` says it is unsupported on ROCm. Stage 21 tests a
patched build; it never enters the main table.

- [x] Free disk checked: 1.3 TiB available, the 400 GiB requirement passes
- [x] Both encoders downloaded and verified at exactly 970,555,552 bytes each
- [x] 340.60 GiB language model: two failed attempts (a Hub Xet error at about
      80%, then a corrupted assembly from a repeated range). Verified 2026-12-04
      11:47 with `scripts/fetch-resumable.sh`, sha256 `5296e85f…`, which is the
      Hub's own LFS id
- [x] Stage 0 exit checks: exact bytes, GGUF magic, and all three hashes equal to
      the Hub's LFS ids. The two encoders differ, so they are not interchangeable
- [x] Stage 1 gate passes: 4 s load, 8.06 tok/s decode at 4k and 8.56 at 32k
      thinking off, first answer 6.65 s at 4k, 32k prefill 319.6 tok/s with the
      needle returned, disk median ~500 MiB/s. `bench-ds4.sh` had a `/v1/v1`
      bug, fixed
- [x] Vision probe: the antirez encoder is rejected at startup
      (`vision sidecar does not match the language checkpoint`), the kyuz0 1017
      encoder works and six of six cases came back correct. **Open decision for
      the human**: measure V4.1 vision in the main table, and whether Stage 21 is
      still worth doing

### Stage 20 — four-model re-run — `[completed]`
Both benchmarks, one results directory, V4.1 vision cell `n/a` with a reason.
Subjective packet grows to four positions and 188 score cells.

- [x] Harness changed for four models: `bench/capabilities.py` is the single
      source of truth for vision and streaming, and the five scripts import it
- [x] Report gains a fourth column, a `Regime` column, and the `n/a` vision cell
      with its reason; prose says a streamed number is not a resident number
- [x] Subjective packet is four positions, 188 score cells, `MIN_PER_POSITION` 2
- [x] Proven on fixtures with no model on disk: `bench/selftest_four_models.py`,
      33 checks pass, two of them negative
- [x] Both existing selftests pass: `run_subjective.py --selftest`,
      `unblind_subjective.py --selftest`
- [x] Objective run started 2026-12-05 00:33 in `bench/results/20261205`, systemd
      unit `obj-20261205`, log `logs/objective-20261205.log`. Resumable
- [x] Objective report generated and checked. After the V4.1 vision re-run the
      report is built from 386 rows and passes every applicable exit criterion.
      V4.1 is usable to 262,144 tokens at 11.0 tok/s while streamed, codes
      21/24, and passes 15/18 vision runs
- [x] Subjective run: 44 answers in `bench/results/20261205`, verify 6/6
- [x] The human scored 188/188 cells blind; `scores_confirmed_at`
      2026-12-08T22:15:57+0800; `subjective.md` written
- [x] Report states the judge's score distribution: only 1, 3 and 5 were used,
      with 143 of 188 cells at 5

### Stage 21 — ROCm vision for V4.1 (task stage 3b) — `[dropped 2026-12-08]`
Dropped by the human. The shipped image already answers six of six vision cases
with the kyuz0 1017 encoder, so V4.1 vision is measured in the main table instead
of being attempted from a patched build. A patched runtime cannot improve on a
measurement that exists, and it would mix runtimes inside one table.

### Stage 22 — public repo — `[completed]`
Local folder becomes `proj-ryzen-ai-halo-ds4-benchmarks`, public repo
`ryzen-ai-halo-ds4-benchmarks`. MIT licence, top-level README, absolute-path scrub,
full-history secret scan, `v1.0.0` tag, then the human creates the empty GitHub
remote and the push happens after that. Single judge, stated as a limitation.

- [x] Folder is `proj-ryzen-ai-halo-ds4-benchmarks`
- [x] `LICENSE`: MIT, Copyright (c) 2026 Michael Ignacio
- [x] Top-level `README.md`: what it is, what it is not, hardware, the four models,
      the results index, how to reproduce, the placeholder-key note, and the line
      that the repo holds no credentials
- [x] Absolute-path scrub: 4 replacements in 3 files, 0 remaining, recorded in
      `bench/results/PROVENANCE.md`
- [x] Full-history secret scan: 0 hits for every credential pattern, and every long
      hex run is a commit SHA or a published sha256
- [x] All four self-tests pass after the scrub
- [x] `v1.0.0` tagged on the published tree
- [x] The human created `https://github.com/mqignacio/ryzen-ai-halo-ds4-benchmarks`.
      Pushed `master` and `v1.0.0` over SSH. Remote branch head and tag both equal
      local `24780e3`
- [x] Verified from a fresh clone: 90 files, 0 weights, 0 absolute home paths,
      all four self-tests pass, `check_report.py` passes 12 of 12, and the packet
      reads 188/188

## Stages 23-28 — Qwen4 as a fifth column, `v1.1.0` (started 2026-12-18)
Plan: `tasks/20261218-qwen4.md`. Human decisions: add-on results directory,
Qwen4 subjective answers scored in a 47-cell follow-up round, `v1.1.0` tag.
Qwen4-Max is not a candidate: 2.4T parameters, no open weights, API-only.

### Stage 23 — feasibility gate — `[completed 2026-12-19]`
No published build loaded Qwen4 on 2026-12-07. Upstream `antirez/ds4` main now
ships Qwen4 support, and two newer image tags exist that this machine never
tried. The gate is a load, not a plan. **Result: no published image loads it, so
the engine was built from upstream source (route C, approved by the human).**

- [x] Plan and task file written, human approved D1-A / D2-A / v1.1.0
- [x] Image `rocm-10.0_20261214T201344` pulled under its dated name, so the
      `rocm-10.0` tag behind the published numbers is untouched (ID
      `29da988d5448`, built 2026-12-14 20:19 UTC)
- [x] Vision-capable GGUF: 66,253,568,128 bytes, SHA-256 `9f4ec1d7…`, equal to
      the Hub's LFS id. Made by appending the last 902,822,016 bytes to the old
      text-only file (the language weights are byte for byte the same)
- [x] No published image loads it: both builds stop with
      `ds4: unsupported qwen4exp embedding_length 2048`
- [x] **Route C: built the engine from `antirez/ds4` main.**
      `scripts/build-ds4-main.sh` runs the toolbox's own Dockerfile with the
      upstream source; 10 min 35 s; image `ds4-qwen4:selfbuild-20261219`,
      ID `35b8200889dc`, source commit `3ac9b79b`. The script's rebuild produced
      the same image ID, so the recipe is reproducible
- [x] Loads: resident 22.70 GiB in 4.15 s, embedded vision encoder 0.84 GiB,
      n-gram table 38.15 GiB read from disk
- [x] `/v1/models`: `qwen4-35b-a3b`, `-chat`, `-reasoner`, all advertising
      `input_modalities: [text, image]`
- [x] Text completion returns `finish_reason: stop`
- [x] Two image cases pass with matching references (`68`, `KESTREL`), and the
      no-image control refuses to invent an answer
- [x] Context 32,768 / 131,072 / **1,048,576** all load; 1M planned 72.76 GiB
      with `USED_GTT` 67,626 MB of 112,640 MB
- [x] Decode 34.0 / 37.5 / 37.3 tok/s on three runs, median 37.3

Why the published images fail: the `rocm-10.0` toolbox builds from
`kyuz0/ds4` branch `main-gfx1151`, whose head is 2026-10-31 and whose `ds4.c`
has no `QWEN4_35B` shape at all. Upstream added it on 2026-12-05 (commit
`279e37a`). The only tag building from upstream `main` is `therock-nightly`,
last built 2026-08-01. Full evidence chain in Stage 1 of the task file.

The label this publishes: Qwen4's rows come from a self-built engine, not from
the shipped image the other four ran on. Every table that mixes them says so.

### Stage 24 — harness for five models — `[completed 2026-12-19]`
- [x] `bench/capabilities.py`: `qwen4-q4k` in `PROFILES` and `CAPS`, vision True
      (measured, two cases with matching references and a control that refused
      to invent one), resident
- [x] `scripts/models.sh`: `qwen4-q4k` profile, exact bytes, `MODEL_IMAGE`,
      `MODEL_BUILTIN_VISION`; `profile_image()` is the one definition of which
      engine a profile runs on
- [x] `scripts/start-ds4.sh`: image per profile, `IMAGE=` still wins, a missing
      image fails with the build hint instead of a podman error
- [x] Every measured row records its `engine`; the objective report has an
      `Engine` column and an engine note; `check_report.py` checks both
- [x] Subjective packet grew to five positions, 235 cells. Rejection sampling
      cannot find that balance with 11 cases over 5 models (0 hits in 100,000),
      so `assign_positions` builds a balanced rotation and randomises it with
      swaps that cannot break the balance
- [x] `bench/selftest_five_models.py`: 33 checks, including a negative test that
      strips one row's engine while nine keep theirs

### Stage 25 — objective run, `bench/results/20261219` — `[completed 2026-12-19]`
One engine for every speed row: `ds4-qwen4:selfbuild-20261219`, from upstream
commit `3ac9b79b`.

- [x] Speed, five models, same engine: Qwen4 42.5 tok/s; V4 Flash 14.8, GLM 11.9,
      Qwen3.8 16.8, V4.1 5.5. The four older models lose 1.3% to 53.1% against
      their published numbers, because the shipped fork carries gfx1151 tuning
      that upstream does not
- [x] Qwen4 coding: 24/24 runs pass
- [x] Qwen4 vision: 18/18 runs pass, including `v6_trend`, which both DeepSeek
      models fail
- [x] Qwen4 context: usable to 1,048,576 tokens, its own architectural maximum.
      Planned 72.76 GiB, `USED_GTT` 67,663 MB of 112,640 MB, first answer 6,045 s
- [x] The top rung has 1 attempt, not 3, and the report says so with the reason:
      another 100-minute attempt would have run past the 330-minute budget
- [x] `objective.md` regenerated from 130 rows; `check_report.py` passes 14/14;
      the 20261205 directory also still passes 14/14

### Stage 26 — subjective round for Qwen4 — `[completed 2026-12-20]`
Qwen4's 11 answers are generated and the packet is built with one position:
47 score cells. The human scores it in a second round.

- [x] Generation: 13 answer rows, 2 re-runs after `finish_reason: length`
- [x] One case has no answer: `I1` hit the cap twice (28,941 reasoning chars,
      then 32,768 tokens) and returned no text. The packet marks it as a
      placeholder instead of hiding it
- [x] Packet and key: 1 position, 47 cells, `--verify` passes 6/6
- [x] The human filled 47/47 cells; `--check-only` reads 47/47 with 0 problems
- [x] `subjective.md` written, `scores_confirmed_at` recorded in the key. Qwen4
      scores 4.60 writing, 3.83 planning, 4.00 reasoning, 2.20 innovation; the
      judge used only 1, 3 and 5 again (5 / 20 / 22 cells), mean 3.72

#### The blind caveat for this round

The same judge scored the other four models on 2026-12-08 and has seen the
un-blinded report. This round's answers carry no model label, but the judge can
name the model by elimination. The report says so, and it does not claim
position-bias control, which a one-model packet cannot measure.

### Stage 27 — documents — `[completed 2026-12-20]`
- [x] `README.md`: five models, the new results directory, the two-engine-build
      section with the per-model speed deltas, the build step in reproduce
- [x] `runbook.md`: how to build the engine, how `qwen4-q4k` starts, the
      built-in encoder
- [x] `tasks/20261218-qwen4.md`: Stage 1 route C, the numbers, the label
- [x] Subjective paragraphs in the README, with the second-round caveat and the
      comparison against the best of the other four

### Stage 28 — publish `v1.1.0` — `[in_progress]`
- [x] Path scrub: 1 replacement in `bench/results/20261219/subjective_key.json`,
      0 remaining, recorded in `bench/results/PROVENANCE.md`
- [x] Secret scan: 0 hits for key prefixes, JWTs, bearer headers or quoted
      secrets; all 16 long-hex values accounted for (9 generated-file hashes that
      match their files, the image ID, the Dockerfile SHA-256, one upstream
      commit, four published model SHA-256s)
- [x] All four self-tests, `check_report.py` 14/14 on 20261205 and 20261219,
      subjective `--verify` 6/6 on all three packets
- [x] `v1.1.0` tagged locally, pointing at `ddfe756`
- [x] Verified from a clean clone: 100 files, 0 weights, 0 absolute home paths,
      tag equals HEAD, self-tests pass, both reports 14/14, packet 47/47
- [x] Pushed `master` (`5f22c7f..9c40cfd`) and the tag `v1.1.0`, 2026-12-20
      01:19 UTC, on the human's instruction
- [x] Verified from a fresh clone of the GitHub remote: 100 files, 0 weights,
      0 absolute home paths, both tags present, every self-test passes,
      `check_report.py` 14/14 on both directories, packets 47/47 and 188/188

**Note on 20261130.** `check_report.py` fails 4 of 14 on that directory, and did
before this release too: its 308 rows carry no `regime` field, and that check
existed at `v1.0.0`. The directory is the three-model run kept for history. The
two directories that back the published tables pass 14/14.
