"""Procedural, original audio assets (deterministic from name + seed). License: studio-original.

Everything here is synthesized from scratch with numpy, so provenance is unambiguous.
Generators return float32 mono arrays at 48 kHz in [-1, 1].
"""
from __future__ import annotations

import numpy as np

SR = 48_000
GENERATOR_VERSION = "1.0.0"


def _t(sec: float) -> np.ndarray:
    return np.arange(int(sec * SR), dtype=np.float32) / SR


def _rng(name: str, seed: int) -> np.random.Generator:
    import hashlib
    h = int.from_bytes(hashlib.sha256(f"{name}:{seed}".encode()).digest()[:8], "little")
    return np.random.default_rng(h)


def _lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    """One-pole lowpass (cheap, stable)."""
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def _lowpass_fast(x: np.ndarray, cutoff: float) -> np.ndarray:
    # FFT brickwall-ish with smooth rolloff; fine for beds and noise shaping
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, n=len(x)).astype(np.float32)


def _bandpass_fast(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (lo / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / hi) ** 4))
    return np.fft.irfft(X, n=len(x)).astype(np.float32)


def _norm(x: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return (x / m * peak).astype(np.float32)


def _adsr(n: int, a: float, d: float, s: float, r: float) -> np.ndarray:
    A, D, R = int(a * SR), int(d * SR), int(r * SR)
    S = max(n - A - D - R, 0)
    env = np.concatenate([np.linspace(0, 1, A, endpoint=False), np.linspace(1, s, D, endpoint=False),
                          np.full(S, s), np.linspace(s, 0, R)])
    return np.pad(env, (0, max(0, n - len(env))))[:n].astype(np.float32)


# ------------------------------------------------------------------------------- SFX
def fart(variant: str = "classic", seed: int = 0) -> np.ndarray:
    """Buzzy lip-reed style tone: pulse train with wobbling pitch, breathy noise, shaped body."""
    rng = _rng("fart" + variant, seed)
    spec = {"classic": (0.9, 85, 0.25, 9), "squeak": (0.45, 260, 0.18, 22), "rumble": (1.6, 55, 0.35, 5),
            "trumpet": (1.1, 140, 0.12, 6), "stutter": (1.2, 95, 0.3, 14), "tiny": (0.22, 330, 0.1, 30)}
    dur, f0, wob, wrate = spec[variant]
    dur *= rng.uniform(0.85, 1.15)
    t = _t(dur)
    drift = np.cumsum(rng.normal(0, 1, len(t))).astype(np.float32)
    drift = _lowpass_fast(drift - drift.mean(), 6.0)
    drift /= (np.max(np.abs(drift)) or 1)
    pitch = f0 * (1 + wob * np.sin(2 * np.pi * wrate * t + rng.uniform(0, 6)) * 0.4 + 0.25 * drift)
    if variant == "trumpet":
        pitch *= np.linspace(1.0, 1.35, len(t))
    if variant == "squeak":
        pitch *= np.linspace(1.15, 0.8, len(t))
    phase = 2 * np.pi * np.cumsum(pitch) / SR
    duty = 0.18 + 0.1 * np.sin(2 * np.pi * 3 * t)
    pulse = ((np.mod(phase, 2 * np.pi) / (2 * np.pi)) < duty).astype(np.float32) * 2 - 1
    pulse -= pulse.mean()
    # keep the raspy harmonics (phone speakers reproduce little below ~250 Hz)
    buzz = _bandpass_fast(pulse, 110, 2600 if f0 < 200 else 4000)
    buzz += 0.8 * _bandpass_fast(pulse, 500, 2400)  # rasp emphasis
    noise = _bandpass_fast(rng.normal(0, 1, len(t)).astype(np.float32), 400, 3500) * 0.45
    env = _adsr(len(t), 0.015, 0.08, 0.75, min(0.25, dur * 0.4))
    if variant == "stutter":
        gate = (np.sin(2 * np.pi * 11 * t) > -0.2).astype(np.float32)
        env *= _lowpass_fast(gate, 80)
    flutter = 1 + 0.35 * np.sin(2 * np.pi * rng.uniform(25, 40) * t)
    return _norm((buzz * 0.8 + noise) * env * flutter, 0.85)


def chime(seed: int = 0, base: float = 880.0) -> np.ndarray:
    """Short two-note 'counter tick' bell (deadpan bureaucratic ding)."""
    t = _t(0.9)
    out = np.zeros_like(t)
    for k, (f, delay) in enumerate(((base, 0.0), (base * 1.5, 0.11))):
        tt = np.clip(t - delay, 0, None)
        on = (t >= delay).astype(np.float32)
        tone = sum(np.sin(2 * np.pi * f * h * tt) * (0.6 ** i) for i, h in enumerate((1, 2.01, 3.03)))
        out += tone * np.exp(-tt * 6) * on
    return _norm(out, 0.7)


def footstep(seed: int = 0, surface: str = "wood") -> np.ndarray:
    rng = _rng("step" + surface, seed)
    t = _t(0.16)
    n = rng.normal(0, 1, len(t)).astype(np.float32)
    body = _bandpass_fast(n, 80, 900 if surface == "wood" else 2500) * np.exp(-t * 40)
    thud = np.sin(2 * np.pi * rng.uniform(70, 110) * t) * np.exp(-t * 30)
    return _norm(body + 0.6 * thud, 0.6)


def whoosh(seed: int = 0, dur: float = 0.6) -> np.ndarray:
    rng = _rng("whoosh", seed)
    t = _t(dur)
    n = rng.normal(0, 1, len(t)).astype(np.float32)
    env = np.sin(np.pi * t / dur) ** 2
    return _norm(_bandpass_fast(n, 300, 2500) * env, 0.5)


def gasp(seed: int = 0) -> np.ndarray:
    """Crowd/character inhale (non-verbal): band-limited rising noise."""
    rng = _rng("gasp", seed)
    t = _t(0.5)
    n = rng.normal(0, 1, len(t)).astype(np.float32)
    env = np.concatenate([np.linspace(0, 1, len(t) // 3), np.exp(-np.linspace(0, 5, len(t) - len(t) // 3))])
    return _norm(_bandpass_fast(n, 900, 5000) * env.astype(np.float32), 0.5)


def record_scratch(seed: int = 0) -> np.ndarray:
    rng = _rng("scratch", seed)
    t = _t(0.45)
    f = 2400 * np.exp(-t * 6) + 200
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (rng.normal(0, 1, len(t)) * 0.5 + 0.5)
    return _norm(_bandpass_fast(s.astype(np.float32), 300, 6000) * np.exp(-t * 3), 0.6)


# ------------------------------------------------------------------------------- beds
def room_tone(dur: float, seed: int = 0) -> np.ndarray:
    rng = _rng("room", seed)
    n = rng.normal(0, 1, int(dur * SR)).astype(np.float32)
    hum = 0.15 * np.sin(2 * np.pi * 60 * _t(dur))
    return _norm(_lowpass_fast(n, 400) + hum, 0.08)


def street_ambience(dur: float, seed: int = 0) -> np.ndarray:
    rng = _rng("street", seed)
    t = _t(dur)
    wind = _lowpass_fast(rng.normal(0, 1, len(t)).astype(np.float32), 300) * (1 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    birds = np.zeros_like(t)
    k = rng.uniform(0.5, 2.0)
    while k < dur - 0.4:
        i0 = int(k * SR)
        bt = _t(0.18)
        f = rng.uniform(2800, 4200) * (1 + 0.3 * np.sin(2 * np.pi * 14 * bt))
        chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * bt / 0.18) ** 2
        birds[i0:i0 + len(bt)] += chirp[: len(birds) - i0] * rng.uniform(0.1, 0.3)
        k += rng.uniform(0.6, 3.5)
    return _norm(_norm(wind, 1) * 0.7 + birds, 0.12)


# ------------------------------------------------------------------------------- music
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def _freq(name: str) -> float:
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[n] + 12 * (o + 1) - 69) / 12)


def _piano(f: float, dur: float) -> np.ndarray:
    t = _t(dur)
    tone = sum(np.sin(2 * np.pi * f * h * t + h) * (0.55 ** i) * np.exp(-t * (2.5 + i * 1.5))
               for i, h in enumerate((1, 2, 3, 4.01)))
    return (tone * np.minimum(t / 0.004, 1)).astype(np.float32)


def _pad(freqs: list[float], dur: float) -> np.ndarray:
    t = _t(dur)
    s = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.003 * t) for f in freqs)
    env = np.minimum(t / 0.8, 1) * np.minimum((dur - t) / 0.8, 1)
    return (s * env / len(freqs)).astype(np.float32)


def solemn_theme(dur: float, seed: int = 0, bpm: float = 72) -> np.ndarray:
    """Serious 'documentary' cue for deadpan narration: minor chords, slow piano arpeggio."""
    rng = _rng("theme", seed)
    progression = [["A2", "C3", "E3"], ["F2", "A2", "C3"], ["C3", "E3", "G3"], ["G2", "B2", "D3"]]
    beat = 60.0 / bpm
    bar = 4 * beat
    out = np.zeros(int(dur * SR) + SR * 3, dtype=np.float32)
    k = 0
    pos = 0.0
    while pos < dur:
        chord = progression[k % len(progression)]
        freqs = [_freq(n) for n in chord]
        pad = _pad([f for f in freqs] + [freqs[0] / 2], bar + 0.8) * 0.35
        i0 = int(pos * SR)
        out[i0:i0 + len(pad)] += pad[: len(out) - i0]
        arp = [freqs[0] * 2, freqs[1] * 2, freqs[2] * 2, freqs[1] * 2]
        for b in range(4):
            note = _piano(arp[b] * (1 if rng.random() > 0.15 else 2), 2.2) * (0.5 if b else 0.65)
            j = int((pos + b * beat) * SR)
            out[j:j + len(note)] += note[: len(out) - j]
        pos += bar
        k += 1
    out = out[: int(dur * SR)]
    fade = int(min(2.0, dur / 4) * SR)
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    return _norm(out, 0.6)


GENERATORS = {"fart": fart, "chime": chime, "footstep": footstep, "whoosh": whoosh, "gasp": gasp,
              "record_scratch": record_scratch, "room_tone": room_tone, "street_ambience": street_ambience,
              "solemn_theme": solemn_theme}
