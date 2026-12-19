#!/usr/bin/env bash
# Model profiles for the ds4 server on this machine.
#
# Sourced by pull-model.sh and start-ds4.sh. One profile per GGUF: where it
# comes from, how big it is, how the server must be told to run it, and which
# vision encoder pairs with it.
#
# Sizes are exact byte counts from the Hugging Face API, so the download script
# can verify a finished file instead of trusting it.
#
# Context and streaming choices come from the upstream ds4 docs:
#   docs/MODELS.md        - file names, per-model memory notes
#   docs/STRIX_HALO.md    - the ROCm-specific starting configuration
#   docs/SSD_STREAMING.md - streaming cache budget behaviour
#   docs/QWEN38_FLASH_NEXT.md - Qwen resident weights and n-gram table
#
# Usage: source scripts/models.sh; load_model_profile glm53-q2

# shellcheck shell=bash

MODEL_PROFILES="v4-flash glm53-q2 qwen38-q2 ds41f-q2 qwen4-q4k v4flash-vision"

# Sets the MODEL_* variables for the named profile. Returns 1 on unknown names.
#
# MODEL_REPO MODEL_FILE MODEL_BYTES   the main GGUF
# MODEL_CTX                           context to run with
# MODEL_SSD MODEL_SSD_EXPERTS         SSD streaming instead of residency
# MODEL_MTP                           --mtp speculative decoding
# MODEL_PREFILL_CHUNK                 --prefill-chunk, empty means server default
# MODEL_VISION_FILE MODEL_VISION_REPO MODEL_VISION_BYTES
#                                     matching vision encoder, empty if none
# MODEL_BUILTIN_VISION                1 when the image encoder lives inside the
#                                     main GGUF, so VISION=1 needs no extra file
# MODEL_IMAGE                         engine image, empty means the shipped
#                                     toolbox. Set when no published image can
#                                     run this model; start-ds4.sh still lets
#                                     IMAGE= win
# MODEL_NOTE                          one line for humans
load_model_profile() {
  local name="$1"
  MODEL_REPO=""
  MODEL_FILE=""
  MODEL_BYTES=""
  MODEL_CTX=""
  MODEL_SSD=0
  MODEL_SSD_EXPERTS=""
  MODEL_MTP=0
  MODEL_PREFILL_CHUNK=""
  MODEL_VISION_FILE=""
  MODEL_VISION_REPO=""
  MODEL_VISION_BYTES=""
  MODEL_BUILTIN_VISION=0
  MODEL_IMAGE=""
  MODEL_NOTE=""

  case "$name" in
    v4-flash)
      MODEL_REPO="antirez/deepseek-v4-gguf"
      MODEL_FILE="DeepSeek-V4-Flash-IQ2XXS-w2Q2K-AProjQ8-SExpQ8-OutQ8-chat-v2-imatrix-0731.gguf"
      MODEL_BYTES=86720111488
      MODEL_CTX=126000
      MODEL_NOTE="DeepSeek V4 Flash 0731, IQ2_XXS imatrix, 80.76 GiB. Runs resident. Text only: images need the v4flash-vision checkpoint."
      ;;
    glm53-q2)
      MODEL_REPO="antirez/glm-5.3-flash-gguf"
      MODEL_FILE="GLM-5.3-Flash-Q2.gguf"
      MODEL_BYTES=96505816384
      # Largest ctx that loaded and returned the needle, 20261130. Planned memory
      # 95.23 GiB at this size, which is the closest of the four to the pool limit.
      MODEL_CTX=196608
      MODEL_MTP=1
      MODEL_VISION_REPO="antirez/glm-5.3-flash-gguf"
      MODEL_VISION_FILE="GLM-5.3-Flash-Vision-Encoder.gguf"
      MODEL_VISION_BYTES=1127280960
      MODEL_NOTE="GLM 5.3 Flash Q2, 89.88 GiB. Resident first; --ssd-streaming --ctx 4096 is the fallback. Embedded MTP draft block. Images work on ROCm through the encoder."
      ;;
    qwen38-q2)
      MODEL_REPO="antirez/qwen3.8-flash-next-gguf"
      MODEL_FILE="Qwen3.8-Flash-Next-Q2.gguf"
      MODEL_BYTES=147207127040
      # Largest ctx that loaded and returned the needle, 20261130. This is also the
      # model's architectural maximum. Planned memory 51.74 GiB at this size.
      MODEL_CTX=262144
      MODEL_MTP=1
      MODEL_PREFILL_CHUNK=1024
      MODEL_VISION_REPO="ggml-org/Qwen3.8-Flash-Next-GGUF"
      MODEL_VISION_FILE="mmproj-Qwen3.8-Flash-Next-Q8_0.gguf"
      MODEL_VISION_BYTES=616703104
      MODEL_NOTE="Qwen3.8 Flash Next Q2, 137.10 GiB on disk but only 41.73 GiB resident. The other 95.37 GiB is a BF16 n-gram table read from disk, so keep it on the NVMe. Embedded MTP."
      ;;
    ds41f-q2)
      MODEL_REPO="antirez/deepseek-v4.1-flash-gguf"
      MODEL_FILE="DeepSeek-V4.1-Flash-1017-IQ2_XXS-Q2_K-imatrix.gguf"
      MODEL_BYTES=365713686528
      # Largest ctx the ladder reached, 20261206, stopped on its time budget and not
      # on a failure. Planned memory 92.62 GiB at this size.
      MODEL_CTX=262144
      MODEL_SSD=1
      # The antirez encoder is rejected by the image: "DeepSeek vision sidecar
      # does not match the language checkpoint". The kyuz0 1017 BF16 encoder is
      # accepted and answered six of six cases on 2026-12-07, so it is the one
      # this profile declares. The two encoders are the same size and different
      # files; see the hash table in runbook.md.
      MODEL_VISION_REPO="kyuz0/deepseek-v4.1-flash-gguf"
      MODEL_VISION_FILE="DeepSeek-V4.1-Flash-1017-vision-BF16.gguf"
      MODEL_VISION_BYTES=970555552
      MODEL_NOTE="DeepSeek V4.1 Flash 1017, IQ2_XXS/Q2_K imatrix, 340.60 GiB. Cannot be resident: 189 GiB of Engram tables are read from disk, so it needs --ssd-streaming. Images work on ROCm through the kyuz0 1017 BF16 encoder; the antirez encoder of the same size is rejected as not matching this checkpoint."
      ;;
    qwen4-q4k)
      MODEL_REPO="antirez/qwen4-35b-a3b-gguf"
      MODEL_FILE="Qwen4-35B-A3B-Q4_K-Routed-BF16.gguf"
      # The Hub replaced this file on 2026-12-09: the 65,350,746,112-byte
      # text-only release plus the BF16 vision encoder appended at the end.
      # The language weights are byte for byte the same, so the older copy
      # upgrades by fetching the last 902,822,016 bytes. SHA-256
      # 9f4ec1d7a5d00d838ff14ba914076367dd5fa9e58bcb502d0b958de1673ba956
      # equals the Hub's own LFS id.
      MODEL_BYTES=66253568128
      # Largest context that loads and answers, measured 2026-12-19: the model's
      # own architectural maximum. Planned memory 72.76 GiB = resident 22.70 +
      # KV 28.20 + buffers 21.86, and USED_GTT was 67,626 MB of 112,640 MB.
      # The benchmark ladder reports the usable ceiling; this is the start value.
      # No published image loads this file: both `rocm-10.0` (2026-11-15) and
      # `rocm-10.0_20261214T201344` (2026-12-14) stop with `ds4: unsupported
      # qwen4exp embedding_length 2048`, because they build from
      # `kyuz0/ds4:main-gfx1151`, whose head is 2026-10-31. Build the engine with
      # `scripts/build-ds4-main.sh` and pass IMAGE= to start-ds4.sh.
      MODEL_CTX=1048576
      MODEL_MTP=1
      # No shipped image loads this file: build one from upstream with
      # scripts/build-ds4-main.sh, which tags both a dated tag and this alias.
      MODEL_IMAGE="ds4-qwen4:selfbuild"
      # The BF16 image encoder is appended inside the main GGUF, so there is no
      # separate --vision file to pass; the server loads it at startup.
      MODEL_BUILTIN_VISION=1
      MODEL_NOTE="Qwen4-35B-A3B Q4_K routed experts, BF16 elsewhere, 61.70 GiB on disk but only 23.56 GiB resident. The other 38.15 GiB is a BF16 n-gram table read from disk by default, so keep it on the NVMe. The vision encoder is inside this one GGUF, so no separate --vision file is passed."
      ;;
    v4flash-vision)
      MODEL_REPO="antirez/deepseek-v4-gguf"
      MODEL_FILE="DeepSeek-V4-Flash-Vision-Exp-IQ2XXS-w2Q2K-AProjQ8-SExpQ8-OutQ8.gguf"
      MODEL_BYTES=86720111776
      # Largest ctx that loaded and returned the needle, 20261130. Planned memory
      # 89.16 GiB at this size, so it fits the 110 GiB pool.
      MODEL_CTX=393216
      MODEL_VISION_REPO="antirez/deepseek-v4-gguf"
      MODEL_VISION_FILE="DeepSeek-V4-Flash-Vision-Encoder.gguf"
      MODEL_VISION_BYTES=932857760
      MODEL_NOTE="DeepSeek V4 Flash Vision Experimental, IQ2_XXS, 80.76 GiB. A separate checkpoint from the text model: the 0731 text file cannot take images. Needs the encoder passed with --vision."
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
    printf '  %-16s %-9s %s\n' "$p" \
      "$(python3 -c "print(f'{$MODEL_BYTES/1024**3:.2f} GiB')")" \
      "$MODEL_FILE"
  done
}

# The engine image a profile runs on, unless IMAGE says otherwise.
# One definition, so start-ds4.sh and the benchmark cannot disagree about which
# engine produced a number.
DEFAULT_IMAGE="docker.io/kyuz0/strix-halo-ds4-toolbox:rocm-10.0"
profile_image() {
  load_model_profile "${1:?profile}" || return 1
  printf '%s\n' "${MODEL_IMAGE:-$DEFAULT_IMAGE}"
}