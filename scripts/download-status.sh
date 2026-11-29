#!/usr/bin/env bash
# Show whether a model download is finished, still running, or stopped.
#
# Reads the hf download process and its .incomplete file, so it works without
# the download being started from this shell.
#
# Usage: scripts/download-status.sh [profile]
#        scripts/download-status.sh --all
#
# Note: the .incomplete file lags the network. hf stages chunks in its Xet
# cache and writes in batches, so the percentage can sit still for minutes and
# then jump. The average rate below is measured against process run time, which
# is why it stays steady while the percentage does not.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/models.sh
source "$REPO_DIR/scripts/models.sh"

MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"
CACHE_DIR="$MODELS_DIR/.cache/huggingface/download"

status_one() {
  local profile="$1"
  load_model_profile "$profile" || return 1

  local final="$MODELS_DIR/$MODEL_FILE"
  local total="$MODEL_BYTES"
  local human_total
  human_total=$(python3 -c "print(f'{$total/1024**3:.2f} GiB')")

  # Finished: the final file exists and the size matches exactly.
  if [[ -f "$final" ]]; then
    local actual
    actual=$(stat -c %s "$final")
    if [[ "$actual" -eq "$total" ]]; then
      printf '%-12s DONE      %s (%s)\n' "$profile" "$human_total" "$MODEL_FILE"
      return 0
    fi
    printf '%-12s PARTIAL   %s on disk, expected %s bytes, found %s\n' \
      "$profile" "$human_total" "$total" "$actual"
    return 0
  fi

  # Still running?
  local pid elapsed
  pid=$(pgrep -f "hf download .*$MODEL_FILE" | head -1 || true)
  if [[ -z "$pid" ]]; then
    local partial
    partial=$(find "$CACHE_DIR" -name '*.incomplete' -newermt "$(date -d '-30 days' +%Y-%m-%d)" 2>/dev/null | head -1 || true)
    printf '%-12s STOPPED   %s, not running and not finished. Re-run: scripts/pull-model.sh %s\n' \
      "$profile" "$human_total" "$profile"
    return 0
  fi

  elapsed=$(ps -o etimes= -p "$pid" | tr -d ' ')
  local done_bytes
  done_bytes=$(python3 - "$CACHE_DIR" <<'PY'
import glob, os, sys
files = glob.glob(os.path.join(sys.argv[1], "*.incomplete"))
print(max((os.path.getsize(f) for f in files), default=0))
PY
)

  python3 - "$profile" "$done_bytes" "$total" "$elapsed" "$human_total" <<'PY'
import sys
profile, done, total, elapsed, human_total = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
pct = done / total * 100
rate = done / elapsed if elapsed else 0
eta = (total - done) / rate if rate else 0
line = f"{profile:<12} RUNNING   {done/1024**3:6.2f} / {human_total} = {pct:5.1f}%"
if rate:
    line += f"   avg {rate*8/1e6:5.1f} Mbit/s   eta {eta/3600:4.1f} h"
print(line)
PY
}

if [[ "${1:-}" == "--all" ]]; then
  for p in $MODEL_PROFILES; do
    status_one "$p"
  done
  exit 0
fi

if [[ -n "${1:-}" ]]; then
  status_one "$1"
  exit 0
fi

# No argument: report whichever profile is running or done.
for p in $MODEL_PROFILES; do
  load_model_profile "$p" || continue
  if pgrep -f "hf download .*$MODEL_FILE" >/dev/null 2>&1; then
    status_one "$p"
    exit 0
  fi
done
for p in $MODEL_PROFILES; do
  load_model_profile "$p" || continue
  if [[ -f "$MODELS_DIR/$MODEL_FILE" ]]; then
    status_one "$p"
    exit 0
  fi
done
echo "No download running and no finished model found in $MODELS_DIR"
echo "Profiles:"
list_model_profiles