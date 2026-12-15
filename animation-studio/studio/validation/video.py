"""Video encode + validation via FFmpeg/FFprobe. Success is never judged by exit code alone."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from studio.common.tools import tool_path


def encode_sequence(frames_dir: str, pattern: str, fps: int, out: str, audio: str | None = None,
                    start_number: int = 1, crf: int = 18) -> list[str]:
    """PNG sequence (+ optional WAV) -> H.264 yuv420p CFR, AAC 48 kHz, faststart."""
    ff_pattern = re.sub(r"\{frame:0(\d+)d\}", r"%0\1d", pattern)
    cmd = [str(tool_path("ffmpeg")), "-v", "error", "-y", "-framerate", str(fps), "-start_number", str(start_number),
           "-i", str(Path(frames_dir) / ff_pattern)]
    if audio:
        cmd += ["-i", audio]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(fps),
            "-fps_mode", "cfr", "-movflags", "+faststart"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]
    cmd += [out]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return cmd


def probe(path: str) -> dict:
    cp = subprocess.run([str(tool_path("ffprobe")), "-v", "error", "-show_streams", "-show_format", "-count_frames",
                         "-of", "json", path], capture_output=True, text=True, check=True)
    return json.loads(cp.stdout)


def full_decode(path: str) -> tuple[bool, str]:
    cp = subprocess.run([str(tool_path("ffmpeg")), "-v", "error", "-i", path, "-f", "null", "-"],
                        capture_output=True, text=True)
    return cp.returncode == 0 and not cp.stderr.strip(), cp.stderr.strip()


def black_segments(path: str, min_d: float = 0.1) -> list[dict]:
    cp = subprocess.run([str(tool_path("ffmpeg")), "-v", "info", "-i", path, "-vf",
                         f"blackdetect=d={min_d}:pix_th=0.10", "-an", "-f", "null", "-"],
                        capture_output=True, text=True)
    segs = []
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", cp.stderr):
        segs.append({"start": float(m[1]), "end": float(m[2]), "duration": float(m[3])})
    return segs


def validate_video(path: str, width: int, height: int, fps: int, expected_frames: int,
                   expect_audio: bool = False, allow_black: bool = False) -> dict:
    errors, warnings = [], []
    info = probe(path)
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if len(v) != 1:
        errors.append(f"expected 1 video stream, got {len(v)}")
    else:
        vs = v[0]
        if (vs["width"], vs["height"]) != (width, height):
            errors.append(f"dimensions {vs['width']}x{vs['height']} != {width}x{height}")
        if vs.get("codec_name") != "h264":
            errors.append(f"codec {vs.get('codec_name')}")
        if vs.get("pix_fmt") != "yuv420p":
            errors.append(f"pix_fmt {vs.get('pix_fmt')}")
        if vs.get("r_frame_rate") != f"{fps}/1" or vs.get("avg_frame_rate") != f"{fps}/1":
            errors.append(f"frame rate r={vs.get('r_frame_rate')} avg={vs.get('avg_frame_rate')}")
        n = int(vs.get("nb_read_frames", -1))
        if n != expected_frames:
            errors.append(f"frame count {n} != {expected_frames}")
    if expect_audio:
        if len(a) != 1:
            errors.append(f"expected 1 audio stream, got {len(a)}")
        elif a[0].get("codec_name") != "aac" or a[0].get("sample_rate") != "48000":
            errors.append(f"audio {a[0].get('codec_name')} {a[0].get('sample_rate')}")
    duration = float(info["format"].get("duration", 0))
    if abs(duration - expected_frames / fps) > 1.0 / fps + 1e-6:
        errors.append(f"duration {duration:.4f}s != {expected_frames / fps:.4f}s (±1 frame)")
    ok, err = full_decode(path)
    if not ok:
        errors.append(f"full decode failed: {err[:500]}")
    blacks = black_segments(path)
    if blacks and not allow_black:
        errors.append(f"unexpected black segments: {blacks}")
    with open(path, "rb") as f:
        head = f.read(64 * 1024)
    moov, mdat = head.find(b"moov"), head.find(b"mdat")
    if not (moov != -1 and (mdat == -1 or moov < mdat)):
        warnings.append("moov atom not at start (faststart?)")
    return {"status": "ok" if not errors else "failed", "errors": errors, "warnings": warnings,
            "duration_s": duration, "black_segments": blacks, "probe": info}
