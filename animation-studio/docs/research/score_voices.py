import sys, json, glob, os, numpy as np, soundfile as sf
from resemblyzer import VoiceEncoder, preprocess_wav
import librosa
P, REF, OUR = sys.argv[1], sys.argv[2], sys.argv[3:]
enc = VoiceEncoder("cpu")
def speech_only(wav_path):
    y, sr = librosa.load(wav_path, sr=16000, mono=True)
    w = json.load(open(wav_path + ".words.json"))
    w = w if isinstance(w, list) else w.get("words", w)
    segs = [y[int(x["s"]*sr):int(x["e"]*sr)] for x in w if x["e"] > x["s"]]
    return np.concatenate(segs)
def f0(y):
    f, v, _ = librosa.pyin(y[:16000*20], fmin=70, fmax=500, sr=16000)
    f = f[~np.isnan(f)]
    return (np.median(f), np.percentile(f, 10), np.percentile(f, 90)) if len(f) else (0, 0, 0)
refs = {}
for k in ("v1", "v2"):
    y = speech_only(f"{REF}/{k}/a16.wav")
    refs[k] = enc.embed_utterance(preprocess_wav(y, 16000))
print("ref v1~v2 similarity: %.3f" % float(refs["v1"] @ refs["v2"]))
rows = []
for path in sorted(glob.glob(P + "/*.wav")) + OUR:
    y, _ = librosa.load(path, sr=16000, mono=True)
    e = enc.embed_utterance(preprocess_wav(y, 16000))
    m, lo, hi = f0(y)
    name = os.path.basename(path)[:-4] if not path in OUR else "OURS:" + path.split("/")[-2][:8]
    rows.append((name, float(e @ refs["v1"]), float(e @ refs["v2"]), m, lo, hi))
rows.sort(key=lambda r: -(r[1] + r[2]))
print("%-14s %6s %6s %6s %7s" % ("voice", "simV1", "simV2", "F0med", "F0 p10-90"))
for r in rows: print("%-14s %6.3f %6.3f %6.0f %4.0f-%3.0f" % r)
