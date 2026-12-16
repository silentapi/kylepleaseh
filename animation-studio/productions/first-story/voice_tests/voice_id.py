import sys, glob, os, numpy as np, librosa
from resemblyzer import VoiceEncoder, preprocess_wav
enc = VoiceEncoder("cpu"); SR = 16000
ref, _ = librosa.load(sys.argv[1], sr=SR); eL = enc.embed_utterance(preprocess_wav(ref[:int(3.6 * SR)], SR))
rows = []
for p in sorted(glob.glob(sys.argv[2] + "/*.mp3")):
    y0, sr0 = librosa.load(p, sr=None)
    for r in (0.9, 1.0, 1.1, 1.2, 1.3, 1.4):
        y = librosa.resample(y0, orig_sr=sr0 * r, target_sr=SR)
        rows.append((float(enc.embed_utterance(preprocess_wav(y, SR)) @ eL), os.path.basename(p)[:-4], r))
best = {}
for s, n, r in rows:
    if s > best.get(n, (0,))[0]: best[n] = (s, r)
for n, (s, r) in sorted(best.items(), key=lambda kv: -kv[1][0])[:10]: print(f"{n:10s} best sim {s:.3f} at x{r}")
