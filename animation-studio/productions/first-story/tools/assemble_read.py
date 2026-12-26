"""Assemble a full voice read of the rev 4.1 script at the locked D-021 pacing.
Usage: python tools/assemble_read.py OUT.wav [--lines=audio/script_r6_lines.json] [shot=t2 ...]"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from studio.audio.pace import read_mono, write_mono, speed, tighten

P = Path(__file__).resolve().parents[1]
GAP_S = 0.36


def main(out, picks, lines="audio/script_r4_1_lines.json"):
    m = json.load(open(P / "audio/voice_r3_manifest.json"))["lines"]
    segs, timeline, t = [], [], 0
    for shot, sp, text, reuse, _ in json.load(open(P / lines)):
        key = reuse or f"{shot}_{picks.get(shot, 't1')}"
        e = m[key]
        x = read_mono(ROOT / e["wav"])
        words = [(w, a, b) for w, a, b in e["words"]]
        x, words = speed(x, words, 1.15, keep_pitch=False)
        x, words = speed(x, words, 1.3, keep_pitch=True)
        x, words = tighten(x, words, max_gap_s=0.45, lead_s=0.0, tail_s=0.03)
        timeline.append({"shot": shot, "speaker": sp, "take": key, "start_s": round(t / 48000, 3), "dur_s": round(len(x) / 48000, 3),
                         "words": [[w, round((t + a) / 48000, 3), round((t + b) / 48000, 3)] for w, a, b in words]})
        segs += [x, np.zeros(int(GAP_S * 48000), dtype=x.dtype)]
        t += len(x) + int(GAP_S * 48000)
    y = np.concatenate(segs[:-1])
    write_mono(out, y)
    json.dump(timeline, open(Path(out).with_suffix(".timeline.json"), "w"), indent=1)
    print(f"{len(y)/48000:.1f} s total")


if __name__ == "__main__":
    kv = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
    lines = kv.pop("--lines", "audio/script_r4_1_lines.json")
    main(sys.argv[1], kv, lines)
