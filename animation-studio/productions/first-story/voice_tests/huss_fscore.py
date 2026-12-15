import sys, numpy as np, librosa
sys.path.insert(0, "/tmp/claude-0/s/368497955953/scratchpad/scripts"); from syl2 import feats
T = dict(ioi=0.23, vdur=0.064, sdur=0.12, f0=238, cen=2400, gap=0.2)
W = dict(ioi=1.0, vdur=1.0, sdur=1.0, f0=1.5, cen=1.0, gap=0.7)
def fvec(y):
    fs = feats(y)
    if len(fs) < 2: return None
    return dict(ioi=np.median(np.diff([x["t"] for x in fs])), vdur=np.median([x["vdur"] for x in fs]), sdur=np.median([x["sdur"] for x in fs]) + 1e-3,
                f0=np.median([(x["f0a"] + x["f0b"]) / 2 for x in fs]), cen=np.median([x["cen"] for x in fs]), gap=np.median([x["gap"] for x in fs]) + 1e-3, n=len(fs))
def dist(v):
    return sum(W[k] * abs(np.log(v[k] / T[k])) for k in T)
if __name__ == "__main__":
    rows = []
    for p in sys.argv[1:]:
        y, _ = librosa.load(p, sr=22050); v = fvec(y)
        if v: rows.append((dist(v), p.split("/")[-1], v))
    for d, n, v in sorted(rows)[:int(__import__("os").environ.get("TOP", "15"))]:
        print(f"{d:5.2f} {n:32s} " + " ".join(f"{k}={v[k]:.3f}" if v[k] < 10 else f"{k}={v[k]:.0f}" for k in list(T) + ["n"]))
