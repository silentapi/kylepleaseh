# source scripts/env.sh — puts the pinned studio toolchain on PATH
export STUDIO_DEPS="${STUDIO_DEPS:-/opt/studio-deps}"
export PATH="$STUDIO_DEPS/venv/bin:$PATH"
