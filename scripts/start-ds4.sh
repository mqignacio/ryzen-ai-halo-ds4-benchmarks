#!/usr/bin/env bash
# Start the ds4 inference server for DeepSeek V4 Flash, detached.
#
# This is the authoritative server command. It is the same `podman run` line
# ai-toolbox-cockpit builds for Server Mode (build_server_cmd in
# backends/ds4/server_runner.py), with `-it` replaced by `-d` so it runs in the
# background and logs go to `podman logs ds4-server`.
#
# Endpoint: http://127.0.0.1:8000/v1  (OpenAI compatible)
#
# Usage: scripts/start-ds4.sh
# Env:   CTX (default 126000), PORT (default 8000), KV_CACHE=1 to enable
#        KV cache disk offload, MODELS_DIR (default ~/ds4)

set -euo pipefail

IMAGE="${IMAGE:-docker.io/kyuz0/strix-halo-ds4-toolbox:rocm-10.0}"
CONTAINER="${CONTAINER:-ds4-server}"
MODEL_FILE="${MODEL_FILE:-DeepSeek-V4-Flash-IQ2XXS-w2Q2K-AProjQ8-SExpQ8-OutQ8-chat-v2-imatrix-0731.gguf}"
MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"
CTX="${CTX:-126000}"
PORT="${PORT:-8000}"
KV_CACHE="${KV_CACHE:-0}"
KV_DIR="${KV_DIR:-$HOME/.cache/ds4-kv}"
KV_MB="${KV_MB:-32768}"

if [[ ! -f "$MODELS_DIR/$MODEL_FILE" ]]; then
  echo "ERROR: model not found: $MODELS_DIR/$MODEL_FILE" >&2
  echo "Run scripts/pull-model.sh first." >&2
  exit 1
fi

if podman container exists "$CONTAINER" 2>/dev/null; then
  echo "ERROR: container $CONTAINER already exists. Run scripts/stop-ds4.sh first." >&2
  exit 1
fi

# Refuse to start when something else already listens on the port.
if ss -tln 2>/dev/null | awk '{print $4}' | grep -qE "[:.]${PORT}$"; then
  echo "ERROR: port $PORT is already in use. Pick another with PORT=<n>." >&2
  exit 1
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

if [[ "$KV_CACHE" == "1" ]]; then
  ARGS+=(--kv-disk-dir /var/cache/ds4-kv --kv-disk-space-mb "$KV_MB")
fi

echo "Starting $CONTAINER"
echo "  model : $MODEL_FILE"
echo "  ctx   : $CTX"
echo "  port  : 127.0.0.1:$PORT"
echo "  kv    : $([[ "$KV_CACHE" == "1" ]] && echo "disk cache at $KV_DIR (${KV_MB} MB)" || echo "off")"
echo
podman "${ARGS[@]}"

echo "Container started. Follow the load with:"
echo "  podman logs -f $CONTAINER"
echo "Wait for the server to listen, then run scripts/verify-ds4.sh"