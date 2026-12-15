"""HUSS v3: shape voiced Adam syllables to measured reference anatomy. Free DSP on already-generated audio."""
import sys, json, numpy as np, librosa, soundfile as sf
sys.path.insert(0, "/tmp/claude-0/s/368497955953/scratchpad/scripts")
from syl2 import feats
SR = 44100
def nuclei(y):
    yy = librosa.resample(y, orig_sr=SR, target_sr=22050); fs = feats(yy)
    return [(x["t"], x["vdur"]) for x in fs]
def bank(paths):
    out = []
    for p in paths:
        y, _ = librosa.load(p, sr=SR); nu = nuclei(y)
        for k, (t, vd) in enumerate(nu):
            a = int(max(0, t - 0.045) * SR); end = nu[k + 1][0] - 0.03 if k + 1 < len(nu) else t + 0.22
            b = int(min(len(y) / SR, end) * SR); out.append(y[a:b].copy())
    return out
def sbank(paths, breath=False):  # Adam's own real /s/ (or breathy h) noise from whispered takes
    out = []
    for p in paths:
        y, _ = librosa.load(p, sr=SR); S = np.abs(librosa.stft(y, n_fft=1024, hop_length=256)); f = librosa.fft_frequencies(sr=SR, n_fft=1024)
        hi_, lo_ = S[f > 3500].sum(0), S[(f > 150) & (f < 2500)].sum(0); m = ((lo_ > hi_) if breath else (hi_ > 2 * lo_)) & (S.sum(0) > 0.05 * S.sum(0).max())
        i = 0
        while i < len(m):
            if m[i]:
                j = i
                while j < len(m) and m[j]: j += 1
                if (j - i) * 256 / SR > (0.03 if breath else 0.06): out.append(y[i * 256:j * 256].copy())
                i = j
            else: i += 1
    return out
def fade(x, a=0.005, b=0.03):
    x = x.copy(); na, nb = min(len(x)//2, int(a * SR)), min(len(x)//2, int(b * SR))
    x[:na] *= np.linspace(0, 1, na); x[-nb:] *= np.linspace(1, 0, nb) ** 1.5; return x
def shape(x, semis, s_ext, sb, rng, rms_ref):
    r = 2 ** (semis / 12); x = librosa.resample(x, orig_sr=SR * r, target_sr=SR)
    x = x / (np.abs(x).max() + 1e-9)
    if s_ext > 0 and sb:
        s = sb[rng.integers(len(sb))]; s = librosa.resample(s, orig_sr=SR * 1.1, target_sr=SR)[:int(s_ext * SR)]
        if len(s) > 100:
            s = fade(s / (np.abs(s).max() + 1e-9), 0.02, 0.04) * 0.5
            st = max(0, len(x) - int(0.04 * SR)); y = np.zeros(max(len(x), st + len(s))); y[:len(x)] += x; y[st:st + len(s)] += s; x = y
    return fade(x, 0.004, 0.025)
def build(syl, sb, n=4, hb=None, bed_lp=4000, iois=(0.25, 0.23, 0.22, 0.22, 0.22), semis=4.0, s_ext=0.08, bed=0.2, seed=0, order=None):
    rng = np.random.default_rng(seed); L = int((0.1 + sum(iois[:n]) + 0.35) * SR); out = np.zeros(L); t = 0.06
    picks = order or list(rng.choice(len(syl), n, replace=len(syl) < n))
    ends = []
    for k in range(n):
        x = shape(syl[picks[k]], semis + rng.normal(0, 0.35), s_ext, sb, rng, None) * (1 - 0.05 * k) * (1 + rng.normal(0, 0.04))
        i0 = int((t + rng.normal(0, 0.006)) * SR); out[i0:i0 + len(x)] += x[:L - i0]; ends.append(i0 + len(x))
        t += iois[k] if k < len(iois) else iois[-1]
    if bed and sb:
        src = hb if hb else sb; noise = np.concatenate([fade(s / (np.abs(s).max() + 1e-9), 0.01, 0.01) for s in src] * 12)[:L]
        from scipy.signal import butter, sosfilt; noise = sosfilt(butter(2, bed_lp, 'low', fs=SR, output='sos'), noise); noise /= np.abs(noise).max() + 1e-9
        noise = np.pad(noise, (0, max(0, L - len(noise))))
        env = np.zeros(L); env[int(0.05 * SR):min(L, ends[-1] - int(0.03 * SR))] = 1
        k = int(0.03 * SR); env = np.convolve(env, np.ones(k) / k, "same")
        out += bed * env * noise
    return 0.9 * out / (np.abs(out).max() + 1e-9)
if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1])); syl = bank(cfg["voiced"]); sb = sbank(cfg["s_src"]); hb = sbank(cfg["s_src"], breath=True)
    print("syllables", len(syl), "s-noises", len(sb), "breaths", len(hb))
    for c in cfg["variants"]:
        y = build(syl, sb, hb=hb, **c["kw"]); sf.write(c["out"], y, SR)
