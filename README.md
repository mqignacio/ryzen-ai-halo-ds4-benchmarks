# ryzen-ai-halo-ds4-benchmarks

Five local language models measured on one AMD Ryzen AI Halo machine, using the
`ds4` engine. Two benchmarks: an objective one scored by scripts, and a
subjective one scored blind by one human.

The last model, Qwen4-35B-A3B, is newer than every engine build AMD publishes
for this hardware, so it runs on an engine compiled from upstream source. That
is a second engine build in the same repository, and every table says which one
produced each row.

Every number here comes from a raw log in this repository. The reports are
generated from those logs by script, and the scripts are in `bench/`.

## What this is not

This is not a leaderboard, and it does not rank the models in general.

- One machine. All numbers come from one AMD Ryzen AI MAX+ 395. A machine with
  more memory reaches a larger context, and a different backend decodes at a
  different speed.
- Low-bit quantizations. Every model is IQ2_XXS, Q2, Q2_K or Q4_K. These are not
  the best weights each model has.
- One judge for the subjective half. There is no second rater, so no
  inter-rater agreement can be reported.
- One answer per case per model. Run-to-run variance is not measured.
- One model runs from the disk, not from memory. Its speed numbers describe this
  NVMe as much as the model, and they are not comparable with a resident model's
  numbers. The `Regime` column marks every row.
- Two engine builds. The four models published in `v1.0.0` ran on the shipped
  `rocm-10.0` toolbox image. Qwen4 needs a newer engine than any published
  image provides, so it runs on an image built from upstream source, and the
  four models' speed rows were re-measured on that same build so the speed
  column compares like with like. The `Engine` column marks every row, and the
  two builds are not interchangeable: on the self-built engine the four older
  models decode 1.3% to 53% slower than they do on the shipped build.

## Hardware and software

| Item | Value |
|---|---|
| CPU and GPU | AMD Ryzen AI MAX+ 395, Strix Halo, `gfx1151` |
| RAM | 125.12 GiB |
| GPU shared memory | 110 GiB pool (`amd-ttm --set 110`) |
| ROCm | 10.0.0 |
| OS | AMD Ryzen AI Developer Platform 1 (rex) |
| Disk | 1.9 TB NVMe, which holds the weights in `~/ds4` |
| Engine | `ds4-server` from `docker.io/kyuz0/strix-halo-ds4-toolbox:rocm-10.0` |
| Endpoint | `http://127.0.0.1:8000/v1`, OpenAI compatible |

## The five models

| Profile | Model | Quantization | On disk | Regime | Context | Engine |
|---|---|---|---|---|---|---|
| `v4flash-vision` | DeepSeek V4 Flash Vision Exp | IQ2_XXS | 80.76 GiB | resident | 393,216 | `rocm-10.0` |
| `glm53-q2` | GLM 5.3 Flash | Q2 | 89.88 GiB | resident | 196,608 | `rocm-10.0` |
| `qwen38-q2` | Qwen3.8 Flash Next | Q2 | 137.10 GiB | resident, 41.72 GiB of it | 262,144 | `rocm-10.0` |
| `ds41f-q2` | DeepSeek V4.1 Flash 1017 | IQ2_XXS/Q2_K | 340.60 GiB | streamed from disk | 262,144 | `rocm-10.0` |
| `qwen4-q4k` | Qwen4 35B-A3B | Q4_K routed experts | 61.70 GiB | resident, 22.70 GiB of it | 1,048,576 | self-built |

Qwen3.8 holds 41.72 GiB of weights and a 95.37 GiB BF16 n-gram table that the
server reads from the disk only. V4.1 holds 9.37 GiB of static weights and a
71.51 GiB expert cache, and reads the rest of its 340.60 GiB from the disk on
demand. Qwen4 holds 22.70 GiB of weights and a 38.15 GiB BF16 n-gram table that
is read from the disk on demand, with its image encoder inside the same file.
That is why all four fit in a 110 GiB pool. Every figure comes from the server's
own load log.

### The engine, and why there are two builds

AMD's published toolbox image tracks a fork of the engine that was frozen on
2026-10-31. Qwen4 support landed upstream on 2026-12-05, so every published
image refuses Qwen4 with `ds4: unsupported qwen4exp embedding_length 2048`. The
fork is not only older, it is also faster: it carries ROCm work tuned for this
chip that upstream does not have.

`scripts/build-ds4-main.sh` therefore builds the engine from upstream source,
with the same Dockerfile the toolbox uses. That build runs Qwen4, and it is the
engine all five models' speed rows were measured on, so the speed column
compares like with like. The cost is visible in the numbers below: on that build
the four older models decode between 1.3% and 53% slower than they do on the
shipped one.

| Model | Shipped build tok/s | Self-built build tok/s | Change |
|---|---|---|---|
| DeepSeek V4 Flash Vision Exp | 15.0 | 14.8 | −1.3% |
| GLM 5.3 Flash | 15.6 | 11.9 | −23.7% |
| Qwen3.8 Flash Next | 35.9 | 16.8 | −53.1% |
| DeepSeek V4.1 Flash 1017 | 11.0 | 5.5 | −50.4% |
| Qwen4 35B-A3B | not runnable | 42.5 | new |

The cause is the fork's gfx1151 tuning, not the checkpoint: same file, same
flags, same machine, different engine. `[Inference]` The commit that carried
Qwen4 upstream (`279e37a`) is five weeks after the fork's head, and the fork's
own branches name this chip in their titles (`perf/rocm-gfx1151-…`). The
measurement above is what is verified; the attribution is a reading of the
commit history.

## Results

Four results directories. Each holds its own raw log, generated report and
provenance record.

| Directory | What ran | Models | Report |
|---|---|---|---|
| `bench/results/20261130` | objective, 4 dimensions | 3 resident | `objective.md` |
| `bench/results/20261201` | subjective, blind packet | 3 resident | `subjective.md` |
| `bench/results/20261205` | objective and subjective | 4, one streamed | `objective.md`, `subjective.md` |
| `bench/results/20261219` | speed for five on one engine, full objective and a 47-cell subjective round for Qwen4 | 5 | `objective.md`, `subjective.md` |

`20261205` is the full comparison for the four models published in `v1.0.0`, on
the shipped engine. `20261219` adds Qwen4 and re-measures every model's speed on
the self-built engine. Read the two together: `20261219` for the speed column and
for Qwen4, `20261205` for the other three dimensions of the older four.

### Objective, five models

Speed is from `20261219` (one engine for all five). Context, coding and vision
for the older four are from `20261205` (shipped engine); Qwen4's are from
`20261219`.

| Model | Engine, speed | Usable local context | Decode tok/s | Coding | Vision |
|---|---|---|---|---|---|
| DeepSeek V4 Flash Vision Exp | self-built | 393,216 | 14.8 | 21/24 | 15/18 |
| GLM 5.3 Flash | self-built | 196,608 | 11.9 | 24/24 | 18/18 |
| Qwen3.8 Flash Next | self-built | 262,144 | 16.8 | 18/24 | 18/18 |
| DeepSeek V4.1 Flash 1017 | self-built | 262,144 | 5.5 | 21/24 | 15/18 |
| **Qwen4 35B-A3B** | self-built | **1,048,576** | **42.5** | **24/24** | **18/18** |

What the numbers say:

- Qwen4 is the fastest model here on the same engine, at 42.5 tok/s, and it is
  the only one that is usable at its own full architectural window: 1,048,576
  tokens. At that size the first answer takes about 101 minutes.
- Qwen4 and GLM both pass every coding run, 24 of 24. Qwen4 also passes every
  image run, 18 of 18, including `v6_trend`, the case both DeepSeek models fail.
- Qwen3.8 and V4.1 lose about half their decode speed on the self-built engine.
  Their published numbers in `v1.0.0` were measured on the shipped build; the
  table above is the one engine, one run comparison.
- V4.1 Flash, the 340.60 GiB model that reads its experts from the disk, is the
  slowest of the five at 5.5 tok/s, and streaming costs it no context.
- Both DeepSeek models fail the same vision case, `v6_trend`, because the answer
  names the trend but omits the reference's magnitude. A separate model grades
  that one case, and its verdict and reason are in the raw log.

### Subjective, four models, one judge

- Writing: DeepSeek V4 Flash Vision, 5 of 5.
- Planning: DeepSeek V4 Flash Vision, 4.67 of 5.
- Reasoning over the two human-scored problems: a three-way tie at 5 between
  V4 Flash Vision, GLM and V4.1.
- Innovation: a three-way tie at 4.6 between GLM, Qwen3.8 and V4.1.
- V4 Flash Vision scored 1 on `I2` because it returned no answer at all after
  spending its whole output budget on reasoning.

The judge used only the anchor values 1, 3 and 5, and 143 of 188 cells are 5.
That compressed scale separates less than a spread one, and the report says so.

### Subjective, Qwen4 on its own, one judge

Qwen4 was scored in a **second round**, after the other four, because it was
added a week later. 47 cells, one position per case, same judge.

| Dimension | Qwen4 | Best of the other four |
|---|---|---|
| Writing (median of 3 briefs) | 4.60 | 5.00 (V4 Flash Vision) |
| Planning (2 briefs) | 3.83 | 4.67 (V4 Flash Vision) |
| Reasoning (2 human-scored of 4) | 4.00 | 5.00 (three-way) |
| Innovation (2 problems) | 2.20 | 4.60 (three-way) |
| Checkable answers correct | 2/2 | 2/2 |

What the numbers say:

- On the objective side Qwen4 led everything. On the subjective side it does
  not: it sits below V4 Flash Vision on writing, planning and reasoning, and it
  is last on innovation.
- Its innovation score is dragged down by `I1`, where it returned **no answer**
  at all after spending its whole output budget on reasoning, twice. That case
  scored 1. On `I2`, the case with an answer, it scored 3.40 against the other
  four's 4.60 — so the gap is real, not only the missing case.
- The judge again used only 1, 3 and 5: 5 cells at 1, 20 at 3, 22 at 5. Mean 3.72.

**The caveat this round cannot escape.** The judge had already scored the other
four and had read that report, so the new answers carried no label but could be
named by elimination. A one-model packet also cannot measure position bias. The
report states both, and nothing here is presented as a blind comparison.

## How to reproduce

The scripts hold the load-bearing commands. The runbook explains each one.

```
# 1. weights, about 713 GiB for the five models and their encoders, into ~/ds4
scripts/pull-v41-set.sh                 # the V4.1 set, with hash checks
scripts/pull-model.sh --list            # the other profiles, including qwen4-q4k

# 2. the engine. The shipped image cannot run Qwen4; this builds one that can,
#    from upstream source, with the toolbox's own Dockerfile. About 11 minutes.
scripts/build-ds4-main.sh

# 3. start one model
scripts/start-ds4.sh glm53-q2
scripts/start-ds4.sh qwen4-q4k          # picks the self-built image by itself
scripts/bench-ds4.sh                    # decode speed and first answer

# 4. the objective benchmark, about 17 h for four models
python3 bench/selfcheck_cases.py        # prove the hidden tests are sound
python3 bench/selftest_five_models.py   # prove the harness on fixtures
python3 bench/run_objective.py --results-dir bench/results/<date>
python3 bench/report_objective.py --results-dir bench/results/<date>
python3 bench/check_report.py --results-dir bench/results/<date>

# one engine for every model's speed rows, which is what 20261219 did:
python3 bench/run_objective.py --dimensions speed \
        --image ds4-qwen4:selfbuild --results-dir bench/results/<date>

# 5. the subjective benchmark, about 5 h of generation, then a human scores it
python3 bench/run_subjective.py --results-dir bench/results/<date>
python3 bench/run_subjective.py --results-dir bench/results/<date> --verify
# the human fills 235 cells in subjective_packet.md (47 per model)
python3 bench/unblind_subjective.py --results-dir bench/results/<date> --check-only
python3 bench/unblind_subjective.py --results-dir bench/results/<date> \
        --confirm-scores-complete --write-report
```

The objective driver resumes. A profile and dimension pair that already has rows
is skipped unless `--force` is given.

## Repository layout

| Path | What it holds |
|---|---|
| `bench/` | the harness, the cases, and the results |
| `bench/cases/` | 8 coding tasks with hidden tests, 6 generated images, 11 briefs |
| `scripts/` | download, start, stop, verify, and measure scripts |
| `pi/models.ds4.json` | the provider fragment for the `pi` coding agent |
| `runbook.md` | the steps to bring a model up on this machine |
| `tasks/` | the task files that drove the work, with what was decided and why |
| `TODO.md` | the stage log, including the numbers each stage measured |

## Credentials

There are no credentials in this repository. No API key, no token, no password.

Two things that look like secrets and are not:

- `pi/models.ds4.json` holds the placeholder key `dsv4-local`. It is a dummy
  value that the local server accepts and ignores. It is not a credential.
- `bench/run_objective.py` reads a key from `~/.pi/agent/auth.json` at run time
  to grade one vision case. Only the path is in the repository, never the value.
  That file is outside the repository.

Model weights are not published here. The five models and their encoders are
about 713 GiB, and they stay in `~/ds4`.

## Licence

MIT. See `LICENSE`. Copyright (c) 2026 Michael Ignacio.