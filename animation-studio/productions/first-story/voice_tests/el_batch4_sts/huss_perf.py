"""Synthesize a voiced HUSS performance (guide track for speech-to-speech). Original synthesis; no reference audio used."""
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, lfilter
SR = 44100
def reson(x, f, bw):
    r = np.exp(-np.pi * bw / SR); th = 2 * np.pi * f / SR
    return lfilter([1 - r], [1, -2 * r * np.cos(th), r * r], x)
def syll(rng, f0a, f0b, vdur=0.13, hdur=0.03, sdur=0.09, form=(640, 1190, 2390)):
    n = int((hdur + vdur + sdur) * SR); t = np.arange(n) / SR
    nh, nv = int(hdur * SR), int(vdur * SR)
    f0 = np.interp(np.arange(nv), [0, nv * 0.6, nv], [f0a, f0b, f0b * 0.92])
    ph = np.cumsum(f0 / SR); src = 2 * (ph % 1) - 1
    src = np.diff(np.r_[0, src]); src = lfilter([1], [1, -0.97], src)  # glottal-ish
    v = sum(g * reson(src, f, bw) for f, bw, g in zip(form, (90, 110, 160), (1, 0.6, 0.25)))
    env = np.minimum(1, np.arange(nv) / (0.02 * SR)) * np.minimum(1, (nv - np.arange(nv)) / (0.04 * SR))
    v = v * env / (np.abs(v).max() + 1e-9)
    out = np.zeros(n)
    asp = sosfilt(butter(2, [400, 3000], "band", fs=SR, output="sos"), rng.standard_normal(nh + nv))
    asp *= np.r_[np.linspace(0, 1, nh), np.linspace(1, 0.15, nv)] * 0.35 / (np.abs(asp).max() + 1e-9)
    out[:nh + nv] += asp; out[nh:nh + nv] += v
    ns = int(sdur * SR) + int(0.03 * SR)
    s = sosfilt(butter(4, [3800, 9500], "band", fs=SR, output="sos"), rng.standard_normal(ns))
    s *= np.r_[np.linspace(0, 1, int(0.02 * SR)), np.ones(ns - int(0.02 * SR))] * np.linspace(1, 0, ns) ** 0.8
    s = 0.45 * s / (np.abs(s).max() + 1e-9); st = nh + nv - int(0.03 * SR)
    out[st:st + ns] += s[:n - st]
    return out
def run(seed, n=4, ioi=0.225, speed=1.35, f0=(175, 235), lead=0.3, bed=0.0, **sk):
    rng = np.random.default_rng(seed); g = ioi * speed
    L = int((lead + n * g + 0.4) * SR); y = np.zeros(L)
    for k in range(n):
        a = f0[0] / speed * (1 + rng.normal(0, 0.03)); b = f0[1] / speed * (1 + rng.normal(0, 0.03))
        x = syll(rng, a, b, **sk) * (1 - 0.06 * k); t0 = int((lead + k * g) * SR); y[t0:t0 + len(x)] += x
    if bed:
        nz = sosfilt(butter(2, [300, 6000], "band", fs=SR, output="sos"), rng.standard_normal(L))
        env = np.zeros(L); env[int((lead - 0.05) * SR):int((lead + n * g) * SR)] = 1
        k = int(0.05 * SR); env = np.convolve(env, np.ones(k) / k, "same")
        y = y / np.abs(y).max() + bed * env * nz / np.abs(nz).max()
    return 0.8 * y / np.abs(y).max()
if __name__ == "__main__":
    out = sys.argv[1]; parts = []
    if len(sys.argv) > 2 and sys.argv[2] == "v3":
        V = [dict(hdur=0.05, vdur=0.09, sdur=0.17, bed=0.15), dict(hdur=0.06, vdur=0.08, sdur=0.20, bed=0.25),
             dict(hdur=0.04, vdur=0.10, sdur=0.15, bed=0.10), dict(hdur=0.05, vdur=0.09, sdur=0.18, bed=0.20)]
        for seed, v in enumerate(V):
            parts += [run(seed + 20, 4, ioi=0.23, speed=1.55, f0=(200, 250), **v), np.zeros(int(0.5 * SR))]
        sf.write(out, np.concatenate(parts), SR); print("wrote", out); sys.exit()
    V = [dict(f0=(230, 300), vdur=0.09, sdur=0.12, form=(600, 1450, 2500)),
         dict(f0=(240, 310), vdur=0.08, sdur=0.13, form=(520, 1750, 2550)),
         dict(f0=(220, 290), vdur=0.10, sdur=0.11, form=(650, 1300, 2450)),
         dict(f0=(250, 320), vdur=0.085, sdur=0.12, form=(560, 1600, 2500))]
    for seed, v in enumerate(V):
        parts += [run(seed + 10, 4, **v), np.zeros(int(0.5 * SR))]
    sf.write(out, np.concatenate(parts), SR); print("wrote", out)
