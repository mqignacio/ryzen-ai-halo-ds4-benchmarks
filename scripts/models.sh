#!/usr/bin/env bash
# Model profiles for the ds4 server on this machine.
#
# Sourced by pull-model.sh and start-ds4.sh. One profile per GGUF: where it
# comes from, how big it is, and how the server must be told to run it.
#
# Sizes are exact byte counts from the Hugging Face API, so the download script
# can verify a finished file instead of trusting it.
#
# Context and streaming choices come from the upstream ds4 docs:
#   docs/MODELS.md        - file names, per-model memory notes
#   docs/STRIX_HALO.md    - the ROCm-specific starting configuration
#   docs/SSD_STREAMING.md - streaming cache budget behaviour
#
# Usage: source scripts/models.sh; load_model_profile glm53-q2

# shellcheck shell=bash

MODEL_PROFILES="v4-flash glm53-q2 ds41f-q2"

# Sets MODEL_REPO MODEL_FILE MODEL_BYTES MODEL_CTX MODEL_SSD MODEL_SSD_EXPERTS
# MODEL_MTP MODEL_NOTE for the named profile. Returns 1 on an unknown name.
load_model_profile() {
  local name="$1"
  MODEL_REPO=""
  MODEL_FILE=""
  MODEL_BYTES=""
  MODEL_CTX=""
  MODEL_SSD=0
  MODEL_SSD_EXPERTS=""
  MODEL_MTP=0
  MODEL_NOTE=""

  case "$name" in
    v4-flash)
      MODEL_REPO="antirez/deepseek-v4-gguf"
      MODEL_FILE="DeepSeek-V4-Flash-IQ2XXS-w2Q2K-AProjQ8-SExpQ8-OutQ8-chat-v2-imatrix-0731.gguf"
      MODEL_BYTES=86720111488
      MODEL_CTX=126000
      MODEL_NOTE="DeepSeek V4 Flash 0731, IQ2_XXS imatrix, 80.76 GiB. Runs resident."
      ;;
    glm53-q2)
      MODEL_REPO="antirez/glm-5.3-flash-gguf"
      MODEL_FILE="GLM-5.3-Flash-Q2.gguf"
      MODEL_BYTES=96505816384
      MODEL_CTX=32768
      MODEL_MTP=1
      MODEL_NOTE="GLM 5.3 Flash Q2, 89.88 GiB. Resident first; --ssd-streaming --ctx 4096 is the fallback. Has an embedded MTP draft block, so --mtp needs no second file."
      ;;
    ds41f-q2)
      MODEL_REPO="antirez/deepseek-v4.1-flash-gguf"
      MODEL_FILE="DeepSeek-V4.1-Flash-1017-IQ2_XXS-Q2_K-imatrix.gguf"
      MODEL_BYTES=365713686528
      MODEL_CTX=4096
      MODEL_SSD=1
      MODEL_NOTE="DeepSeek V4.1 Flash 1017, IQ2_XXS/Q2_K imatrix, 340.60 GiB. Cannot be resident: 189 GiB of Engram tables are read from disk, so it needs --ssd-streaming. ROCm does text only."
      ;;
    *)
      echo "ERROR: unknown model profile '$name'. Known profiles: $MODEL_PROFILES" >&2
      return 1
      ;;
  esac
}

# One line per profile, for --list and for error messages.
list_model_profiles() {
  local p
  for p in $MODEL_PROFILES; do
    load_model_profile "$p" || continue
    printf '  %-12s %-8s %s\n' "$p" "$(python3 -c "print(f'{$MODEL_BYTES/1024**3:.2f} GiB')")" "$MODEL_FILE"
  done
}