import sys, numpy as np, librosa
SR = 22050
def mf(y):
    y = y + 1e-4 * np.random.default_rng(0).standard_normal(len(y))
    M = librosa.feature.mfcc(y=y, sr=SR, n_mfcc=20, hop_length=110)[1:]
    return (M - M.mean(1, keepdims=True)) if False else M
refs = []
for spec in sys.argv[1].split(","):
    p, a, b = spec.split("|"); y, _ = librosa.load(p, sr=SR); refs.append(y[int(float(a)*SR):int(float(b)*SR)])
R = [mf(r) for r in refs]
for p in sys.argv[2:]:
    y, _ = librosa.load(p, sr=SR); y, _ = librosa.effects.trim(y, top_db=35); M = mf(y)
    d = [librosa.sequence.dtw(M, r, metric="euclidean")[0][-1, -1] / (M.shape[1] + r.shape[1]) for r in R]
    print(f"{p.split('/')[-1]:28s} DTW-euc to refs: {np.mean(d):.3f}  ({' '.join(f'{x:.3f}' for x in d)})")
