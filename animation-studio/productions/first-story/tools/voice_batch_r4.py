"""Revision 4.1 voice batch (operator-approved, D-023). Usage: python -I tools/voice_batch_r4.py [plan|run]"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from studio.audio.tts import VoiceRequest, synthesize, cached
from studio.approvals import record
from studio.common.io import hash_obj

P = Path(__file__).resolve().parents[1]
VOICE = {"pip": "pNInz6obpgDQGcFmaJgB", "dot": "FGY2WhTYpPnrIDTdsKH5", "bigsby": "pqHfZKP75CvOlQylNhV4"}
CAP = 800


def requests():
    out = []
    for shot, sp, text, reuse, _ in json.load(open(P / "audio/script_r4_1_lines.json")):
        if reuse:
            continue
        for k in ((1, 2) if "Huss," in text else (1,)):
            s = (("resample", 1.10),) if k == 1 else (("resample", 1.10), ("take", k))
            out.append((f"{shot}_t{k}", VoiceRequest("elevenlabs", VOICE[sp], text, "eleven_v4", s)))
    return out


if __name__ == "__main__":
    reqs = requests()
    todo = [(i, r) for i, r in reqs if not cached(r)]
    chars = sum(len(r.text) for _, r in todo)
    plan = {"production": "first-story", "revision": "r4.1", "model": "eleven_v4", "cap_chars": CAP,
            "items": [{"id": i, "key": r.key(), "voice": r.voice, "chars": len(r.text)} for i, r in todo], "chars_total": chars}
    print(f"{len(todo)} uncached requests, {chars} chars (cap {CAP})")
    if sys.argv[1:] != ["run"]:
        sys.exit(0)
    assert chars <= CAP, "over cap"
    appr = record("voice_batch", "first-story", "r4.1", {"batch_plan": hash_obj(plan)},
                  {"plan": plan, "items": [r.key() for _, r in todo]}, "and yes you can spend the 11 Labs credits")
    mp = P / "audio/voice_r3_manifest.json"
    m = json.load(open(mp))
    for i, r in reqs:
        x = synthesize(r, approval=appr)
        m["lines"][i] = {"wav": x["wav"], "cache": x["cache"], "samples": x["samples"], "text": r.text, "voice": r.voice,
                         "words": [(w["text"], w["start_sample"], w["end_sample"]) for w in x["words"]]}
        print(i, x["cache"], round(x["samples"] / 48000, 2), "s", flush=True)
    json.dump(m, open(mp, "w"), indent=1)
