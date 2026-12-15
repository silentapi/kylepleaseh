import json, sys, numpy as np, librosa, soundfile as sf
SR = 44100
base, align, out = sys.argv[1], sys.argv[2], sys.argv[3]; reps = sys.argv[4:]
y, _ = librosa.load(base, sr=SR); a = json.load(open(align)); txt = "".join(a["characters"]); st, en = a["character_start_times_seconds"], a["character_end_times_seconds"]
spans = []; i = 0
while True:
    i = txt.find("Huss", i)
    if i < 0: break
    j = i
    while txt[j:j + 4].lower() == "huss": 
        j += 4
        while j < len(txt) and txt[j] in " ,": j += 1
    j = txt.find(".", j - 1) if txt.find(".", j - 1) - j < 2 else j
    spans.append((st[i], en[min(j, len(en) - 1)])); i = j + 1
print("spans", [(round(s, 2), round(e, 2)) for s, e in spans])
parts = []; t = 0
for (s, e), r in zip(spans, reps):
    s0 = int(max(0, s - 0.02) * SR); parts.append(y[int(t * SR):s0])
    x, _ = librosa.load(r, sr=SR); x, _ = librosa.effects.trim(x, top_db=40); x = x / np.abs(x).max() * np.abs(y).max() * 0.95
    n = int(0.01 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    parts += [np.zeros(int(0.06 * SR)), x, np.zeros(int(0.12 * SR))]; t = e + 0.05
parts.append(y[int(t * SR):]); sf.write(out, np.concatenate(parts), SR)
