#!/usr/bin/env bash
# Replace the real home directory in tracked result files with a placeholder.
#
# Why: the published repo must not name the machine's user. Three result files
# carry it, two in a `results_dir` field and one inside a model's own traceback
# output. The substitution is counted and must be non-zero, and the count is
# recorded in bench/results/PROVENANCE.md so the edit is auditable.
#
# Usage: scripts/scrub-paths.sh [--check]
#   --check   report what would change, change nothing
#
# The replacement is /home/<user> -> /home/user. Placeholders that are already
# literal, such as /home/<user> in a task file, are left alone: the pattern
# matches a real user name, not angle brackets.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

CHECK=0
[[ "${1:-}" == "--check" ]] && CHECK=1

REAL_HOME="${HOME%/}"
PLACEHOLDER="/home/user"

if [[ -z "$REAL_HOME" || "$REAL_HOME" == "/" ]]; then
  echo "ERROR: HOME is not a usable path: '$REAL_HOME'" >&2
  exit 1
fi
if [[ "$REAL_HOME" == "$PLACEHOLDER" ]]; then
  echo "nothing to do: HOME already is $PLACEHOLDER"
  exit 0
fi

# Only tracked files, and only the ones that carry the path.
mapfile -t FILES < <(git grep -l --fixed-strings "$REAL_HOME" -- . || true)
if [[ "${#FILES[@]}" -eq 0 ]]; then
  echo "ERROR: no tracked file contains $REAL_HOME. Nothing was changed." >&2
  echo "If the scrub already ran, this is expected; pass --check to inspect." >&2
  exit 1
fi

echo "home to replace: $REAL_HOME"
echo "replacement    : $PLACEHOLDER"
echo "files          : ${#FILES[@]}"
total=0
for f in "${FILES[@]}"; do
  n=$(grep -o --fixed-strings "$REAL_HOME" "$f" | wc -l | tr -d ' ')
  echo "  $f: $n"
  total=$(( total + n ))
  if [[ "$CHECK" -eq 0 ]]; then
    python3 - "$f" "$REAL_HOME" "$PLACEHOLDER" <<'PY'
import sys
path, old, new = sys.argv[1], sys.argv[2], sys.argv[3]
with open(path, encoding="utf-8") as fh:
    text = fh.read()
with open(path, "w", encoding="utf-8") as fh:
    fh.write(text.replace(old, new))
PY
  fi
done

echo "total replacements: $total"
if [[ "$total" -eq 0 ]]; then
  echo "ERROR: counted zero replacements. That is a failure, not a no-op." >&2
  exit 1
fi
if [[ "$CHECK" -eq 1 ]]; then
  echo "check only, nothing written"
else
  echo "remaining occurrences of $REAL_HOME in tracked files: $(git grep -c --fixed-strings "$REAL_HOME" -- . | wc -l | tr -d ' ')"
fi