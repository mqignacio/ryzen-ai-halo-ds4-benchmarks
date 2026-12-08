# ryzen-ai-halo-ds4-benchmarks

Four local language models measured on one AMD Ryzen AI Halo machine, using the
`ds4` engine. Two benchmarks: an objective one scored by scripts, and a
subjective one scored blind by one human.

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

## The four models

| Profile | Model | Quantization | On disk | Regime | Context |
|---|---|---|---|---|---|
| `v4flash-vision` | DeepSeek V4 Flash Vision Exp | IQ2_XXS | 80.76 GiB | resident | 126,000 |
| `glm53-q2` | GLM 5.3 Flash | Q2 | 89.88 GiB | resident | 32,768 |
| `qwen38-q2` | Qwen3.8 Flash Next | Q2 | 137.10 GiB | resident, 41.73 GiB of it | 32,768 |
| `ds41f-q2` | DeepSeek V4.1 Flash 1017 | IQ2_XXS/Q2_K | 340.60 GiB | streamed from disk | 32,768 |

Qwen3.8 holds 41.72 GiB of weights and a 95.37 GiB BF16 n-gram table that the
server reads from the disk only. V4.1 holds 9.37 GiB of static weights and a
71.51 GiB expert cache, and reads the rest of its 340.60 GiB from the disk on
demand. That is why both fit in a 110 GiB pool. Both figures come from the
server's own load log.

## Results

Three results directories. Each holds its own raw log, generated report and
provenance record.

| Directory | What ran | Models | Report |
|---|---|---|---|
| `bench/results/20261130` | objective, 4 dimensions | 3 resident | `objective.md` |
| `bench/results/20261201` | subjective, blind packet | 3 resident | `subjective.md` |
| `bench/results/20261205` | objective and subjective | 4, one streamed | `objective.md`, `subjective.md` |

The 20261205 directory is the full comparison. It has 386 objective rows and 44
subjective answers, and it supersedes the other two for any question about all
four models.

### Objective, four models

| Model | Regime | Usable local context | Decode tok/s | Coding | Vision |
|---|---|---|---|---|---|
| DeepSeek V4 Flash Vision Exp | resident | 393,216 | 15.0 | 21/24 | 15/18 |
| GLM 5.3 Flash | resident | 196,608 | 15.6 | 24/24 | 18/18 |
| Qwen3.8 Flash Next | resident | 262,144 | 35.9 | 18/24 | 18/18 |
| DeepSeek V4.1 Flash 1017 | streaming | 262,144 | 11.0 | 21/24 | 15/18 |

What the numbers say:

- Qwen3.8 decodes more than twice as fast as the others. It also failed 6 of 24
  coding runs, more than any other model.
- GLM is the most reliable on coding at 24 of 24, and it has the smallest usable
  context at 196,608 tokens.
- V4 Flash Vision reaches the largest context at 393,216 tokens, and at that size
  the first answer takes about 47 minutes.
- V4.1 Flash, the 340.60 GiB model that reads its experts from the disk, reaches
  the same context as Qwen3.8 and decodes at 11.0 tok/s. Streaming costs 26.7% of
  the speed of the resident DeepSeek model, and it costs no context.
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

## How to reproduce

The scripts hold the load-bearing commands. The runbook explains each one.

```
# 1. weights, about 652 GiB for the four models and their encoders, into ~/ds4
scripts/pull-v41-set.sh                 # the V4.1 set, with hash checks
scripts/pull-model.sh --list            # the other profiles

# 2. start one model
scripts/start-ds4.sh glm53-q2
scripts/bench-ds4.sh                    # decode speed and first answer

# 3. the objective benchmark, about 17 h for four models
python3 bench/selfcheck_cases.py        # prove the hidden tests are sound
python3 bench/selftest_four_models.py   # prove the harness on fixtures
python3 bench/run_objective.py --results-dir bench/results/<date>
python3 bench/report_objective.py --results-dir bench/results/<date>
python3 bench/check_report.py --results-dir bench/results/<date>

# 4. the subjective benchmark, about 5 h of generation, then a human scores it
python3 bench/run_subjective.py --results-dir bench/results/<date>
python3 bench/run_subjective.py --results-dir bench/results/<date> --verify
# the human fills 188 cells in subjective_packet.md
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

Model weights are not published here. The four models and their encoders are
about 652 GiB, and they stay in `~/ds4`.

## Licence

MIT. See `LICENSE`. Copyright (c) 2026 Michael Ignacio.