#!/usr/bin/env bash
# Pull the ds4 ROCm toolbox image and create the distrobox toolbox.
#
# This reproduces playbook Step 1 ("Creating the Toolbox") without the
# ai-toolbox-cockpit menu. The image and the distrobox flags are the ones
# ai-toolbox-cockpit builds for the strix-halo-ds4-rocm-10-0 entry with the
# amd-rocm runtime profile.
#
# The toolbox is for interactive use (running ds4 --help, ds4 CLI).
# scripts/start-ds4.sh runs the server straight from the same image.
#
# Usage: scripts/create-toolbox.sh

set -euo pipefail

IMAGE="${IMAGE:-docker.io/kyuz0/strix-halo-ds4-toolbox:rocm-10.0}"
TOOLBOX="${TOOLBOX:-ds4-rocm-10.0}"

# amd-rocm runtime profile, with podman's keep-groups substitution applied.
# /dev/infiniband is absent on this host, so no RDMA flags are added.
ENGINE_ARGS="--device /dev/dri --device /dev/kfd --group-add keep-groups --security-opt seccomp=unconfined"

echo "Image   : $IMAGE"
echo "Toolbox : $TOOLBOX"
echo

echo "==> Pulling image"
podman pull "$IMAGE"

if distrobox list --no-color 2>/dev/null | awk '{print $2}' | grep -qx "$TOOLBOX"; then
  echo "==> Toolbox $TOOLBOX already exists, skipping create"
else
  echo "==> Creating toolbox"
  distrobox create --name "$TOOLBOX" --image "$IMAGE" --additional-flags "$ENGINE_ARGS"
fi

echo
echo "==> Checking ds4-server inside the toolbox"
distrobox enter "$TOOLBOX" -- ds4-server --help 2>&1 | head -20

echo
echo "OK: toolbox $TOOLBOX is ready."