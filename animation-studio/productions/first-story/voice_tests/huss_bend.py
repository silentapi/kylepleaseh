"""Add an emphatic falling pitch to each HUSS vowel via time-varying resampling (pitch+formant bend)."""
import sys, numpy as np, librosa, soundfile as sf
sys.path.insert(0, "/tmp/claude-0/s/368497955953/scratchpad/scripts"); from syl2 import feats
SR = 22050
def bend(y, start_semi=7.0, length=0.12, pre=0.02):
    fs = feats(y); rate = np.ones(len(y))
    for x in fs:
        a = int(max(0, x["t"] - x["vdur"] / 2 - pre) * SR); n = int(length * SR)
        curve = 2 ** (start_semi * (1 - np.linspace(0, 1, n)) ** 1.6 / 12)
        rate[a:a + n] = np.maximum(rate[a:a + n], curve[:len(rate[a:a + n])])
    pos = np.cumsum(rate); pos = pos[pos < len(y) - 1]
    return np.interp(pos, np.arange(len(y)), y)
if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]; semi = float(sys.argv[3]); L = float(sys.argv[4])
    y, _ = librosa.load(src, sr=SR); z = bend(y, semi, L); sf.write(out, 0.95 * z / np.abs(z).max(), SR)
