#!/usr/bin/env bash
# Stop the ds4 server container and show how much GPU memory it freed.
#
# Usage: scripts/stop-ds4.sh

set -euo pipefail

CONTAINER="${CONTAINER:-ds4-server}"

if ! podman container exists "$CONTAINER" 2>/dev/null; then
  echo "Container $CONTAINER is not running."
  exit 0
fi

echo "==> Stopping $CONTAINER"
podman stop --time 30 "$CONTAINER"
podman rm --force "$CONTAINER" 2>/dev/null || true

echo
echo "==> GPU memory after stop"
amd-smi metric --mem-usage 2>/dev/null | grep -E "TOTAL_GTT|USED_GTT|FREE_GTT" || true
echo "OK: $CONTAINER stopped."