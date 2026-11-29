#!/usr/bin/env bash
# Download a model GGUF for the ds4 server, and optionally its vision encoder.
#
# Safe to re-run: hf download skips a finished file and resumes a partial one.
# The finished file's exact byte count is checked against the profile.
#
# Usage: scripts/pull-model.sh <profile> [--vision]
#        scripts/pull-model.sh --list
# Profiles are defined in scripts/models.sh.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/models.sh
source "$REPO_DIR/scripts/models.sh"

MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"

if [[ "${1:-}" == "--list" || -z "${1:-}" ]]; then
  echo "Usage: scripts/pull-model.sh <profile> [--vision | --vision-only]"
  echo "Profiles:"
  list_model_profiles
  [[ -z "${1:-}" ]] && exit 1
  exit 0
fi

PROFILE="$1"
WITH_VISION=0
VISION_ONLY=0
for arg in "${@:2}"; do
  case "$arg" in
    --vision) WITH_VISION=1 ;;
    --vision-only) WITH_VISION=1; VISION_ONLY=1 ;;
    *) echo "ERROR: unknown argument '$arg'" >&2; exit 1 ;;
  esac
done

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

# fetch REPO FILE BYTES LABEL
fetch() {
  local repo="$1" file="$2" bytes="$3" label="$4"
  echo "Profile  : $PROFILE ($label)"
  echo "Repo     : $repo"
  echo "File     : $file"
  echo "Target   : $MODELS_DIR"
  echo "Expected : $bytes bytes ($(python3 -c "print(f'{$bytes/1024**3:.2f} GiB')"))"
  echo

  if [[ ! -f "$MODELS_DIR/$file" ]]; then
    local need_kb avail_kb
    need_kb=$(( bytes / 1024 ))
    avail_kb=$(df -Pk "$MODELS_DIR" | awk 'NR==2 {print $4}')
    if (( avail_kb < need_kb )); then
      echo "ERROR: not enough space in $MODELS_DIR. Need $((need_kb/1024/1024)) GiB, have $((avail_kb/1024/1024)) GiB." >&2
      exit 1
    fi
  fi

  "$HF_BIN" download "$repo" "$file" --local-dir "$MODELS_DIR"

  local actual
  actual=$(stat -c %s "$MODELS_DIR/$file")
  if [[ "$actual" -ne "$bytes" ]]; then
    echo "FAIL: $file is $actual bytes, expected $bytes." >&2
    exit 1
  fi
  echo "OK: $MODELS_DIR/$file is $actual bytes."
  echo
}

if [[ "$VISION_ONLY" != "1" ]]; then
  fetch "$MODEL_REPO" "$MODEL_FILE" "$MODEL_BYTES" "main model"
fi

if [[ "$WITH_VISION" == "1" ]]; then
  if [[ -z "$MODEL_VISION_FILE" ]]; then
    echo "ERROR: profile '$PROFILE' has no vision encoder." >&2
    exit 1
  fi
  fetch "$MODEL_VISION_REPO" "$MODEL_VISION_FILE" "$MODEL_VISION_BYTES" "vision encoder"
fi