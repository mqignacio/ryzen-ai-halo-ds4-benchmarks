#!/usr/bin/env bash
# Pull the DeepSeek V4.1 Flash 1017 files: two encoders, then the 340.60 GiB model.
#
# The two encoders are 0.90 GiB each and finish in minutes. They go first on
# purpose: the antirez encoder unblocks the Stage 1 vision probe, and the kyuz0
# encoder's SHA-256 decides whether Stage 3b can reuse the language file we are
# about to download. The language model is the long pole and starts right after
# them, within the first minutes of the run.
#
# The kyuz0 language file is a different quantization of the same checkpoint and
# is NOT part of this pull. See tasks/20261202-v41flash_and_public_repo.md.
#
# Every step is idempotent. The two encoders come from `pull-model.sh` through
# the Hub's own client, which is fine for 0.90 GiB files. The 340.60 GiB
# language model goes through `scripts/fetch-resumable.sh`, because a failed Xet
# download of that size costs the whole transfer.
#
# Total: 342.40 GiB, roughly 13 hours on a 60 Mbit/s link.
#
# Usage: scripts/pull-v41-set.sh
# Check progress with: scripts/download-status.sh ds41f-q2

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"

# The hf CLI ships inside the ai-toolbox-cockpit venv; it is not on PATH.
HF_BIN="$HOME/.local/share/pipx/venvs/ai-toolbox-cockpit/bin/hf"
if [[ ! -x "$HF_BIN" ]]; then
  HF_BIN="$(command -v hf || true)"
fi
if [[ -z "$HF_BIN" || ! -x "$HF_BIN" ]]; then
  echo "ERROR: hf CLI not found. Install it with: pipx install git+https://github.com/kyuz0/ai-toolbox-cockpit.git" >&2
  exit 1
fi

mkdir -p "$MODELS_DIR"

# Use the plain HTTP path, not the Xet chunk store.
#
# On 2026-12-02 the Xet path failed at about 80% of the 340.60 GiB language model
# with "CAS Client Error: Request middleware error" against us.aws.cdn.hf.co, and
# it deleted the partial file on the way out, so eight hours of transfer were
# lost. The plain path keeps one resumable `<file>.incomplete` and resumes it
# after any interruption, which is the property that matters on a long download
# over a home link.
export HF_HUB_DISABLE_XET="${HF_HUB_DISABLE_XET:-1}"

step() {
  echo
  echo "=============================================================="
  echo "== $*"
  echo "== $(date)"
  echo "=============================================================="
}

# fetch_direct REPO FILE BYTES
# Same contract as fetch() in pull-model.sh, for a file that has no profile.
fetch_direct() {
  local repo="$1" file="$2" bytes="$3"
  echo "Repo     : $repo"
  echo "File     : $file"
  echo "Target   : $MODELS_DIR"
  echo "Expected : $bytes bytes"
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

step "DeepSeek V4.1 Flash vision encoder, antirez (0.90 GiB)"
bash scripts/pull-model.sh ds41f-q2 --vision-only

step "DeepSeek V4.1 Flash 1017 vision encoder, kyuz0 BF16 (0.90 GiB, hash comparison only)"
fetch_direct kyuz0/deepseek-v4.1-flash-gguf \
  DeepSeek-V4.1-Flash-1017-vision-BF16.gguf 970555552

step "DeepSeek V4.1 Flash 1017 IQ2_XXS/Q2_K language model, antirez (340.60 GiB)"
# Not `pull-model.sh`: on 2026-12-02 the Xet path failed at about 80% of this
# file and deleted the partial, and the plain `hf` path refuses a file this
# large. See scripts/fetch-resumable.sh for the reason and the mechanism.
# The SHA-256 is the Hub's own LFS object id for this file.
bash scripts/fetch-resumable.sh \
  antirez/deepseek-v4.1-flash-gguf \
  DeepSeek-V4.1-Flash-1017-IQ2_XXS-Q2_K-imatrix.gguf \
  365713686528 \
  5296e85ff64b42ecb62c8d0c0c54e1caa07e3df8e93112f2365ebbaed62ce93a \
  8

step "All V4.1 downloads finished"
ls -l "$MODELS_DIR"/*V4.1*.gguf
sha256sum "$MODELS_DIR"/DeepSeek-V4.1-Flash-Vision.gguf \
          "$MODELS_DIR"/DeepSeek-V4.1-Flash-1017-vision-BF16.gguf