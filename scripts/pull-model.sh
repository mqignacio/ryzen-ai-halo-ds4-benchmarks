#!/usr/bin/env bash
# Download a model GGUF for the ds4 server.
#
# Safe to re-run: hf download skips a finished file and resumes a partial one.
# The finished file's exact byte count is checked against the profile.
#
# Usage: scripts/pull-model.sh <profile>
#        scripts/pull-model.sh --list
# Profiles are defined in scripts/models.sh.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/models.sh
source "$REPO_DIR/scripts/models.sh"

MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"

if [[ "${1:-}" == "--list" || -z "${1:-}" ]]; then
  echo "Usage: scripts/pull-model.sh <profile>"
  echo "Profiles:"
  list_model_profiles
  [[ -z "${1:-}" ]] && exit 1
  exit 0
fi

PROFILE="$1"
load_model_profile "$PROFILE"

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

echo "Profile  : $PROFILE"
echo "Repo     : $MODEL_REPO"
echo "File     : $MODEL_FILE"
echo "Target   : $MODELS_DIR"
echo "Expected : $MODEL_BYTES bytes ($(python3 -c "print(f'{$MODEL_BYTES/1024**3:.2f} GiB')"))"
echo

# Free space check before starting a long download.
NEED_KB=$(( MODEL_BYTES / 1024 ))
if [[ ! -f "$MODELS_DIR/$MODEL_FILE" ]]; then
  AVAIL_KB=$(df -Pk "$MODELS_DIR" | awk 'NR==2 {print $4}')
  if (( AVAIL_KB < NEED_KB )); then
    echo "ERROR: not enough space in $MODELS_DIR. Need $((NEED_KB/1024/1024)) GiB, have $((AVAIL_KB/1024/1024)) GiB." >&2
    exit 1
  fi
fi

"$HF_BIN" download "$MODEL_REPO" "$MODEL_FILE" --local-dir "$MODELS_DIR"

ACTUAL=$(stat -c %s "$MODELS_DIR/$MODEL_FILE")
if [[ "$ACTUAL" -ne "$MODEL_BYTES" ]]; then
  echo "FAIL: size is $ACTUAL bytes, expected $MODEL_BYTES." >&2
  exit 1
fi
echo "OK: $MODELS_DIR/$MODEL_FILE is $ACTUAL bytes."