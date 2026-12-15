"""Rhubarb Lip Sync 1.14.0 -> mouth cells per frame.

Mouth shapes A-H and X follow Rhubarb's documented definitions (README.adoc, verified in the
M0 audit); the face atlas cells use the same letters, so the mapping is identity.
Cues are converted to the canonical integer timeline: a clip placed at global start frame F0
starts at sample F0*spf; a cue starting at t seconds covers frames from
floor((F0*spf + round(t*48000)) / spf). Silence and gaps are X (rest). Cues are clamped
to the clip duration and never drive any actor except the line's speaker.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from studio.common.io import atomic_write_json, hash_obj, read_json, sha256_file
from studio.common.timeline import sample_to_frame_floor, samples_per_frame, seconds_to_sample
from studio.common.tools import STUDIO_ROOT, tool_path, tool_version

SHAPES = set("ABCDEFGHX")
CACHE = STUDIO_ROOT / ".cache" / "alignment"


def rhubarb_cues(wav: str, text: str) -> dict:
    key = hash_obj({"wav": sha256_file(wav), "text": text, "tool": tool_version("rhubarb"), "rec": "pocketSphinx"})
    out = CACHE / f"{key}.json"
    if out.exists():
        return read_json(out)
    with tempfile.TemporaryDirectory() as td:
        dlg = Path(td) / "dialog.txt"
        dlg.write_text(text, encoding="utf-8")
        res = Path(td) / "cues.json"
        cp = subprocess.run([str(tool_path("rhubarb")), "-q", "--machineReadable", "-r", "pocketSphinx", "-f", "json",
                             "--extendedShapes", "GHX", "-d", str(dlg), "-o", str(res), wav],
                            capture_output=True, text=True, timeout=900)
        if cp.returncode != 0:
            raise RuntimeError(f"rhubarb failed: {cp.stderr[-2000:]}")
        data = json.loads(res.read_text())
    for c in data["mouthCues"]:
        if c["value"] not in SHAPES:
            raise ValueError(f"unexpected Rhubarb shape {c['value']}")
    data["tool"] = tool_version("rhubarb")
    atomic_write_json(out, data)
    return data


def cues_to_frames(cues: list[dict], clip_start_frame: int, clip_samples: int, fps: int) -> list[tuple[int, int, str]]:
    """-> [(global_start_frame, global_end_frame, shape)] half-open, contiguous, clamped to the clip."""
    spf = samples_per_frame(fps)
    s0 = clip_start_frame * spf
    end_frame = sample_to_frame_floor(s0 + clip_samples + spf - 1, fps)  # ceil
    out: list[tuple[int, int, str]] = []
    for c in cues:
        a = min(seconds_to_sample(str(c["start"])), clip_samples)
        b = min(seconds_to_sample(str(c["end"])), clip_samples)
        fa = sample_to_frame_floor(s0 + a, fps)
        fb = sample_to_frame_floor(s0 + b, fps)
        if fb <= fa:
            continue  # shorter than a frame: dropped (the next cue takes the frame)
        if out and out[-1][1] > fa:
            fa = out[-1][1]
        if fb > fa:
            out.append((fa, min(fb, end_frame), c["value"]))
    # fill gaps with rest
    filled: list[tuple[int, int, str]] = []
    cur = clip_start_frame
    for a, b, v in out:
        if a > cur:
            filled.append((cur, a, "X"))
        filled.append((a, b, v))
        cur = b
    if cur < end_frame:
        filled.append((cur, end_frame, "X"))
    return filled
