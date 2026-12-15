import sys, numpy as np, librosa
from scipy.signal import find_peaks
SR = 22050; HOP = 110
def feats(y):
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=HOP)); f = librosa.fft_frequencies(sr=SR, n_fft=1024)
    low = S[(f > 150) & (f < 2500)].sum(0); hi = S[f > 3500].sum(0); tot = S.sum(0)
    lows = np.convolve(low, np.ones(5) / 5, "same")
    pk, _ = find_peaks(lows, height=lows.max() * 0.25, distance=int(0.12 * SR / HOP))
    f0 = librosa.yin(y, fmin=90, fmax=450, sr=SR, frame_length=1024, hop_length=HOP)[:len(lows)]
    out = []
    for k, p in enumerate(pk):
        a = p
        while a > 0 and lows[a] > 0.5 * lows[p]: a -= 1
        b = p
        while b < len(lows) - 1 and lows[b] > 0.5 * lows[p]: b += 1
        nxt = pk[k + 1] if k + 1 < len(pk) else min(len(lows), p + int(0.3 * SR / HOP))
        sib = int(((hi[b:nxt] > low[b:nxt]) & (tot[b:nxt] > 0.05 * tot[p])).sum())
        fr = f0[a:b]
        cen = float((f[:, None] * S[:, a:b]).sum() / (S[:, a:b].sum() + 1e-9))
        gap = tot[b:nxt].min() / tot[p] if nxt > b else 0
        out.append(dict(t=p * HOP / SR, vdur=(b - a) * HOP / SR, sdur=sib * HOP / SR, f0a=np.median(fr[:max(1, len(fr)//3)]),
                        f0b=np.median(fr[-max(1, len(fr)//3):]), cen=cen, gap=gap))
    return out
if __name__ == "__main__":
    agg = {}
    for spec in sys.argv[1:]:
        p, a, b, name = spec.split("|"); y, _ = librosa.load(p, sr=SR); a, b = float(a), float(b)
        y = y[int(a * SR):int(b * SR)] if b > 0 else y
        fs = feats(y); ts = [x["t"] for x in fs]
        m = {k: np.median([x[k] for x in fs]) for k in fs[0] if k != "t"} if fs else {}
        print(f"{name:22s} n={len(fs)} IOI={np.round(np.diff(ts),2).tolist()} " + " ".join(f"{k}={v:.3f}" if v < 10 else f"{k}={v:.0f}" for k, v in m.items()))
