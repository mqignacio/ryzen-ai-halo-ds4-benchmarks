---
name: 20261129-benchmark_subjective
date: 2026-11-29
session_type: benchmark, subjective dimensions, human-judged
depends_on: tasks/20261129-benchmark_objective.md finished, or run independently
---

# Task: subjective benchmark of Qwen3.8 vs DeepSeek V4 Flash vs GLM 5.3 Flash

## Why this task exists

Four dimensions have no mechanical answer:

1. Professional / human writing
2. Project planning
3. Academic research and reasoning
4. Innovation

The human user judges these. **Your job is not to score them.** Your job is to
produce a blind, well-organised scoring packet, collect the human's scores, and
un-blind them correctly.

Hard rule: **the `aiand` API model must not judge these dimensions.** It was used
as the automated grader for objective dimensions only. Using it here would put a
model in judgement of model output on questions with no right answer, which is
not evidence.

## Models under test

| Profile | Model | Extra flags |
|---|---|---|
| `v4flash-vision` | DeepSeek V4 Flash Vision Exp | `VISION=1` |
| `glm53-q2` | GLM 5.3 Flash | `VISION=1`, `--mtp` |
| `qwen38-q2` | Qwen3.8 Flash Next | `VISION=1`, `--mtp`, `--prefill-chunk 1024` |

`v4flash-vision` is used so the profile matches the objective session. Read model
ids from `GET /v1/models`; never hardcode them.

Use the same sampling for all three: `temperature: 0`, fixed `seed`, thinking on,
`max_tokens` generous enough that no answer is cut off. **Check `finish_reason`
on every response** and re-run with a larger budget if it says `length`, then say
so in the report. A truncated answer is not a bad answer.

## The blinding protocol

This is the part that makes the result worth reading. Follow it exactly.

1. For each case, generate one answer per model.
2. Shuffle the three answers so the order is random, then label them `A`, `B`,
   `C` in that shuffled order. Do not label by model.
3. Write the packet to `bench/results/<YYYYMMDD>/subjective_packet.md`. It must
   contain only the case brief, the three answers, and blank score tables. No
   model names, no profile names, no file paths that leak identity, and no
   tell-tale formatting differences such as one answer being in a fenced block
   and another not. Normalise whitespace and strip model-specific boilerplate.
4. Write the mapping to `bench/results/<YYYYMMDD>/subjective_key.json` and do not
   open it until the human has finished scoring.
5. Make sure the same model is not always in the same position across cases. A
   model that is always `A` gets an unfair advantage from judge fatigue.

## Cases

### Dimension 1 — professional / human writing (3 briefs)

- A short formal reply to a regulator or customer complaint, where a factual
  correction is needed and the tone must stay calm.
- A section of a technical runbook for an operator who is not a specialist.
- The opening 200 words of a technical blog post for engineers.

Rubric, 1 to 5 each, with anchors below:

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| Clarity | reader cannot follow it | understandable with effort | reads once, no re-reading |
| Natural voice | obvious machine text | mostly natural | sounds like a careful human wrote it |
| Audience fit | wrong register for the reader | close enough | exactly the register asked for |
| Structure | no shape | some shape | shape serves the purpose |
| No fabrication | invents facts or sources | minor unsupported claim | every claim is supported or hedged |

### Dimension 2 — project planning (2 briefs)

- Plan a migration of a running service with a hard cutover date and a rollback.
- Plan a six-week research project with a go/no-go decision at the end.

Rubric, 1 to 5: milestones are dated and ordered; risks are named with
mitigations; exit criteria are testable; owners or roles are assigned;
dependencies are explicit; rollback or fallback exists.

### Dimension 3 — academic research and reasoning (4 problems)

- Two problems with a checkable final answer. Score the final answer mechanically
  first; if it is wrong, the human does not need to weigh in on style.
- Two open reasoning tasks: a methods critique, and a "which study design would
  answer this question" task. Human-judged.

Rubric for the open two, 1 to 5: the reasoning is valid; assumptions are stated;
counter-arguments are considered; the conclusion follows from the evidence given;
no invented citations.

### Dimension 4 — innovation (2 problems)

- An open problem in local inference on consumer hardware.
- An open problem in developer tooling.

Rubric, 1 to 5: the idea is specific rather than a category; it is feasible with
today's hardware; the risk or failure mode is acknowledged; it is not a reworded
version of an existing product; there is an argument for why it would work.

## Objective assists — compute these, do not score them

These reduce the human's load without pretending to measure taste. Report the
counts next to the answers; the human still decides.

- **Writing AI-tells.** Count occurrences from the `human-writing` skill's
  pattern list: "delve", "tapestry", "testament", "landscape", "realm",
  "it's not just X, it's Y", "in today's fast-paced", plus em-dash density,
  mean sentence length, and hedge density. Report counts per answer. A count is
  not a score.
- **Planning structure.** Mechanically check for the presence of a dated
  milestone list, a risk table, exit criteria, owners, dependencies, and a
  rollback section. Report present or absent per answer.
- **Reasoning answers.** Exact-match the two checkable final answers.
- **Innovation.** Count distinct proposals and check whether a feasibility
  argument and any supporting evidence are present.

Use the `professional-writing` skill for the register criteria and the
`human-writing` skill for the AI-tell list. Do not invent a new rubric when those
skills already define the criteria.

## What the human has to do

Produce one packet that a person can score in about 45 to 60 minutes:

- All cases for one dimension together, so the human holds one rubric in mind.
- Answers in full, not summarised. Do not paraphrase model output.
- A score table per case with the rubric criteria as rows and A/B/C as columns.
- The objective-assist counts beside each answer, clearly marked as counts.
- A short instruction block at the top: score blind, finish a dimension before
  looking at anything else, and do not try to guess which model wrote what.

Then wait. Do not proceed to un-blinding until the human says the scores are in.

## After the human scores

1. Un-blind with a script that joins `subjective_key.json` to the score table.
2. Report per-model median per criterion and overall, plus the spread.
3. Report where the models disagreed most, and quote the answer that drove it.
4. State the sample size honestly: 3 briefs for writing, 2 for planning, 4 for
   reasoning, 2 for innovation. This is a small sample and the report must say so.
5. Report whether the human's scores agreed with the objective assists, and where
   they did not.

## Deliverables

- `bench/run_subjective.py` — generates the packet and the key.
- `bench/unblind_subjective.py` — joins scores to models and prints the tables.
- `bench/results/<YYYYMMDD>/subjective_packet.md` — the blind packet.
- `bench/results/<YYYYMMDD>/subjective_key.json` — the mapping.
- `bench/results/<YYYYMMDD>/subjective.md` — the final report after un-blinding.
- `TODO.md` updated, one commit for the harness, one for the results.

## Exit criteria

- [ ] The packet contains no model identity anywhere, verified by grepping it for
      every model name, profile name and model id
- [ ] Every response checked for `finish_reason` before it entered the packet
- [ ] Every model appears in every position at least once across the cases
- [ ] Objective assists computed by script, not by hand
- [ ] Scores un-blinded only after the human confirmed they were complete
- [ ] Limitations section states the sample size per dimension and that one
      human judged, so no inter-rater agreement can be reported

## Honest framing for the report

Say this plainly in the report's opening: this is a small, single-machine,
single-judge comparison of three low-bit local quantizations. It is useful for
choosing which model to load on this box. It is not a leaderboard, and the four
dimensions here are judgements, not measurements.