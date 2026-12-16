import sys, json, numpy as np, librosa
from resemblyzer import VoiceEncoder, preprocess_wav
enc = VoiceEncoder("cpu"); SR = 16000
ref, _ = librosa.load(sys.argv[1], sr=SR); line = ref[:int(3.6 * SR)]; huss = ref[int(4.0 * SR):int(5.6 * SR)]
eL = enc.embed_utterance(preprocess_wav(line, SR))
def f0med(y):
    f = librosa.yin(y, fmin=70, fmax=500, sr=SR); return np.median(f)
print("ref line f0~", round(f0med(line)), " ref line dur 3.58 s")
for p in sys.argv[2:]:
    y0, sr0 = librosa.load(p, sr=None); a = json.load(open(p[:-4] + ".align.json")); t = "".join(a["characters"])
    k = t.find("me!") + 2; t_me = a["character_end_times_seconds"][k]; t_h = a["character_start_times_seconds"][t.find("Huss")]
    best = []
    for r in np.arange(0.85, 1.61, 0.05):
        y = librosa.resample(y0, orig_sr=sr0 * r, target_sr=SR)
        seg = y[:int(t_me / r * SR)]
        s = float(enc.embed_utterance(preprocess_wav(seg, SR)) @ eL)
        best.append((s, r, t_me / r, f0med(seg)))
    best.sort(reverse=True)
    print(p.split("/")[-1], "raw line dur %.2f" % t_me, " | top: " + "  ".join(f"x{r:.2f} sim={s:.3f} dur={d:.2f} f0={f:.0f}" for s, r, d, f in best[:4]))
    print("   speed for equal duration: x%.2f" % (t_me / 3.58))
