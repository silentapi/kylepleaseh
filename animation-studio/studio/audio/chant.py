"""Crowd chant built from local (free) Kokoro voices: every voice says one word, and the words are
placed on a beat grid so the crowd chants in time ("HUSS! HUSS! HUSS!").

Per voice: one cached TTS clip of the word, trimmed to its voiced part, given a small seeded
pitch/speed shift (resampling) and a timing/level spread. A synthesized crowd_huss layer adds
breath. Deterministic for a given (word, reps, seed, voices) once the TTS clips are cached.
"""
from __future__ import annotations

import numpy as np

from studio.audio import synth
from studio.audio.mix import read_wav
from studio.audio.tts import VoiceRequest, synthesize

CHANT_VERSION = "1.5.0"
CROWD_VOICES = ("am_eric", "am_fenrir", "am_adam", "am_michael", "am_puck", "af_bella", "af_sky", "af_heart", "af_nicole")
SR = synth.SR


def _trim(a: np.ndarray, thresh: float = 0.003, pad: float = 0.03) -> np.ndarray:
    """Drop leading/trailing silence but keep the quiet breathy 'h' onset and sibilant tail."""
    idx = np.nonzero(np.abs(a) > thresh * (np.max(np.abs(a)) or 1))[0]
    if not len(idx):
        return a
    p = int(pad * SR)
    return a[max(0, idx[0] - p): idx[-1] + 1 + p]


def _resample(a: np.ndarray, factor: float) -> np.ndarray:
    """factor > 1 = faster and higher (chipmunk-ish), linear interpolation."""
    n = int(len(a) / factor)
    return np.interp(np.arange(n) * factor, np.arange(len(a)), a).astype(np.float32)


def word_clips(word: str, voice: str, n: int = 4) -> list[np.ndarray]:
    """Say the word n times as one phrase (natural, recognizable prosody), cut at TTS word timings."""
    r = synthesize(VoiceRequest("kokoro", voice, " ".join([word] * n), "hexgrad/Kokoro-82M@kokoro-0.9.4",
                                (("speed", 1.05),)))
    a = read_wav(r["wav"])
    ws = [w for w in r["words"] if any(c.isalpha() for c in w["text"])]
    out = []
    for i, w in enumerate(ws):
        s0 = max(0, w["start_sample"] - int(0.04 * SR))
        e0 = ws[i + 1]["start_sample"] - int(0.02 * SR) if i + 1 < len(ws) else min(len(a), w["end_sample"] + int(0.15 * SR))
        seg = a[s0:max(e0, s0 + 1)].copy()
        f = min(len(seg) // 4, int(0.02 * SR))
        if f:
            seg[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
        out.append(seg)
    return out


def chant(word: str = "Huss!", reps: int = 3, seed: int = 0, beat: float = 0.42,
          voices: tuple[str, ...] = CROWD_VOICES) -> np.ndarray:
    rng = np.random.default_rng(seed * 7919 + reps)
    out = np.zeros(int((reps * beat + 1.0) * SR), dtype=np.float32)
    for v in voices:
        clips = word_clips(word, v)
        for i in range(reps):
            x = _resample(clips[min(i, len(clips) - 2) if i < reps - 1 else -1], rng.uniform(0.97, 1.04))
            at = 0.03 + i * beat + rng.uniform(-0.008, 0.008)
            synth._place(out, x, at, rng.uniform(0.5, 1.0) * (1.15 if i == reps - 1 else 1.0))
    breath = synth.crowd_huss(reps, seed)
    # crowd_huss runs at 0.28 s; stretch onto the chant grid by placing per-beat slices
    sl = int(0.28 * SR)
    for i in range(reps):
        synth._place(out, breath[i * sl:(i + 1) * sl], 0.03 + i * beat + 0.05, 1.6)
    return synth._norm(out, 0.9)
