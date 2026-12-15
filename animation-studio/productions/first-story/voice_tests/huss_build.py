"""Build HUSS runs from voiced syllables on the measured reference rhythm."""
import sys, json, numpy as np, librosa, soundfile as sf
SR = 44100; SPEED = 1.35
def syllables(y):
    hop = 256; rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0]
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)); f = librosa.fft_frequencies(sr=SR, n_fft=1024)
    hi = S[f > 3500].sum(0); lo = S[(f > 150) & (f < 2500)].sum(0)
    on = rms > rms.max() * 0.08; out = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            seg = (i, j)
            # first sibilant frame after the vowel; cut s_keep seconds after it
            sib = [k for k in range(i, j) if hi[k] > lo[k] and k > i + 2]
            if j - i > 4: out.append((i * hop, j * hop, (sib[0] * hop) if sib else None))
            i = j
        else: i += 1
    return out
def cut(y, a, b, s0, s_keep, fade_s=0.012):
    end = min(b, s0 + int(s_keep * SR)) if s0 else b
    x = y[max(0, a - int(0.01 * SR)):end].copy()
    n = min(len(x) // 2, int(fade_s * SR)); m = int(0.006 * SR); x[-n:] *= np.linspace(1, 0, n) ** 1.5; x[:m] *= np.linspace(0, 1, m)
    return x / (np.abs(x).max() + 1e-9)
def build(voiced_src, breath_src, n=4, ioi=0.225, s_keep=0.07, breath_gain=0.0, pick="cycle", seed=0, bed=0.0, skip=(), fade_s=0.012, use=None):
    rng = np.random.default_rng(seed)
    yv, _ = librosa.load(voiced_src, sr=SR); sy = syllables(yv)
    syl = [cut(yv, a, b, s0, s_keep * SPEED, fade_s) for k, (a, b, s0) in enumerate(sy) if k not in skip]
    if use: syl = [syl[i] for i in use]
    if breath_gain:
        yb, _ = librosa.load(breath_src, sr=SR); sb = syllables(yb); br = [cut(yb, a, b, s0, 0.12 * SPEED) for a, b, s0 in sb]
    grid = ioi * SPEED; L = int((grid * n + 0.4) * SR); out = np.zeros(L)
    for k in range(n):
        x = syl[k % len(syl)] if pick == "cycle" else syl[0]
        t0 = int((0.05 + k * grid + rng.normal(0, 0.006)) * SR)
        g = 1.0 - 0.08 * k
        out[t0:t0 + len(x)] += g * x[:L - t0]
        if breath_gain:
            b = br[k % len(br)]; tb = max(0, t0 - int(0.02 * SR)); out[tb:tb + len(b)] += breath_gain * b[:L - tb]
    if bed:
        from scipy.signal import butter, sosfilt
        nz = sosfilt(butter(4, [2500, 9000], btype="band", fs=SR, output="sos"), rng.standard_normal(L))
        env = np.zeros(L); a0 = int(0.05 * SR); a1 = int((0.05 + n * grid) * SR); env[a0:a1] = 1
        k = int(0.04 * SR); env = np.convolve(env, np.ones(k) / k, "same")
        out += bed * env * nz / (np.abs(nz).max() + 1e-9) * np.abs(out).max()
    out /= np.abs(out).max() + 1e-9
    return librosa.resample(out * 0.9, orig_sr=SR * SPEED, target_sr=SR)  # asetrate-style ×SPEED
if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1]))
    for c in cfg:
        y = build(c["voiced"], c.get("breath"), **c.get("kw", {}))
        sf.write(c["out"], y, SR); print("wrote", c["out"], round(len(y) / SR, 2))
