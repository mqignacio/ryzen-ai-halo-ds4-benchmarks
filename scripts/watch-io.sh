#!/usr/bin/env bash
# Sample disk throughput and GPU shared memory once a second, as CSV.
#
# Why this exists: `iostat` and `amdgpu_top` are not installed on this box, and a
# streamed model's decode speed depends on whether its Engram table reads keep up
# with the GPU. So watch the two counters that answer that question directly:
#
#   read_mib_s   sectors read from the disk that holds ~/ds4, from /proc/diskstats
#   used_gtt_mb  GPU shared memory in use, from amd-smi
#
# Usage:
#   scripts/watch-io.sh [seconds] [interval] > /tmp/io.csv
#   scripts/watch-io.sh 600 1 > logs/io-stage1.csv &
#
# The first line is the header. Stop it with `kill`, or let the duration run out.

set -euo pipefail

DURATION="${1:-600}"
INTERVAL="${2:-1}"
MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"

# The block device that backs MODELS_DIR, so a second disk does not pollute the
# reading. `df` reports the device name without /dev/.
DEV_NAME=$(df --output=source "$MODELS_DIR" | tail -1 | sed 's|/dev/||')
if [[ -z "$DEV_NAME" ]]; then
  echo "ERROR: cannot find the device that backs $MODELS_DIR" >&2
  exit 1
fi

read_sectors() {
  awk -v dev="$DEV_NAME" '$3 == dev {print $6; found=1} END {if (!found) print 0}' /proc/diskstats
}

gtt_used() {
  amd-smi metric --mem-usage 2>/dev/null | awk '/USED_GTT:/ {gsub(/[^0-9]/,"",$2); print $2+0; found=1} END {if (!found) print 0}'
}

SECTOR=512
prev=$(read_sectors)
echo "ts,elapsed_s,read_mib_s,used_gtt_mb,device"
start=$(date +%s)
for ((i = 1; i <= DURATION; i++)); do
  sleep "$INTERVAL"
  now=$(read_sectors)
  delta=$(( now - prev ))
  prev=$now
  read_mib_s=$(python3 -c "print(f'{$delta * $SECTOR / $INTERVAL / 1024 / 1024:.2f}')")
  echo "$(date +%H:%M:%S),$(( $(date +%s) - start )),${read_mib_s},$(gtt_used),${DEV_NAME}"
done