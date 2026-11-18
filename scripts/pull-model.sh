#!/usr/bin/env bash
# Download the DeepSeek V4 Flash IQ2_XXS imatrix GGUF from Hugging Face.
#
# Safe to re-run: hf download skips a finished file and resumes a partial one.
# The file is 86,720,111,488 bytes (80.76 GiB) and lands in ~/ds4.
#
# Usage: scripts/pull-model.sh

set -euo pipefail

MODEL_REPO="${MODEL_REPO:-antirez/deepseek-v4-gguf}"
MODEL_FILE="${MODEL_FILE:-DeepSeek-V4-Flash-IQ2XXS-w2Q2K-AProjQ8-SExpQ8-OutQ8-chat-v2-imatrix-0731.gguf}"
MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"
EXPECTED_BYTES=86720111488

# ai-toolbox-cockpit ships the hf CLI in its own venv; it is not on PATH.
HF_BIN="$HOME/.local/share/pipx/venvs/ai-toolbox-cockpit/bin/hf"
if [[ ! -x "$HF_BIN" ]]; then
  HF_BIN="$(command -v hf || true)"
fi
if [[ -z "$HF_BIN" || ! -x "$HF_BIN" ]]; then
  echo "ERROR: hf CLI not found. Install it with: pipx install git+https://github.com/kyuz0/ai-toolbox-cockpit.git" >&2
  exit 1
fi

mkdir -p "$MODELS_DIR"

echo "Repo     : $MODEL_REPO"
echo "File     : $MODEL_FILE"
echo "Target   : $MODELS_DIR"
echo "Expected : $EXPECTED_BYTES bytes (80.76 GiB)"
echo

"$HF_BIN" download "$MODEL_REPO" "$MODEL_FILE" --local-dir "$MODELS_DIR"

ACTUAL=$(stat -c %s "$MODELS_DIR/$MODEL_FILE")
if [[ "$ACTUAL" -ne "$EXPECTED_BYTES" ]]; then
  echo "FAIL: size is $ACTUAL bytes, expected $EXPECTED_BYTES." >&2
  exit 1
fi
echo "OK: $MODELS_DIR/$MODEL_FILE is $ACTUAL bytes."