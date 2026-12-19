#!/usr/bin/env bash
# Start the ds4 inference server for one model profile, detached.
#
# This is the authoritative server command. It is the same `podman run` line
# ai-toolbox-cockpit builds for Server Mode (build_server_cmd in
# backends/ds4/server_runner.py), with `-it` replaced by `-d` so it runs in the
# background and logs go to `podman logs ds4-server`.
#
# Endpoint: http://127.0.0.1:8000/v1  (OpenAI compatible)
#
# Usage: scripts/start-ds4.sh <profile>
#        scripts/start-ds4.sh --list
#        DRY_RUN=1 scripts/start-ds4.sh glm53-q2     print the command only
# Profiles are defined in scripts/models.sh.
# Env overrides: CTX, PORT, KV_CACHE=1, SSD_STREAMING=0|1, SSD_EXPERTS,
#                MTP=0|1, MODELS_DIR

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/models.sh
source "$REPO_DIR/scripts/models.sh"

if [[ "${1:-}" == "--list" || -z "${1:-}" ]]; then
  echo "Usage: scripts/start-ds4.sh <profile>"
  echo "Profiles:"
  list_model_profiles
  [[ -z "${1:-}" ]] && exit 1
  exit 0
fi

PROFILE="$1"
load_model_profile "$PROFILE"

IMAGE="${IMAGE:-$(profile_image "$PROFILE")}"
CONTAINER="${CONTAINER:-ds4-server}"
MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"
PORT="${PORT:-8000}"
KV_CACHE="${KV_CACHE:-0}"
KV_DIR="${KV_DIR:-$HOME/.cache/ds4-kv}"
KV_MB="${KV_MB:-32768}"
DRY_RUN="${DRY_RUN:-0}"

# Profile defaults, each overridable from the environment.
CTX="${CTX:-$MODEL_CTX}"
SSD_STREAMING="${SSD_STREAMING:-$MODEL_SSD}"
SSD_EXPERTS="${SSD_EXPERTS:-$MODEL_SSD_EXPERTS}"
MTP="${MTP:-$MODEL_MTP}"
PREFILL_CHUNK="${PREFILL_CHUNK:-$MODEL_PREFILL_CHUNK}"
VISION="${VISION:-0}"

echo "Profile: $PROFILE"
echo "  $MODEL_NOTE"
echo

if [[ "$VISION" == "1" && -z "$MODEL_VISION_FILE" && "$MODEL_BUILTIN_VISION" != "1" ]]; then
  echo "ERROR: profile '$PROFILE' has no vision encoder. Set VISION=0 or pick another profile." >&2
  exit 1
fi

if [[ ! -f "$MODELS_DIR/$MODEL_FILE" ]]; then
  if [[ "$DRY_RUN" == "1" ]]; then
    echo "WARN: model not downloaded yet: $MODELS_DIR/$MODEL_FILE"
    echo
  else
    echo "ERROR: model not found: $MODELS_DIR/$MODEL_FILE" >&2
    echo "Run: scripts/pull-model.sh $PROFILE" >&2
    exit 1
  fi
fi

if [[ "$VISION" == "1" && -n "$MODEL_VISION_FILE" && ! -f "$MODELS_DIR/$MODEL_VISION_FILE" ]]; then
  if [[ "$DRY_RUN" == "1" ]]; then
    echo "WARN: vision encoder not downloaded yet: $MODELS_DIR/$MODEL_VISION_FILE"
    echo
  else
    echo "ERROR: vision encoder not found: $MODELS_DIR/$MODEL_VISION_FILE" >&2
    echo "Run: scripts/pull-model.sh $PROFILE --vision" >&2
    exit 1
  fi
fi

if [[ "$DRY_RUN" != "1" ]]; then
  if podman container exists "$CONTAINER" 2>/dev/null; then
    echo "ERROR: container $CONTAINER already exists. Run scripts/stop-ds4.sh first." >&2
    exit 1
  fi
  # A profile may need an engine image that is not the shipped toolbox. Catch a
  # missing image here, where the fix is one line, rather than at podman run.
  if ! podman image exists "$IMAGE" 2>/dev/null; then
    echo "ERROR: image not present locally: $IMAGE" >&2
    if [[ -n "$MODEL_IMAGE" ]]; then
      echo "This profile needs a self-built engine. Build it first:" >&2
      echo "  scripts/build-ds4-main.sh" >&2
      echo "or point at another image: IMAGE=<tag> scripts/start-ds4.sh $PROFILE" >&2
    else
      echo "Pull it: podman pull $IMAGE" >&2
    fi
    exit 1
  fi
  # Refuse to start when something else already listens on the port.
  if ss -tln 2>/dev/null | awk '{print $4}' | grep -qE "[:.]${PORT}$"; then
    echo "ERROR: port $PORT is already in use. Pick another with PORT=<n>." >&2
    exit 1
  fi
fi

ARGS=(
  run --rm -d --name "$CONTAINER"
  # amd-rocm runtime profile with podman keep-groups substitution
  --device /dev/dri
  --device /dev/kfd
  --group-add keep-groups
  --security-opt seccomp=unconfined
  # ROCm needs host IPC and ptrace to avoid HSA memory mapping errors
  --ipc=host
  --cap-add=SYS_PTRACE
  # ds4 ROCm kernel switches enabled by the cockpit by default
  --env DS4_ROCM_ENABLE_MXFP4_TILE4=1
  --env DS4_ROCM_MXFP4_DOWN_RGROUP=4
  # rootless podman
  --security-opt label=disable
  --userns=keep-id
  -p "127.0.0.1:${PORT}:${PORT}"
  -v "$MODELS_DIR:/models:ro"
)

if [[ "$KV_CACHE" == "1" ]]; then
  mkdir -p "$KV_DIR"
  ARGS+=(-v "$KV_DIR:/var/cache/ds4-kv")
fi

ARGS+=(
  "$IMAGE"
  ds4-server
  -m "/models/$MODEL_FILE"
  --ctx "$CTX"
  --host 0.0.0.0
  --port "$PORT"
)

if [[ "$SSD_STREAMING" == "1" ]]; then
  ARGS+=(--ssd-streaming)
  if [[ -n "$SSD_EXPERTS" ]]; then
    ARGS+=(--ssd-streaming-cache-experts "$SSD_EXPERTS")
  fi
fi

if [[ "$MTP" == "1" ]]; then
  ARGS+=(--mtp)
fi

if [[ -n "$PREFILL_CHUNK" ]]; then
  ARGS+=(--prefill-chunk "$PREFILL_CHUNK")
fi

if [[ "$VISION" == "1" && -n "$MODEL_VISION_FILE" ]]; then
  ARGS+=(--vision "/models/$MODEL_VISION_FILE")
fi

if [[ "$KV_CACHE" == "1" ]]; then
  ARGS+=(--kv-disk-dir /var/cache/ds4-kv --kv-disk-space-mb "$KV_MB")
fi

echo "  model   : $MODEL_FILE"
echo "  image   : $IMAGE"
echo "  ctx     : $CTX"
echo "  port    : 127.0.0.1:$PORT"
echo "  stream  : $([[ "$SSD_STREAMING" == "1" ]] && echo "ssd streaming${SSD_EXPERTS:+ (experts $SSD_EXPERTS)}" || echo "resident")"
echo "  mtp     : $([[ "$MTP" == "1" ]] && echo "on" || echo "off")"
echo "  prefill : ${PREFILL_CHUNK:-server default}"
if [[ "$VISION" == "1" ]]; then
  if [[ -n "$MODEL_VISION_FILE" ]]; then
    echo "  vision  : on ($MODEL_VISION_FILE)"
  else
    echo "  vision  : on (built into the model file)"
  fi
else
  echo "  vision  : off"
fi
echo "  kv disk : $([[ "$KV_CACHE" == "1" ]] && echo "on at $KV_DIR (${KV_MB} MB)" || echo "off")"
echo

if [[ "$DRY_RUN" == "1" ]]; then
  echo "DRY RUN, command only:"
  printf '%q ' podman "${ARGS[@]}"
  echo
  exit 0
fi

podman "${ARGS[@]}"

echo "Container started. Follow the load with:"
echo "  podman logs -f $CONTAINER"
echo "Wait for the server to listen, then run:"
echo "  scripts/verify-ds4.sh"