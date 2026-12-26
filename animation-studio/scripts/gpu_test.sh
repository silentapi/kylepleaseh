#!/usr/bin/env bash
# Time one EP2 frame at the production setting (720p, 6 samples) on the GPU, then the same frame on the CPU.
set -euo pipefail
cd "$(dirname "$0")/.."
source "${STUDIO_DEPS:-$HOME/studio-deps}/node.env"
cd productions/monster-town/tools
for dev in OPTIX CPU; do
  if [ "$dev" = CPU ]; then unset STUDIO_CYCLES_DEVICE; else export STUDIO_CYCLES_DEVICE=$dev; fi
  t0=$(date +%s.%N)
  python kit.py ep2_taker still s04 --at=0.5 --w=720 --spp=6 --sub=gputest_$dev | tail -1
  echo "$dev: $(echo "$(date +%s.%N) - $t0" | bc) s for one frame (includes about 5-10 s of Blender start-up and scene build)"
done
echo "Frames: productions/monster-town/previews/ep2_taker/gputest_OPTIX and gputest_CPU"
