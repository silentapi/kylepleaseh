"""Runs in the isolated Kokoro venv (Python 3.12). stdin: JSON request; stdout: JSON result line.
Request: {"text", "voice", "speed", "lang_code", "out_wav"}. Writes 24 kHz float WAV + word timings."""
import json
import sys

import numpy as np
import soundfile as sf
from kokoro import KPipeline

req = json.loads(sys.stdin.read())
pipe = KPipeline(lang_code=req.get("lang_code", "a"), repo_id="hexgrad/Kokoro-82M")
audio, words, offset = [], [], 0.0
for r in pipe(req["text"], voice=req["voice"], speed=req.get("speed", 1.0)):
    a = r.audio.numpy() if hasattr(r.audio, "numpy") else np.asarray(r.audio)
    for t in (r.tokens or []):
        if t.start_ts is None:
            continue
        words.append({"text": t.text, "start": offset + t.start_ts, "end": offset + t.end_ts,
                      "whitespace": t.whitespace})
    audio.append(a)
    offset += len(a) / 24000.0
data = np.concatenate(audio) if audio else np.zeros(0, dtype=np.float32)
sf.write(req["out_wav"], data, 24000, subtype="FLOAT")
print("KOKORO_RESULT " + json.dumps({"sample_rate": 24000, "samples": int(len(data)), "words": words}))
