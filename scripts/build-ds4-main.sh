#!/usr/bin/env bash
# Build a ds4 image from upstream `antirez/ds4` main, for ROCm 10.0 on gfx1151.
#
# Why this exists: every image published in the toolbox registry builds from
# `kyuz0/ds4` branch `main-gfx1151`, whose head is 2026-10-31 and which has no
# Qwen4-35B shape. Upstream added it on 2026-12-05 (`279e37a`), so no shipped
# image can load Qwen4. This builds the same recipe from upstream instead.
#
# It is the toolbox's own Dockerfile, fetched rather than vendored: that repo
# declares no licence, so redistributing the file would be presumptuous. The
# fetch is pinned by SHA-256 and the script refuses a different file.
#
# The image is NOT the image the four published models were measured on. Any
# number from it carries that label, and the report says so.
#
# Provenance: the Dockerfile clones a branch, so the commit is not fixed. This
# script resolves the branch head before building and records it next to the
# log. When the clone step runs (cache miss) the build log also carries a
# `ds4 source:` line, which is the authoritative record; a cache hit does not
# replay it.
#
# Usage:
#   scripts/build-ds4-main.sh                    # tag ds4-qwen4:selfbuild-<date>
#   TAG=ds4-qwen4:try1 scripts/build-ds4-main.sh
#
# Exit code 0 means the image exists. It does not mean the image runs; start it
# with `IMAGE=<tag> scripts/start-ds4.sh qwen4-q4k` and read the log.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TAG="${TAG:-ds4-qwen4:selfbuild-$(date +%Y%m%d)}"
ALIAS="${ALIAS:-ds4-qwen4:selfbuild}"
DS4_REPO="${DS4_REPO:-https://github.com/antirez/ds4.git}"
DS4_BRANCH="${DS4_BRANCH:-main}"
DOCKERFILE_URL="${DOCKERFILE_URL:-https://raw.githubusercontent.com/kyuz0/strix-halo-ds4-toolbox/main/toolboxes/Dockerfile.rocm-10.0}"
# The exact Dockerfile this script was proven against, 2026-12-19.
DOCKERFILE_SHA="${DOCKERFILE_SHA:-bc45c926bea356442c94cefd36677140639ff5f26c1ff258d6ef846d68cf209e}"
LOG_DIR="${LOG_DIR:-$REPO_DIR/logs}"
# The tag goes in the file name: a date-only name collided with a manual build
# on the same day and overwrote its log.
SAFE_TAG="${TAG//[:\/]/_}"
LOG="$LOG_DIR/$SAFE_TAG.log"
PROV="$LOG_DIR/$SAFE_TAG.src"

mkdir -p "$LOG_DIR"
TMPDIR_BUILD="$(mktemp -d)"
trap 'rm -rf "$TMPDIR_BUILD"' EXIT

echo "==> Dockerfile"
curl -fsSL "$DOCKERFILE_URL" -o "$TMPDIR_BUILD/Dockerfile.rocm-10.0"
actual=$(sha256sum "$TMPDIR_BUILD/Dockerfile.rocm-10.0" | cut -d' ' -f1)
if [[ "$actual" != "$DOCKERFILE_SHA" ]]; then
  echo "ERROR: the toolbox Dockerfile changed upstream." >&2
  echo "  expected $DOCKERFILE_SHA" >&2
  echo "  got      $actual" >&2
  echo "Read the new file, then set DOCKERFILE_SHA to accept it." >&2
  exit 1
fi
echo "OK: SHA-256 $actual (matches the proven file)"

echo
echo "==> Source : $DS4_REPO branch $DS4_BRANCH"
head_sha=$(git ls-remote "$DS4_REPO" "refs/heads/$DS4_BRANCH" | cut -f1)
if [[ -z "$head_sha" ]]; then
  echo "ERROR: could not resolve $DS4_BRANCH in $DS4_REPO" >&2
  exit 1
fi
echo "    branch head at build time: $head_sha"
echo "==> Tag    : $TAG"
echo "==> Log    : $LOG"
echo

# An empty build context on purpose: the Dockerfile clones its own source and
# copies nothing from here, so a context would only slow the build down.
mkdir -p "$TMPDIR_BUILD/empty"
podman build \
  --build-arg "REPO=$DS4_REPO" \
  --build-arg "BRANCH=$DS4_BRANCH" \
  -t "$TAG" \
  -f "$TMPDIR_BUILD/Dockerfile.rocm-10.0" \
  "$TMPDIR_BUILD/empty" 2>&1 | tee "$LOG"

# Stable alias so `scripts/start-ds4.sh qwen4-q4k` finds the engine without a
# dated tag on the command line. The dated tag stays the artifact of record.
podman tag "$TAG" "$ALIAS"
image_id=$(podman images --noheading --format '{{.Id}}' "$TAG" | head -1)
cloned=$(grep -m1 '^ds4 source:' "$LOG" || true)
if [[ -n "$cloned" ]]; then
  echo
  echo "==> Built source (from the log): $cloned"
else
  echo
  echo "==> Built source: the clone step was served from a cached layer, so the"
  echo "    log has no 'ds4 source:' line. The branch head at build time was"
  echo "    $head_sha. Re-run with --no-cache (edit the script) if you need the"
  echo "    clone output in the log for a fresh provenance record."
fi

{
  echo "tag: $TAG"
  echo "alias: $ALIAS"
  echo "image_id: $image_id"
  echo "built_at: $(TZ=Asia/Manila date '+%Y-%m-%dT%H:%M:%S%z')"
  echo "dockerfile_url: $DOCKERFILE_URL"
  echo "dockerfile_sha256: $actual"
  echo "ds4_repo: $DS4_REPO"
  echo "ds4_branch: $DS4_BRANCH"
  echo "ds4_branch_head_at_build: $head_sha"
  if [[ -n "$cloned" ]]; then
    echo "ds4_source_from_log: ${cloned#ds4 source: }"
  else
    echo "ds4_source_from_log: clone step served from cache; use ds4_branch_head_at_build"
  fi
} > "$PROV"

echo
echo "==> Provenance: $PROV"
echo "OK: image $TAG ($image_id), also tagged $ALIAS"
echo "Start Qwen4 on it with:"
echo "  IMAGE=$TAG scripts/start-ds4.sh qwen4-q4k"
