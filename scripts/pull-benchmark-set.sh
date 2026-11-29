#!/usr/bin/env bash
# Pull everything the three-model benchmark needs, in a sensible order.
#
# Encoders first (2.5 GiB total) so vision is ready early, then the two large
# models. Every step is idempotent: hf download resumes and skips finished
# files, and each file's exact byte count is checked by pull-model.sh.
#
# Total: about 220 GiB, roughly 12 hours on a 45 Mbit/s link.
#
# Usage: scripts/pull-benchmark-set.sh
# Check progress with: scripts/download-status.sh --benchmark

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

step() {
  echo
  echo "=============================================================="
  echo "== $*"
  echo "== $(date)"
  echo "=============================================================="
}

# Phase 1 - vision encoders, 1.05 + 0.57 + 0.87 GiB.
# --vision-only skips the main model, which for Qwen is 137 GiB and would
# otherwise push the encoders behind it.
step "GLM 5.3 Flash vision encoder"
bash scripts/pull-model.sh glm53-q2 --vision-only

step "Qwen3.8 vision encoder"
bash scripts/pull-model.sh qwen38-q2 --vision-only

step "DeepSeek V4 Flash Vision encoder"
bash scripts/pull-model.sh v4flash-vision --vision-only

# Phase 2 - main models, 137.10 then 80.76 GiB.
step "Qwen3.8 Flash Next Q2 main model (137.10 GiB)"
bash scripts/pull-model.sh qwen38-q2

step "DeepSeek V4 Flash Vision Experimental (80.76 GiB)"
bash scripts/pull-model.sh v4flash-vision

step "All benchmark downloads finished"
ls -lh "$HOME"/ds4/*.gguf