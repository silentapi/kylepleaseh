"""Monster Town voices (D-037): one ElevenLabs batch for all episodes, then a paced read + word timeline per episode.

Owner pre-approved the spend for the five-video series (BRIEF.md). Pacing = the approved HUSS read (D-021/D-033):
eleven_v4 with resample 1.10, then x1.15 (pitch up) and x1.3 (pitch kept), pauses capped at 0.45 s, 0.36 s between lines.

  python productions/monster-town/tools/voice.py plan            # what would be sent
  python productions/monster-town/tools/voice.py run             # synthesize missing lines (paid)
  python productions/monster-town/tools/voice.py read [ep ...]   # assemble reads from cached audio (free)
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from studio.approvals import ApprovalError, record, require  # noqa: E402
from studio.audio.pace import read_mono, speed, tighten, write_mono  # noqa: E402
from studio.audio.tts import VoiceRequest, cached, synthesize  # noqa: E402
from studio.common.io import hash_obj  # noqa: E402

P = Path(__file__).resolve().parents[1]
SR = 48000
GAP_S = 0.36
VOICE = {"pip": "pNInz6obpgDQGcFmaJgB", "dot": "FGY2WhTYpPnrIDTdsKH5", "bigsby": "pqHfZKP75CvOlQylNhV4", "grandma": "XrExE9yKIg1WjnnlVkGX"}
ALL = ("pip", "dot", "bigsby", "grandma")  # "all": every voice says the line, layered
EPS = ("ep1_shadows", "ep2_taker", "ep3_looker", "ep4_swapper", "ep5_listener")
# lines rebuilt from recordings already paid for in HUSS (first-story manifest key, first word kept)
REUSE = {("ep5_listener", "s09"): ("sh03new_t1", "Huss")}
REV = "r2.1"  # r2 approval: its first item was consumed by a run that the provider refused locally (no key), nothing sent
OWNER = ("you can spend whatever credits you need to just get five fully built videos (owner, 2026-12-26; full quote in "
         "productions/monster-town/BRIEF.md)")


def lines(ep):
    return json.load(open(P / "scripts" / f"{ep}.lines.json"))


def req(sp, text):
    return VoiceRequest("elevenlabs", VOICE[sp], text, "eleven_v4", (("resample", 1.10),))


def requests():
    out = []
    for ep in EPS:
        for shot, sp, text in lines(ep):
            if (ep, shot) in REUSE:
                continue
            for v in (ALL if sp == "all" else (sp,)):
                out.append((f"{ep}.{shot}.{v}", req(v, text)))
    return out


def take(ep, shot, sp, text):
    """-> list of (mono float audio, [(word, start, end) samples]) per voice."""
    if (ep, shot) in REUSE:
        key, first = REUSE[(ep, shot)]
        e = json.load(open(ROOT / "productions/first-story/audio/voice_r3_manifest.json"))["lines"][key]
        x = read_mono(ROOT / e["wav"])
        ws = e["words"]
        i = next(j for j, w in enumerate(ws) if w[0].strip(",.!?").lower() == first.lower())
        c = max(0, ws[i][1] - int(0.02 * SR))
        return [(x[c:].copy(), [(w, a - c, b - c) for w, a, b in ws[i:]])]
    out = []
    for v in (ALL if sp == "all" else (sp,)):
        r = cached(req(v, text))
        assert r, f"not synthesized yet: {ep}.{shot}.{v}"
        out.append((read_mono(ROOT / r["wav"]), [(w["text"], w["start_sample"], w["end_sample"]) for w in r["words"]]))
    return out


def layer(takes):
    """Several voices on one line: aligned at their first word, summed, levelled."""
    n = max(len(x) for x, _ in takes)
    y = np.zeros(n, np.float32)
    for x, _ in takes:
        y[:len(x)] += x
    y *= 0.9 / max(1e-6, np.abs(y).max())
    return y, takes[0][1]


def read(ep):
    segs, tl, t = [], [], 0
    for shot, sp, text in lines(ep):
        x, words = layer(take(ep, shot, sp, text)) if sp == "all" else take(ep, shot, sp, text)[0]
        x, words = speed(x, words, 1.15, keep_pitch=False)
        x, words = speed(x, words, 1.3, keep_pitch=True)
        x, words = tighten(x, words, max_gap_s=0.45, lead_s=0.0, tail_s=0.03)
        tl.append({"shot": shot, "speaker": sp, "start_s": round(t / SR, 3), "dur_s": round(len(x) / SR, 3),
                   "words": [[w, round((t + a) / SR, 3), round((t + b) / SR, 3)] for w, a, b in words]})
        segs += [x, np.zeros(int(GAP_S * SR), x.dtype)]
        t += len(x) + int(GAP_S * SR)
    y = np.concatenate(segs[:-1])
    d = P / "audio" / ep
    d.mkdir(parents=True, exist_ok=True)
    write_mono(d / "read.wav", y)
    json.dump(tl, open(d / "read.timeline.json", "w"), indent=1)
    return len(y) / SR


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "read":
        for ep in sys.argv[2:] or EPS:
            print(ep, f"{read(ep):.1f} s")
        sys.exit(0)
    reqs = requests()
    todo = [(i, r) for i, r in reqs if not cached(r)]
    chars = sum(len(r.text) for _, r in todo)
    plan = {"production": "monster-town", "revision": "r2", "model": "eleven_v4",
            "items": [{"id": i, "key": r.key(), "voice": r.voice, "chars": len(r.text)} for i, r in todo], "chars_total": chars}
    print(f"{len(todo)} uncached requests, {chars} chars")
    if cmd != "run" or not todo:
        sys.exit(0)
    try:
        appr = record("voice_batch", "monster-town", REV, {"batch_plan": hash_obj(plan)}, {"plan": plan, "items": [r.key() for _, r in todo]}, OWNER)
    except ApprovalError:  # same plan already recorded (an earlier run stopped before any call)
        appr = require("monster-town", "voice_batch", {"batch_plan": hash_obj(plan)})
    led = P / "audio" / "voice_ledger.jsonl"
    for i, r in todo:
        x = synthesize(r, approval=appr)
        with open(led, "a") as f:
            f.write(json.dumps({"id": i, "key": r.key(), "chars": len(r.text), "cache": x["cache"], "approval": appr["id"]}) + "\n")
        print(i, round(x["samples"] / SR, 2), "s", flush=True)
