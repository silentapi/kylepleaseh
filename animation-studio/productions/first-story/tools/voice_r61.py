"""Rev 6.1 read (D-033): Dot teases, she is not "supportive". Built only from recordings already paid for.

- sh10: "My big sister Dot" (sh10_sister_t1) + "teases me." (sh28_sister_t1), padded to the old slot so nothing after it moves.
- sh37: the closing "Your butt is broken." is dropped; the film ends on the mayor's "Huss, huss, huss, huss!".
Usage: python productions/first-story/tools/voice_r61.py  ->  previews/voice_r6_1_full_read.wav + .timeline.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from studio.audio.pace import read_mono, speed, tighten, write_mono  # noqa: E402

P = Path(__file__).resolve().parents[1]
SR = 48000
PRE = P / "previews"


def rms(a):
    return float(np.sqrt((a[np.abs(a) > 0.02] ** 2).mean()))


def main():
    m = json.load(open(P / "audio/voice_r3_manifest.json"))["lines"]
    a, b = m["sh10_sister_t1"], m["sh28_sister_t1"]
    xa, xb = read_mono(ROOT / a["wav"]), read_mono(ROOT / b["wav"])
    wa, wb = a["words"][:4], b["words"][1:3]
    # cut in the quietest 5 ms next to each word boundary, so no consonant is clipped
    def quiet(x, lo, hi, k=240):
        e = np.convolve(x[lo:hi] ** 2, np.ones(k), "same")
        return lo + int(e.argmin())
    ca = quiet(xa, wa[-1][2] - int(0.03 * SR), a["words"][4][1] + int(0.03 * SR))
    c0 = quiet(xb, b["words"][0][2] - int(0.02 * SR), wb[0][1] + int(0.02 * SR))
    c1 = quiet(xb, wb[-1][2] - int(0.05 * SR), b["words"][3][1])
    A, B = xa[:ca].copy(), xb[c0:c1].copy()
    B *= rms(A) / rms(B)
    f = int(0.006 * SR)
    for s in (A[-f:], B[-f:]):
        s *= np.linspace(1, 0, f, dtype=s.dtype)
    B[:f] *= np.linspace(0, 1, f, dtype=B.dtype)
    gap = int(0.03 * SR)
    x = np.concatenate([A, np.zeros(gap, A.dtype), B])
    words = [tuple(w) for w in wa] + [(w, s - c0 + ca + gap, min(e, c1) - c0 + ca + gap) for w, s, e in wb]
    x, words = speed(x, words, 1.15, keep_pitch=False)
    x, words = speed(x, words, 1.3, keep_pitch=True)
    x, words = tighten(x, words, max_gap_s=0.45, lead_s=0.0, tail_s=0.03)
    tl = json.load(open(PRE / "voice_r6_full_read.timeline.json"))
    y = read_mono(PRE / "voice_r6_full_read.wav").copy()
    ln, nxt = (next(d for d in tl if d["shot"] == k) for k in ("sh10_sister", "sh11_dot"))
    t0, t1 = int(ln["start_s"] * SR), int(nxt["start_s"] * SR)
    assert len(x) < t1 - t0
    y[t0:t1] = 0
    y[t0:t0 + len(x)] = x
    ln.update(take="sh10_sister_t1+sh28_sister_t1", dur_s=round(len(x) / SR, 3), words=[[w, round((t0 + s) / SR, 3), round((t0 + e) / SR, 3)] for w, s, e in words])
    end = next(d for d in tl if d["shot"] == "sh37_button")["start_s"]
    tl = [d for d in tl if d["shot"] != "sh37_button"]
    y = y[:int(end * SR)]
    write_mono(PRE / "voice_r6_1_full_read.wav", y)
    json.dump(tl, open(PRE / "voice_r6_1_full_read.timeline.json", "w"), indent=1)
    print(ln, f"\n{len(y) / SR:.2f} s; splice {len(x) / SR:.2f} s")


if __name__ == "__main__":
    main()
