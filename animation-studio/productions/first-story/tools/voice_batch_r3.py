"""Revision 3 voice batch (operator-approved, D-018). Usage: python -I tools/voice_batch_r3.py [plan|run]
Every huss line gets two takes (setting 'take', which changes only the cache key) so we can pick the voiced one."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from studio.audio.tts import VoiceRequest, synthesize, cached
from studio.approvals import record
from studio.common.io import hash_obj

ADAM, LAURA, BILL = "pNInz6obpgDQGcFmaJgB", "FGY2WhTYpPnrIDTdsKH5", "pqHfZKP75CvOlQylNhV4"
LINES = [
    ("sh01", ADAM, "In this town, everybody has a number over their head."),
    ("sh02", ADAM, "It counts every fart you've ever done."),
    ("sh03", ADAM, "Gus? Seventy-seven thousand. Nana? Eighty-eight thousand."),
    ("sh04", ADAM, "The mayor? One million."),
    ("sh05", ADAM, "Me? Zero. Not once. Ever."),
    ("sh06", LAURA, "Your butt is broken."),
    ("sh07", ADAM, "So I started training."),
    ("sh08", ADAM, "Nobody trains like me. Huss, huss, huss, huss!"),
    ("sh09", ADAM, "Beans for breakfast. Huss, huss, huss, huss!"),
    ("sh10", ADAM, "Five a.m. Every day. Huss, huss, huss, huss!"),
    ("sh11", ADAM, "Still zero."),
    ("sh12", ADAM, "Then came the Huss Festival."),
    ("sh13", BILL, "And now... the kid with zero!"),
    ("sh14", ADAM, "Everybody was watching."),
    ("sh15", LAURA, "Hey Pip. What's brown and sticky?"),
    ("sh16", ADAM, "What?"),
    ("sh17", LAURA, "A stick."),
    ("sh18", ADAM, "And then it happened. Huss, huss, huss, huss!"),
    ("sh19", ADAM, "One million... and one."),
    ("sh20", ADAM, "Turns out I wasn't broken. I was training."),
    ("sh21", ADAM, "Now everybody trains like me. Huss, huss, huss, huss!"),
]
CAP = 1200


def requests():
    out = []
    for sid, v, t in LINES:
        takes = (1, 2) if "Huss," in t else (1,)
        for k in takes:
            s = (("resample", 1.10),) if k == 1 else (("resample", 1.10), ("take", k))
            out.append((f"{sid}_t{k}", VoiceRequest("elevenlabs", v, t, "eleven_v4", s)))
    return out


if __name__ == "__main__":
    reqs = requests()
    todo = [(i, r) for i, r in reqs if not cached(r)]
    chars = sum(len(r.text) for _, r in todo)
    plan = {"production": "first-story", "revision": "r3", "model": "eleven_v4", "cap_chars": CAP,
            "items": [{"id": i, "key": r.key(), "voice": r.voice, "chars": len(r.text)} for i, r in todo],
            "chars_total": chars}
    print(f"{len(todo)} uncached requests, {chars} chars (cap {CAP})")
    if sys.argv[1:] != ["run"]:
        sys.exit(0)
    assert chars <= CAP, "over cap"
    appr = record("voice_batch", "first-story", "r3", {"batch_plan": hash_obj(plan)},
                  {"plan": plan, "items": [r.key() for _, r in todo]},
                  "The script changes are good and you can spend the $1,20011 lab credits and you can use any voice you want for the mayor")
    res = {}
    for i, r in reqs:
        m = synthesize(r, approval=appr)
        res[i] = {"wav": m["wav"], "cache": m["cache"], "samples": m["samples"], "text": r.text, "voice": r.voice,
                  "words": [(w["text"], w["start_sample"], w["end_sample"]) for w in m["words"]]}
        print(i, m["cache"], round(m["samples"] / 48000, 2), "s", flush=True)
    out = Path(__file__).resolve().parents[1] / "audio" / "voice_r3_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"approval_id": appr["id"], "lines": res}, indent=1))
    print("manifest", out)
