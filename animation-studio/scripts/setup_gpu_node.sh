#!/usr/bin/env bash
# Set up a GPU render node (D-040): WSL2 Ubuntu on a Windows PC with an NVIDIA card, or any Linux box with one.
# Run inside the repo checkout:  bash animation-studio/scripts/setup_gpu_node.sh
# Then test:                     bash animation-studio/scripts/gpu_test.sh
set -euo pipefail
cd "$(dirname "$0")/.."
DEPS="${STUDIO_DEPS:-$HOME/studio-deps}"
mkdir -p "$DEPS"
echo "== GPU"; nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv || { echo "nvidia-smi failed: update the Windows NVIDIA driver (WSL uses it)"; exit 1; }
echo "== system packages (Blender needs these even headless)"
sudo apt-get update -qq
sudo apt-get install -y -qq python3 python3-venv python3-pip ffmpeg xz-utils curl bc libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 >/dev/null
if [ ! -x "$DEPS/blender-4.5.17-linux-x64/blender" ]; then
  echo "== Blender 4.5.17 (free download from blender.org)"
  curl -L -o "$DEPS/blender.tar.xz" https://download.blender.org/release/Blender4.5/blender-4.5.17-linux-x64.tar.xz
  tar -xf "$DEPS/blender.tar.xz" -C "$DEPS"
fi
if [ ! -x "$DEPS/venv/bin/python" ]; then
  echo "== Python environment"
  python3 -m venv "$DEPS/venv"
fi
"$DEPS/venv/bin/pip" install -q -e .
cat > "$DEPS/node.env" <<ENV
export STUDIO_DEPS="$DEPS"
export PATH="$DEPS/venv/bin:\$PATH"
export STUDIO_CYCLES_DEVICE="\${STUDIO_CYCLES_DEVICE:-OPTIX}"
ENV
echo "== done. Next: bash scripts/gpu_test.sh"
