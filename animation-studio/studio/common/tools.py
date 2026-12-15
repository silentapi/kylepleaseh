"""Pinned external tool locations and version capture.

Paths come from environment variables (set by scripts/env.sh), falling back to
the pinned install prefix. Nothing here silently substitutes another tool:
a missing tool raises ToolMissing.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

DEPS = Path(os.environ.get("STUDIO_DEPS", "/opt/studio-deps"))
PINS = {
    "blender": ("STUDIO_BLENDER", DEPS / "blender-4.5.17-linux-x64" / "blender", "4.5.17"),
    "rhubarb": ("STUDIO_RHUBARB", DEPS / "Rhubarb-Lip-Sync-1.14.0-Linux" / "rhubarb", "1.14.0"),
    "ffmpeg": ("STUDIO_FFMPEG", Path(shutil.which("ffmpeg") or "/usr/bin/ffmpeg"), "6.1.1"),
    "ffprobe": ("STUDIO_FFPROBE", Path(shutil.which("ffprobe") or "/usr/bin/ffprobe"), "6.1.1"),
}
STUDIO_ROOT = Path(__file__).resolve().parents[2]


class ToolMissing(RuntimeError):
    pass


def tool_path(name: str) -> Path:
    env, default, _ = PINS[name]
    p = Path(os.environ.get(env, str(default)))
    if not p.exists() or not os.access(p, os.X_OK):
        raise ToolMissing(f"{name} not found at {p} (set {env} or run scripts/setup_native.sh)")
    return p


@lru_cache(maxsize=None)
def tool_version(name: str) -> str:
    p = tool_path(name)
    if name == "blender":
        args = [str(p), "--factory-startup", "-b", "--version"]
    elif name == "rhubarb":
        args = [str(p), "--version"]
    else:
        args = [str(p), "-version"]
    out = subprocess.run(args, capture_output=True, text=True, timeout=120).stdout
    for line in out.splitlines():
        line = line.strip()
        if line:
            return line
    raise ToolMissing(f"could not read {name} version")


def tool_versions() -> dict[str, str]:
    return {name: tool_version(name) for name in PINS}
