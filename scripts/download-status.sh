#!/usr/bin/env bash
# Show whether model downloads are finished, running, queued, or stopped.
#
# Works from any shell: it reads the hf download process, the .incomplete file,
# and the network byte counter, so the download does not have to have been
# started from this terminal.
#
# Usage: scripts/download-status.sh                 whatever is running, else the set
#        scripts/download-status.sh <profile>       one profile, plus its encoder
#        scripts/download-status.sh --benchmark     the six files the benchmark needs
#        scripts/download-status.sh --all           every profile's main model
#
# States:
#   DONE     file exists and the byte count matches exactly
#   RUNNING  hf is fetching this file now
#   QUEUED   the pull driver is alive but this file has not started
#   STOPPED  nothing is running for it and it is not finished
#   BAD      file exists but the size is wrong
#
# Two different measurements, on purpose:
#   progress  comes from the .incomplete file, and it lags. hf stages chunks in
#             its Xet cache and writes in batches, so it sits still then jumps.
#   rate      comes from the network counter over a short window, because that
#             is the speed bytes are actually arriving. An ETA built from the
#             file size alone reads far too slow during the staging phase.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/models.sh
source "$REPO_DIR/scripts/models.sh"

MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"
CACHE_DIR="$MODELS_DIR/.cache/huggingface/download"

# Download order used by scripts/pull-benchmark-set.sh.
BENCHMARK_PROFILES="glm53-q2 qwen38-q2 v4flash-vision"

driver_alive() {
  pgrep -f "pull-benchmark-set.sh" >/dev/null 2>&1
}

running_pid_for() {
  local file="$1"
  pgrep -f "hf download .*${file}" 2>/dev/null | head -1 || true
}

# Largest .incomplete in the cache: the progress of whichever download is
# active. Only meaningful while exactly one download runs.
largest_incomplete() {
  python3 - "$CACHE_DIR" <<'PY'
import glob, os, sys
files = glob.glob(os.path.join(sys.argv[1], "*.incomplete"))
print(max((os.path.getsize(f) for f in files), default=0))
PY
}

default_iface() {
  ip route show default 2>/dev/null | awk '{print $5; exit}'
}

# Bytes per second arriving on the default interface over SECS seconds.
net_rate() {
  local secs="$1" iface r1 r2
  iface=$(default_iface)
  if [[ -z "$iface" || ! -r "/sys/class/net/$iface/statistics/rx_bytes" ]]; then
    echo 0
    return
  fi
  r1=$(cat "/sys/class/net/$iface/statistics/rx_bytes")
  sleep "$secs"
  r2=$(cat "/sys/class/net/$iface/statistics/rx_bytes")
  echo $(( (r2 - r1) / secs ))
}

ROWS=""
add_row() { ROWS+="$1"$'\n'; }

# collect LABEL FILE BYTES [RATE_BPS]
collect() {
  local label="$1" file="$2" bytes="$3" rate="${4:-0}"
  local final="$MODELS_DIR/$file"

  if [[ -f "$final" ]]; then
    local actual
    actual=$(stat -c %s "$final")
    if [[ "$actual" -eq "$bytes" ]]; then
      add_row "DONE"$'\t'"$label"$'\t'"$file"$'\t'"$bytes"$'\t'"$bytes"$'\t'"0"
    else
      add_row "BAD"$'\t'"$label"$'\t'"$file"$'\t'"$bytes"$'\t'"$actual"$'\t'"0"
    fi
    return
  fi

  local pid
  pid=$(running_pid_for "$file")
  if [[ -n "$pid" ]]; then
    add_row "RUNNING"$'\t'"$label"$'\t'"$file"$'\t'"$bytes"$'\t'"$(largest_incomplete)"$'\t'"$rate"
  elif driver_alive; then
    add_row "QUEUED"$'\t'"$label"$'\t'"$file"$'\t'"$bytes"$'\t'"0"$'\t'"0"
  else
    add_row "STOPPED"$'\t'"$label"$'\t'"$file"$'\t'"$bytes"$'\t'"0"$'\t'"0"
  fi
}

any_running() {
  local p
  for p in $MODEL_PROFILES; do
    load_model_profile "$p" || continue
    [[ -n "$(running_pid_for "$MODEL_FILE")" ]] && return 0
    [[ -n "$MODEL_VISION_FILE" && -n "$(running_pid_for "$MODEL_VISION_FILE")" ]] && return 0
  done
  return 1
}

report_set() {
  local title="$1"; shift
  local rate=0 p

  if any_running; then
    rate=$(net_rate 15)
  fi

  for p in "$@"; do
    load_model_profile "$p" || continue
    collect "$p" "$MODEL_FILE" "$MODEL_BYTES" "$rate"
    if [[ -n "$MODEL_VISION_FILE" ]]; then
      collect "$p (vision)" "$MODEL_VISION_FILE" "$MODEL_VISION_BYTES" "$rate"
    fi
  done

  printf '%s\n\n' "$title"
  printf '%s' "$ROWS" | python3 -c '
import sys

rows = [line.split("\t") for line in sys.stdin.read().splitlines() if line.strip()]
done_count = 0
remaining = 0

def gib(n):
    return n / 1024**3

for state, label, fname, total, done, rate in rows:
    total, done, rate = int(total), int(done), int(rate)
    if state == "DONE":
        done_count += 1
        status = "DONE"
        detail = f"{gib(total):5.2f} GiB"
    elif state == "RUNNING":
        pct = done / total * 100 if total else 0
        remaining += total - done
        eta = (total - done) / rate / 3600 if rate else 0
        status = "RUNNING"
        detail = f"{gib(done):5.1f}/{gib(total):.2f} GiB {pct:4.1f}%"
        if rate:
            detail += f" @{rate*8/1e6:4.1f}Mb/s eta {eta:4.1f}h"
    elif state == "QUEUED":
        remaining += total
        status = "QUEUED"
        detail = f"{gib(total):5.2f} GiB"
    elif state == "BAD":
        status = "BAD"
        detail = f"found {done:,} bytes, expected {total:,}"
    else:
        remaining += total
        status = "STOPPED"
        detail = f"{gib(total):5.2f} GiB"

    print(f"  {status:<8} {detail:<40} {label:<18} {fname}")

print()
if done_count == len(rows):
    print(f"ALL COMPLETE: {done_count} of {len(rows)} files verified by byte count.")
else:
    print(f"INCOMPLETE: {done_count} of {len(rows)} files verified. "
          f"{gib(remaining):.2f} GiB still to fetch.")
'
}

case "${1:-}" in
  --benchmark) report_set "Benchmark set (objective + subjective sessions):" $BENCHMARK_PROFILES ;;
  --all)       report_set "All profiles:" $MODEL_PROFILES ;;
  "")
    if any_running; then
      report_set "Running now:" $BENCHMARK_PROFILES
    else
      echo "Nothing is downloading right now."
      echo
      report_set "Benchmark set:" $BENCHMARK_PROFILES
    fi
    ;;
  *)
    load_model_profile "$1" || exit 1
    report_set "Profile $1:" "$1"
    ;;
esac