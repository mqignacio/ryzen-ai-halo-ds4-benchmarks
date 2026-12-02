# Objective benchmark harness

Measures four things about the four local models, with no human judgement:

1. maximum usable context window
2. token output speed
3. coding
4. visual skills

Subjective quality (writing, planning, research, innovation) is out of scope
here. See `tasks/20261129-benchmark_subjective.md` and the section below.

## What is in here

| File | What it does |
|---|---|
| `ds4_client.py` | start/stop one model profile, wait for readiness, parse load numbers from `podman logs`, read GPU memory, send a streaming chat request, append to `raw.jsonl` |
| `capabilities.py` | the one place that says which profile has vision and which one is streamed; `regime` must agree with `MODEL_SSD` in `scripts/models.sh` |
| `gguf_meta.py` | read the architectural context limit out of a GGUF header (the server does not print it) |
| `run_objective.py` | the driver for all four dimensions |
| `report_objective.py` | rebuild `objective.md` from `raw.jsonl` |
| `report_template.md` | the report's prose, with `{{PLACEHOLDER}}` markers |
| `coding_runner.py` | run one hidden test suite against one solution file |
| `selfcheck_cases.py` | prove every hidden suite passes a correct solution and fails a wrong one |
| `selftest_four_models.py` | prove the four-model harness on fixtures, with no model on disk |
| `make_vision_cases.py` | draw the six test images and write `cases/vision/cases.json` |
| `cases/coding/<id>/` | `prompt.md` (what the model sees) and `tests.py` (hidden) |
| `cases/vision/` | the generated PNGs and their known answers |

## Re-run everything

```
python3 bench/make_vision_cases.py     # images (only needed once)
python3 bench/selfcheck_cases.py       # prove the hidden tests are sound
python3 bench/selftest_four_models.py  # prove the four-model harness on fixtures
python3 bench/run_objective.py         # 20-30 h for all four models
python3 bench/report_objective.py      # rebuild the report
```

One profile runs from disk instead of from memory. `ds41f-q2` is 340.60 GiB and
starts with `--ssd-streaming`, so its speed numbers describe this NVMe as much as
the model. Every row carries a `regime` field (`resident` or `streaming`) and the
report prints it in the summary table. Do not read a streamed row against a
resident row as if they were the same measurement.

One profile has no working image path on ROCm. Upstream ds4 documents V4.1 Flash
vision as Metal-only, so the driver skips the vision dimension for `ds41f-q2`,
records the reason, and the report prints `n/a (no ROCm encoder for this
checkpoint)`. That cell is not zero passes.

Useful flags:

```
--profiles glm53-q2              one model only
--dimensions coding,vision       skip the long context ladder
--runs 3                         runs per cell (default 3)
--context-budget-min 330         per-model time budget, resident models
--streaming-context-budget-min 240
                                 same budget for a streamed model (default from
                                 bench/capabilities.py)
--ladder 8192,16384              override the ctx ladder (harness smoke test)
--only-cases c1_slugify          restrict coding/vision to named cases
--force                          re-run a dimension that already has rows
--results-dir bench/results/DATE
```

The driver resumes: a `(profile, dimension)` pair that already has rows is
skipped unless `--force` is given.

## How the numbers stay honest

- Every request and response goes into `bench/results/<date>/raw.jsonl`. A row
  carries `ts`, `model_profile`, `model_id`, `dimension`, `case_id`, `run`,
  `params`, `response_text`, `reasoning_chars`, `usage`, `latency_s`, `verdict`.
- `report_objective.py` computes every table cell from that file. No number in
  the report is typed by hand, and the report carries the SHA-256 of the raw log
  it was built from.
- Failures are recorded as results. A refusal, a truncation, a timeout, an
  under-filled needle prompt and a load that never becomes ready all produce a
  row with a `fail_reason`.
- A context rung passes only when the server loads, the prefill completes, the
  achieved `prompt_tokens` is at least 95% of the requested ctx, and the planted
  six-digit code comes back exactly.
- Each needle run uses a different filler seed, so a pass cannot come from the
  server's prefix cache. `cached_tokens` is recorded per attempt to prove it.

## Subjective benchmark (human-judged)

A separate harness asks the same 11 briefs to all four models, hides which
model wrote which answer, and gives one human a blind packet to score. Each case
has four answers in positions A to D, and the packet asks for 188 score cells.

| File | What it does |
|---|---|
| `cases/subjective/cases.json` | the 11 briefs, the rubrics, and the two checkable answers |
| `run_subjective.py` | generate answers, sanitise model identity, shuffle under a position-balance rule, write the packet and the sealed key; `--verify` runs the exit checks |
| `unblind_subjective.py` | parse the filled score tables, join them to the key, write `subjective.md` |

```
python3 bench/run_subjective.py --selftest
python3 bench/run_subjective.py            # ~4 h of generation, resumable
python3 bench/run_subjective.py --verify   # must print 6/6
# the human scores bench/results/<date>/subjective_packet.md
python3 bench/unblind_subjective.py --check-only
python3 bench/unblind_subjective.py --confirm-scores-complete --write-report
```

`raw_subjective.jsonl` and `subjective_key.json` are **not blind**: they name the
model behind every answer. Read them only after the scores are in.

## Known sharp edges in this repo

- The container publishes its port before the model is loaded. Readiness means
  `/v1/models` answers.
- `/v1/models` reports the running `--ctx`, not the architectural maximum.
- A reasoning model with a small `max_tokens` spends the budget thinking and
  returns empty text with `finish_reason: length`. Check `finish_reason` before
  scoring anything.
- The server ignores client sampling knobs while thinking is on, so
  `temperature: 0` and `seed` are recorded as sent, not as honoured.