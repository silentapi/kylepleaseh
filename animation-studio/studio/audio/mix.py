"""Stem assembly and mixing on the canonical sample timeline.

Clips are placed at exact integer sample offsets with numpy (no FFmpeg adelay rounding).
Stems: narration, dialogue, sfx, ambience, music, each written as 48 kHz mono float WAV and
kept. Music is ducked under speech with a smoothed side-chain envelope. The master is
loudness-normalized with FFmpeg loudnorm in two passes (measure, then linear apply) and
measured again afterwards; the report records the actual values.
"""
from __future__ import annotations

import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

from studio.common.io import atomic_write_json, sha256_file
from studio.common.timeline import SAMPLE_RATE
from studio.common.tools import tool_path

STEMS = ("narration", "dialogue", "sfx", "ambience", "music")


def read_wav(path: str | Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        if wf.getframerate() != SAMPLE_RATE:
            raise ValueError(f"{path}: expected 48 kHz, got {wf.getframerate()}")
        n, ch, sw = wf.getnframes(), wf.getnchannels(), wf.getsampwidth()
        raw = wf.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 4:
        a = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"unsupported sample width {sw}")
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a


def write_wav(path: str | Path, a: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    a = np.clip(a, -1.0, 1.0)
    pcm = (a * 32767.0).astype("<i2")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + ".tmp")
    with wave.open(str(tmp), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    tmp.replace(path)


def db(x: float) -> float:
    return 10 ** (x / 20)


def place(stem: np.ndarray, clip: np.ndarray, at: int, gain_db: float = 0.0, fade_in: int = 0, fade_out: int = 0) -> None:
    if at < 0:
        raise ValueError("negative clip offset")
    c = clip * db(gain_db)
    if fade_in:
        c[:fade_in] *= np.linspace(0, 1, min(fade_in, len(c)), dtype=np.float32)
    if fade_out:
        k = min(fade_out, len(c))
        c[-k:] *= np.linspace(1, 0, k, dtype=np.float32)
    end = min(len(stem), at + len(c))
    stem[at:end] += c[: end - at]


def envelope(sig: np.ndarray, attack_ms: float = 15, release_ms: float = 250) -> np.ndarray:
    """Peak follower (one-pole attack/release) on |sig|."""
    a = np.exp(-1.0 / (SAMPLE_RATE * attack_ms / 1000))
    r = np.exp(-1.0 / (SAMPLE_RATE * release_ms / 1000))
    x = np.abs(sig)
    # decimate for speed: envelope at 1 kHz then upsample
    hop = 48
    xs = x[: len(x) // hop * hop].reshape(-1, hop).max(axis=1) if len(x) >= hop else x
    ah, rh = a ** hop, r ** hop
    env = np.zeros_like(xs)
    e = 0.0
    for i, v in enumerate(xs):
        e = ah * e + (1 - ah) * v if v > e else rh * e + (1 - rh) * v
        env[i] = e
    out = np.repeat(env, hop)
    return np.pad(out, (0, max(0, len(sig) - len(out))), mode="edge")[: len(sig)]


def duck(music: np.ndarray, speech: np.ndarray, depth_db: float = -12.0, threshold: float = 0.02) -> np.ndarray:
    env = envelope(speech)
    amt = np.clip(env / threshold, 0, 1)
    gain = 1.0 - (1.0 - db(depth_db)) * amt
    return music * gain.astype(np.float32)


def loudness(path: str | Path) -> dict:
    cp = subprocess.run([str(tool_path("ffmpeg")), "-hide_banner", "-nostats", "-i", str(path), "-af",
                         "loudnorm=I=-16:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", cp.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm measurement failed: " + cp.stderr[-1000:])
    return json.loads(m.group(0))


def normalize_master(src: Path, dst: Path, target_i: float = -16.0, target_tp: float = -1.0) -> dict:
    meas = loudness(src)
    af = (f"loudnorm=I={target_i}:TP={target_tp}:LRA=11:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
          f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:"
          f"linear=true:print_format=json")
    tmp = dst.with_suffix(".tmp.wav")
    subprocess.run([str(tool_path("ffmpeg")), "-v", "error", "-y", "-i", str(src), "-af", af + ",aresample=48000",
                    "-ar", "48000", "-c:a", "pcm_s16le", str(tmp)], check=True)
    tmp.replace(dst)
    after = loudness(dst)
    return {"before": meas, "after": {k: after[k] for k in ("input_i", "input_tp", "input_lra")}}


def mix(n_samples: int, clips: list[dict], out_dir: Path, music_duck_db: float = -12.0) -> dict:
    """clips: [{stem, path, at_sample, gain_db?, fade_in?, fade_out?, loop?}] -> stems + master + report."""
    stems = {s: np.zeros(n_samples, dtype=np.float32) for s in STEMS}
    for c in clips:
        if c["stem"] not in stems:
            raise ValueError(f"unknown stem {c['stem']}")
        a = read_wav(c["path"])
        if c.get("loop"):
            reps = int(np.ceil((n_samples - c["at_sample"]) / max(len(a), 1)))
            a = np.tile(a, max(reps, 1))
        place(stems[c["stem"]], a, c["at_sample"], c.get("gain_db", 0.0), c.get("fade_in", 0), c.get("fade_out", 0))
    speech = stems["narration"] + stems["dialogue"]
    stems["music"] = duck(stems["music"], speech, music_duck_db)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for s, a in stems.items():
        p = out_dir / f"stem_{s}.wav"
        write_wav(p, a)
        paths[s] = str(p)
    master = sum(stems.values())
    peak = float(np.max(np.abs(master))) if n_samples else 0.0
    if peak > 0.98:  # pre-normalization headroom: scale down rather than clip
        master = master * (0.98 / peak)
    pre = out_dir / "master_prenorm.wav"
    write_wav(pre, master)
    final = out_dir / "master.wav"
    ln = normalize_master(pre, final)
    report = {"samples": n_samples, "stems": paths, "master": str(final), "pre_norm_peak": peak,
              "loudness": ln, "master_sha256": sha256_file(final),
              "speech_active_ratio": float((envelope(speech) > 0.02).mean()) if n_samples else 0.0}
    atomic_write_json(out_dir / "mix_report.json", report)
    return report
