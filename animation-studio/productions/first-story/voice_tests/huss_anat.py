import sys, numpy as np, librosa, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SR = 22050
def load(spec):
    path, a, b, speed = spec.split("|"); y, _ = librosa.load(path, sr=None, mono=True)
    sr0 = _; y = librosa.resample(y, orig_sr=sr0 * float(speed), target_sr=SR)  # asetrate-style speedup
    a, b = float(a), float(b)
    return y[int(a * SR):int(b * SR)] if b > 0 else y
def sylls(y):
    rms = librosa.feature.rms(y=y, frame_length=512, hop_length=110)[0]; t = np.arange(len(rms)) * 110 / SR
    on = rms > rms.max() * 0.12; segs = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and (on[j] or (j + 3 < len(on) and on[j:j + 4].any())): j += 1
            if t[j - 1] - t[i] > 0.05: segs.append((t[i], t[j - 1]))
            i = j
        else: i += 1
    return segs
def feats(y, a, b):
    s = y[int(a * SR):int(b * SR)]
    S = np.abs(librosa.stft(s, n_fft=1024, hop_length=110)); f = librosa.fft_frequencies(sr=SR, n_fft=1024)
    hi = S[f > 3500].sum(0); lo = S[(f > 150) & (f < 2500)].sum(0); tt = np.arange(S.shape[1]) * 110 / SR
    sib = (hi > lo).astype(float); sib_dur = sib.sum() * 110 / SR
    vow = S[:, lo >= hi]
    f0, vf, _ = librosa.pyin(s, fmin=70, fmax=600, sr=SR, frame_length=1024, hop_length=110)
    f0v = f0[~np.isnan(f0)]
    cen = (f[:, None] * vow).sum(0) / (vow.sum(0) + 1e-9) if vow.size else np.array([0])
    hiS = S[f > 3000]; sibc = (f[f > 3000][:, None] * hiS).sum(0) / (hiS.sum(0) + 1e-9)
    return dict(dur=b - a, voiced=np.isfinite(f0).sum() * 110 / SR, sib=sib_dur, f0=np.median(f0v) if len(f0v) else 0,
                vcen=float(np.median(cen)), sibcen=float(np.median(sibc[sib > 0])) if sib.any() else 0)
rows = []; fig, ax = plt.subplots(len(sys.argv) - 2, 1, figsize=(10, 2.2 * (len(sys.argv) - 2)))
for k, spec in enumerate(sys.argv[2:]):
    name = spec.split("|")[-1] if spec.count("|") == 4 else spec.split("/")[-1]
    y = load("|".join(spec.split("|")[:4])); ss = sylls(y)
    F = [feats(y, a, b) for a, b in ss]
    ioi = np.diff([a for a, _ in ss])
    m = {key: np.mean([x[key] for x in F]) for key in F[0]} if F else {}
    print(f"{name[:34]:34s} n={len(ss)} IOI={np.round(ioi,2).tolist()} " + " ".join(f"{k}={v:.3f}" if v < 10 else f"{k}={v:.0f}" for k, v in m.items()))
    D = librosa.amplitude_to_db(np.abs(librosa.stft(y, n_fft=1024, hop_length=110)), ref=np.max)
    librosa.display.specshow(D, sr=SR, hop_length=110, x_axis="time", y_axis="linear", ax=ax[k], vmin=-70) if False else ax[k].imshow(D[:300], origin="lower", aspect="auto", vmin=-70, extent=[0, len(y)/SR, 0, 300*SR/1024]); ax[k].set_title(name, fontsize=8); ax[k].set_xlim(0, 2.0)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=80)
