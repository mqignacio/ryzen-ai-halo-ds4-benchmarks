# Provenance of the published results

This file records every edit made to the result files after they were generated,
so a reader can tell measured data from a later change.

## Absolute home path replaced, 2026-12-08

Three result files carried the machine's real home directory. They were rewritten
with `/home/user` in its place, because the published repo must not name the
user. The command was `scripts/scrub-paths.sh`, which only touches tracked files
and refuses to finish if it counted zero replacements.

| File | Replacements | What the path was |
|---|---|---|
| `bench/results/20261201/subjective_key.json` | 1 | the `results_dir` field |
| `bench/results/20261205/subjective_key.json` | 1 | the `results_dir` field |
| `bench/results/20261130/raw-attempt1-budget2048.jsonl` | 2 | a path inside one model's own traceback output, in the `c4_lru_cache` row |

Total: 4 replacements in 3 files. After the run, a fixed-string search for the
real home path across tracked files returns nothing, and every JSON file still
parses.

Two things were deliberately left alone:

- The task file contains the literal strings `/home/<user>` and `/home/user`.
  Those are the instruction that describes this substitution, not real paths.
- `runbook.md` and `scripts/watch-io.sh` mention `/tmp/...` paths in examples.
  They name no user and no machine.

Nothing else in any result file was edited. Every number in `objective.md` and
`subjective.md` is recomputed from the raw logs by `report_objective.py` and
`unblind_subjective.py`, so the scrub cannot have changed a result.

## Absolute home path replaced, 2026-12-20 (v1.1.0)

One new result file carried the real home directory, in the same `results_dir`
field as before.

| File | Replacements | What the path was |
|---|---|---|
| `bench/results/20261219/subjective_key.json` | 1 | the `results_dir` field |

`scripts/scrub-paths.sh` counted the replacement, refused nothing, and a
fixed-string search for the real home path across tracked files returns nothing
afterwards. Every JSON file still parses.

## The subjective packets were edited by hand, on purpose

`bench/results/20261205/subjective_packet.md` holds the human's 188 scores, and
`bench/results/20261219/subjective_packet.md` holds 47 more for Qwen4. The keys
record `packet_sha256_at_generation`, and the packets no longer match it,
because filling the score tables is the intended edit. The score cells are the
only thing written into that file. `unblind_subjective.py --check-only` reads
every cell and reports any value outside 1 to 5 or any missing cell.