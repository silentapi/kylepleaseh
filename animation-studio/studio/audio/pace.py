"""Narration pacing (D-020): trim pauses using word timings, then speed up, keeping word timings exact.

TikTok-style narration is dense: the reference narrators speak ~4.5 words/s between pauses and
leave almost no air between lines. These are post-processes on already-synthesized (paid) audio,
so changing the pacing never needs a new TTS call.

Words are (text, start_sample, end_sample) at 48 kHz, as stored in the TTS cache metadata.
"""
from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from studio.common.timeline import SAMPLE_RATE
from studio.common.tools import tool_path

Word = tuple[str, int, int]


def read_mono(path: str | Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        assert wf.getframerate() == SAMPLE_RATE and wf.getnchannels() == 1 and wf.getsampwidth() == 2
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype(np.float32) / 32768.0


def write_mono(path: str | Path, x: np.ndarray) -> None:
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _quiet(x: np.ndarray, a: int, b: int, peak: float, rel_db: float) -> bool:
    if b <= a:
        return True
    rms = float(np.sqrt(np.mean(x[a:b] ** 2)) + 1e-12)
    return 20 * np.log10(rms / (peak + 1e-12)) < rel_db


def silent_runs(x: np.ndarray, rel_db: float = -35.0, hop_s: float = 0.005, win_s: float = 0.02) -> list[tuple[int, int]]:
    """Sample ranges whose short-term RMS stays rel_db below the clip peak (pauses, lead/tail air)."""
    hop, win = int(hop_s * SAMPLE_RATE), int(win_s * SAMPLE_RATE)
    peak = float(np.max(np.abs(x)) or 1.0)
    thr = peak * 10 ** (rel_db / 20)
    n = max(1, (len(x) - win) // hop + 1)
    quiet = np.array([np.sqrt(np.mean(x[i * hop:i * hop + win] ** 2)) < thr for i in range(n)])
    runs, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            runs.append((i * hop + (win // 2 if i else 0), min(len(x), (j - 1) * hop + win // 2 if j < n else len(x))))
            i = j
        else:
            i += 1
    return runs


def tighten(x: np.ndarray, words: list[Word], max_gap_s: float = 0.10, lead_s: float = 0.02, tail_s: float = 0.06,
            rel_db: float = -35.0, fade_s: float = 0.005) -> tuple[np.ndarray, list[Word]]:
    """Shorten every pause longer than max_gap_s (found in the audio itself: TTS alignment often files a
    pause under the punctuation mark) and trim lead/tail air. Word timings are remapped through the cuts."""
    mg, fade = int(max_gap_s * SAMPLE_RATE), int(fade_s * SAMPLE_RATE)
    cuts = []  # removed ranges
    for a, b in silent_runs(x, rel_db):
        if a == 0:
            cuts.append((0, max(0, b - int(lead_s * SAMPLE_RATE))))
        elif b >= len(x):
            cuts.append((min(len(x), a + int(tail_s * SAMPLE_RATE)), len(x)))
        elif b - a > mg:
            cuts.append((a + mg // 2, b - (mg - mg // 2)))
    cuts = [(a, b) for a, b in cuts if b > a]
    keep, cur = [], 0
    for a, b in cuts:
        if a > cur:
            keep.append((cur, a))
        cur = b
    if cur < len(x):
        keep.append((cur, len(x)))
    out, maps, pos = [], [], 0
    for a, b in keep:
        seg = x[a:b].copy()
        if fade and len(seg) > 2 * fade:
            ramp = np.linspace(0, 1, fade, dtype=np.float32)
            if a > 0:
                seg[:fade] *= ramp
            if b < len(x):
                seg[-fade:] *= ramp[::-1]
        out.append(seg)
        maps.append((a, b, pos))
        pos += b - a
    y = np.concatenate(out) if out else x[:0].copy()

    def m(t: int) -> int:
        for a, b, p in maps:
            if a <= t <= b:
                return p + (t - a)
        for a, b, p in maps:  # inside a removed range: snap to the next kept sample
            if t < a:
                return p
        return pos
    return y, [(w, m(s), max(m(s), m(e))) for w, s, e in words]


def speed(x: np.ndarray, words: list[Word], rate: float, keep_pitch: bool) -> tuple[np.ndarray, list[Word]]:
    """Speed up by `rate`. keep_pitch=False: resample (speed and pitch rise together, CapCut 'pitch' off);
    keep_pitch=True: FFmpeg atempo (pitch preserved). Word timings are divided by rate."""
    if abs(rate - 1.0) < 1e-9:
        return x.copy(), list(words)
    if not 0.5 <= rate <= 2.0:
        raise ValueError(f"rate out of range: {rate}")
    af = f"atempo={rate:.6f}" if keep_pitch else f"asetrate={SAMPLE_RATE * rate:.6f},aresample={SAMPLE_RATE}:resampler=soxr"
    with tempfile.TemporaryDirectory() as td:
        src, dst = Path(td) / "in.wav", Path(td) / "out.wav"
        write_mono(src, x)
        subprocess.run([str(tool_path("ffmpeg")), "-nostdin", "-v", "error", "-y", "-i", str(src), "-af", af,
                        "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dst)], check=True)
        y = read_mono(dst)
    n = len(y)
    return y, [(w, min(n, round(s / rate)), min(n, round(e / rate))) for w, s, e in words]


def words_per_second(words: list[Word]) -> float:
    if len(words) < 2:
        return 0.0
    return len(words) / ((words[-1][2] - words[0][1]) / SAMPLE_RATE)
