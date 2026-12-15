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


# ------------------------------------------------------------------------------- silly style (D-010)
def _formant(x: np.ndarray, formants: list[tuple[float, float, float]]) -> np.ndarray:
    """Shape a source by a spectral envelope of Gaussian peaks (freq, bandwidth, gain)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    env = sum(g * np.exp(-0.5 * ((f - fc) / bw) ** 2) for fc, bw, g in formants) + 0.02
    return np.fft.irfft(X * env, n=len(x)).astype(np.float32)


def _place(out: np.ndarray, x: np.ndarray, at: float, gain: float = 1.0) -> None:
    i0 = max(0, int(at * SR))
    if i0 >= len(out):
        return
    n = min(len(x), len(out) - i0)
    out[i0:i0 + n] += x[:n] * gain


def huss_burst(rng: np.random.Generator, accent: float = 1.0, s_gain: float = 0.55, s_lo: float = 4200) -> np.ndarray:
    """One original 'HUSS': breathy h, short voiced 'u' (back vowel), long bright 's' hiss.

    Measured targets from the owner's reference (not its audio): burst ~0.25 s, energy centroid
    ~3 kHz, very high zero-crossing rate from the sibilant tail.
    """
    h_d, u_d, s_d = 0.035, rng.uniform(0.075, 0.095), rng.uniform(0.15, 0.2) * accent
    # h: aspiration noise shaped like the following vowel
    h = _formant(rng.normal(0, 1, int(h_d * SR)).astype(np.float32), [(700, 300, 1.0), (1200, 400, 0.6)])
    h *= np.linspace(0, 1, len(h)) ** 0.5
    # u: glottal pulse train (sawtooth with falling pitch) through /u/ formants (~320, 800, 2300 Hz)
    t = _t(u_d)
    f0 = rng.uniform(165, 190) * accent ** 0.3 * np.linspace(1.05, 0.92, len(t))
    ph = np.cumsum(f0) / SR
    src = (2 * (ph - np.floor(ph)) - 1).astype(np.float32) + 0.15 * rng.normal(0, 1, len(t)).astype(np.float32)
    u = _formant(src, [(320, 70, 1.0), (800, 110, 0.55), (2300, 200, 0.12)])
    u = _norm(u, 1.0) * _adsr(len(t), 0.01, 0.02, 0.85, 0.03)
    # s: sibilant, energy 4-9 kHz, quick attack, tapering
    ts = _t(s_d)
    hs = _bandpass_fast(rng.normal(0, 1, len(ts)).astype(np.float32), s_lo, max(9000, s_lo * 1.8))
    hs = _norm(hs, 1.0) * np.minimum(ts / 0.012, 1) * np.exp(-ts * 7) ** 0.6
    out = np.zeros(int((h_d + u_d + s_d + 0.02) * SR), dtype=np.float32)
    _place(out, _norm(h, 1.0), 0.0, 0.35)
    _place(out, u, h_d - 0.005, 0.9)
    _place(out, hs.astype(np.float32), h_d + u_d - 0.02, s_gain)
    return out * accent


def huss(reps: int = 3, seed: int = 0, gap: float = 0.28) -> np.ndarray:
    """'HUSS huss huss' chant burst: `reps` hits ~3.7/s, the first accented (the comic 'HUSS!' beat)."""
    rng = _rng("huss", seed * 101 + reps)
    out = np.zeros(int((reps * gap + 0.5) * SR), dtype=np.float32)
    for i in range(reps):
        acc = 1.15 if i == 0 else rng.uniform(0.85, 1.0)
        _place(out, huss_burst(rng, acc), i * gap + rng.uniform(-0.01, 0.01))
    return _norm(out, 0.9)


def crowd_huss(reps: int = 3, seed: int = 0, voices: int = 9) -> np.ndarray:
    """A crowd chanting HUSS: layered bursts with per-voice pitch/timing/level spread."""
    rng = _rng("crowd_huss", seed * 101 + reps)
    out = np.zeros(int((reps * 0.28 + 0.6) * SR), dtype=np.float32)
    for v in range(voices):
        r2 = np.random.default_rng(int(rng.integers(1 << 30)))
        for i in range(reps):
            _place(out, huss_burst(r2, r2.uniform(0.8, 1.2), 0.9), 0.02 + i * 0.28 + r2.uniform(-0.02, 0.02),
                   r2.uniform(0.4, 1.0))
    return _norm(out, 0.9)


def pop(seed: int = 0) -> np.ndarray:
    """Cartoon bubble pop: fast upward pitch blip."""
    t = _t(0.09)
    f = 400 + 2200 * (t / 0.09) ** 0.6
    return _norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45), 0.8)


def boing(seed: int = 0) -> np.ndarray:
    """Spring boing for hops: wobbling pitch rise with decay."""
    t = _t(0.5)
    f = 180 * (1 + 0.9 * (1 - np.exp(-t * 8))) * (1 + 0.12 * np.sin(2 * np.pi * 18 * t) * np.exp(-t * 3))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return _norm(x * np.exp(-t * 6), 0.7)


def sparkle(seed: int = 0) -> np.ndarray:
    """Magic glissando: rapid high bell notes up a major pentatonic scale."""
    rng = _rng("sparkle", seed)
    out = np.zeros(int(1.0 * SR), dtype=np.float32)
    scale = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]
    for i, st in enumerate(scale):
        f = 1046.5 * 2 ** (st / 12)
        tt = _t(0.5)
        bell = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.76 * tt)) * np.exp(-tt * 9)
        _place(out, bell.astype(np.float32), i * 0.035 + rng.uniform(0, 0.006), 0.6)
    return _norm(out, 0.6)


def slot_roll(seed: int = 0, dur: float = 1.2) -> np.ndarray:
    """Counter roll: accelerating clicks with rising pitch, ending on a ding."""
    out = np.zeros(int((dur + 0.8) * SR), dtype=np.float32)
    t, k = 0.0, 0
    while t < dur:
        ct = _t(0.025)
        f = 1400 + 1600 * t / dur
        _place(out, (np.sin(2 * np.pi * f * ct) * np.exp(-ct * 220)).astype(np.float32), t, 0.5)
        t += 0.09 * (1 - 0.7 * t / dur)
        k += 1
    _place(out, chime(seed, 1318.5), dur, 1.0)
    return _norm(out, 0.75)


def cheer(seed: int = 0, dur: float = 2.2) -> np.ndarray:
    """Crowd cheer: many detuned vowel 'yay' voices + applause noise bursts."""
    rng = _rng("cheer", seed)
    t = _t(dur)
    out = np.zeros(len(t), dtype=np.float32)
    for v in range(14):
        f0 = rng.uniform(180, 420)
        vib = 1 + 0.03 * np.sin(2 * np.pi * rng.uniform(4, 7) * t)
        rise = 1 + 0.25 * np.minimum(t / 0.25, 1)
        ph = np.cumsum(f0 * vib * rise) / SR
        src = (2 * (ph - np.floor(ph)) - 1).astype(np.float32)
        vowel = _formant(src, [(rng.uniform(650, 800), 120, 1.0), (rng.uniform(1700, 2100), 200, 0.5)])
        env = np.minimum(t / rng.uniform(0.05, 0.2), 1) * np.exp(-t * rng.uniform(0.6, 1.4))
        out += _norm(vowel, 1.0) * env * rng.uniform(0.3, 0.8)
    clap = np.zeros(len(t), dtype=np.float32)
    for _ in range(int(dur * 40)):
        _place(clap, (rng.normal(0, 1, 600) * np.exp(-np.arange(600) / 90)).astype(np.float32), rng.uniform(0, dur))
    out += _norm(_bandpass_fast(clap, 800, 6000), 1.0) * 0.5 * np.exp(-t * 0.5)
    return _norm(out, 0.8)


def burp(seed: int = 0) -> np.ndarray:
    """Short froggy burp: low pulse train through an 'aw' vowel, irregular amplitude."""
    rng = _rng("burp", seed)
    t = _t(rng.uniform(0.35, 0.5))
    f0 = 75 * (1 + 0.2 * np.sin(2 * np.pi * 5 * t)) * np.linspace(1.1, 0.85, len(t))
    ph = np.cumsum(f0) / SR
    src = ((ph - np.floor(ph)) < 0.2).astype(np.float32) * 2 - 1
    x = _formant(src - src.mean(), [(550, 120, 1.0), (900, 150, 0.7), (2400, 300, 0.15)])
    rough = 1 + 0.5 * _lowpass_fast(rng.normal(0, 1, len(t)).astype(np.float32), 30)
    return _norm(x * _adsr(len(t), 0.02, 0.05, 0.8, 0.12) * rough, 0.8)


def bouncy_theme(dur: float, seed: int = 0, bpm: float = 124) -> np.ndarray:
    """Upbeat, silly bed: bouncy staccato bass, marimba-ish melody in C major, claps on 2 and 4, shaker."""
    rng = _rng("bouncy", seed)
    beat = 60.0 / bpm
    n = int(dur * SR)
    out = np.zeros(n + SR * 2, dtype=np.float32)
    prog = [("C3", [0, 4, 7]), ("A2", [0, 3, 7]), ("F2", [0, 4, 7]), ("G2", [0, 4, 7])]
    mel_scale = [0, 2, 4, 7, 9, 12, 14, 16]
    pos, bar = 0.0, 0
    while pos < dur + beat:
        root, tri = prog[bar % 4]
        rf = _freq(root)
        for b in range(8):  # eighth notes
            at = pos + b * beat / 2
            if b % 2 == 0 or rng.random() < 0.35:  # bass: root/fifth, plucky
                bf = rf * (1.5 if b in (2, 6) else 1.0)
                bt = _t(beat * 0.4)
                bass = (np.sin(2 * np.pi * bf * bt) + 0.4 * np.sin(4 * np.pi * bf * bt)) * np.exp(-bt * 9)
                _place(out, bass.astype(np.float32), at, 0.55)
            if rng.random() < 0.7:  # marimba melody from chord-ish pentatonic
                st = rng.choice(mel_scale) + (tri[rng.integers(3)] if rng.random() < 0.4 else 0)
                mf = _freq("C5") * 2 ** (st / 12)
                mt = _t(0.35)
                mar = (np.sin(2 * np.pi * mf * mt) + 0.25 * np.sin(2 * np.pi * mf * 3.9 * mt)) * np.exp(-mt * 14)
                _place(out, mar.astype(np.float32), at, 0.32)
            sh = _bandpass_fast(rng.normal(0, 1, 1800).astype(np.float32), 6000, 12000) * np.exp(-np.arange(1800) / 300)
            _place(out, sh.astype(np.float32), at, 0.12 if b % 2 else 0.07)
        for b in range(4):
            kt = _t(0.18)
            kick = np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-kt * 30)) / SR) * np.exp(-kt * 18)
            _place(out, kick.astype(np.float32), pos + b * beat, 0.6)
            if b in (1, 3):
                cl = _bandpass_fast(rng.normal(0, 1, 5000).astype(np.float32), 900, 5000) * np.exp(-np.arange(5000) / 700)
                _place(out, cl.astype(np.float32), pos + b * beat, 0.35)
        pos += 4 * beat
        bar += 1
    out = out[:n]
    fade = int(min(1.5, dur / 4) * SR)
    out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    return _norm(out, 0.7)


GENERATORS = {"fart": fart, "chime": chime, "footstep": footstep, "whoosh": whoosh, "gasp": gasp,
              "record_scratch": record_scratch, "room_tone": room_tone, "street_ambience": street_ambience,
              "solemn_theme": solemn_theme, "huss": huss, "crowd_huss": crowd_huss, "pop": pop, "boing": boing,
              "sparkle": sparkle, "slot_roll": slot_roll, "cheer": cheer, "burp": burp, "bouncy_theme": bouncy_theme}
