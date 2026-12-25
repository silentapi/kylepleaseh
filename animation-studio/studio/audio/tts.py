"""Voice synthesis: providers, content-addressed cache, 48 kHz normalization, paid-call gate.

Cache key = sha256(provider, model, voice, settings, exact text). The optional `resample` setting
(e.g. 1.10) is a CapCut-style speed-up with pitch preservation off: speed and pitch rise together
and word timings are divided by the factor (D-015/D-016). Cached audio bytes and
metadata are never regenerated or deleted automatically (providers are not assumed to be
deterministic). Paid providers refuse to run without an approval record bound to the exact
batch-plan digest (studio/approvals.py), and never retry automatically after an ambiguous failure.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from studio.common.io import atomic_write_bytes, atomic_write_json, hash_obj, read_json, sha256_file
from studio.common.timeline import SAMPLE_RATE, seconds_to_sample
from studio.common.tools import STUDIO_ROOT, tool_path

CACHE = Path(os.environ.get("STUDIO_CACHE", STUDIO_ROOT / ".cache")) / "audio"
KOKORO_PY = Path(os.environ.get("STUDIO_KOKORO_PY", "/opt/studio-deps/tts-kokoro/bin/python"))


class PaidCallRefused(PermissionError):
    pass


@dataclass(frozen=True)
class VoiceRequest:
    provider: str
    voice: str
    text: str
    model: str = ""
    settings: tuple = ()

    def key(self) -> str:
        return hash_obj({"provider": self.provider, "model": self.model, "voice": self.voice,
                         "settings": dict(self.settings), "text": self.text})


class Provider:
    name = "base"
    paid = False

    def synthesize(self, req: VoiceRequest, out_raw: Path) -> dict:  # returns {"words": [...], ...}
        raise NotImplementedError


class KokoroProvider(Provider):
    name = "kokoro"
    model = "hexgrad/Kokoro-82M@kokoro-0.9.4"

    def synthesize(self, req: VoiceRequest, out_raw: Path) -> dict:
        if not KOKORO_PY.exists():
            raise FileNotFoundError(f"Kokoro venv python missing: {KOKORO_PY}")
        s = dict(req.settings)
        payload = json.dumps({"text": req.text, "voice": req.voice, "speed": s.get("speed", 1.0),
                              "lang_code": s.get("lang_code", "a"), "out_wav": str(out_raw)})
        env = {k: v for k, v in os.environ.items() if not k.upper().endswith(("_KEY", "_TOKEN", "_SECRET"))}
        cp = subprocess.run([str(KOKORO_PY), "-I", str(STUDIO_ROOT / "studio/audio/workers/kokoro_worker.py")],
                            input=payload, capture_output=True, text=True, timeout=900, env=env)
        line = next((l for l in cp.stdout.splitlines() if l.startswith("KOKORO_RESULT ")), None)
        if cp.returncode != 0 or line is None:
            raise RuntimeError(f"kokoro failed rc={cp.returncode}: {cp.stderr[-2000:]}")
        res = json.loads(line[len("KOKORO_RESULT "):])
        return {"words": res["words"], "provider_meta": {"model": self.model, "sample_rate": res["sample_rate"]}}


class MockPaidProvider(Provider):
    """Stands in for ElevenLabs in tests: same gate, no network. Produces a tone per word."""
    name = "mock_elevenlabs"
    paid = True
    calls: list = []

    def synthesize(self, req: VoiceRequest, out_raw: Path) -> dict:
        import math
        import struct
        import wave
        MockPaidProvider.calls.append(req.text)
        words, t, frames = [], 0.0, bytearray()
        for w in req.text.split():
            d = 0.08 + 0.06 * len(w)
            words.append({"text": w, "start": t, "end": t + d, "whitespace": " "})
            for i in range(int(d * 24000)):
                frames += struct.pack("<h", int(8000 * math.sin(2 * math.pi * 220 * i / 24000)))
            frames += b"\x00\x00" * int(0.05 * 24000)
            t += d + 0.05
        with wave.open(str(out_raw), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(bytes(frames))
        return {"words": words, "provider_meta": {"request_id": f"mock-{len(MockPaidProvider.calls)}"}}


class ElevenLabsProvider(Provider):
    """Real adapter (UNTESTED against the live API: no key configured, owner chose local TTS).
    Uses the text-to-speech-with-timestamps endpoint; the key is never passed on a command line."""
    name = "elevenlabs"
    paid = True

    def synthesize(self, req: VoiceRequest, out_raw: Path) -> dict:
        import base64
        import urllib.request
        # The key normally lives in the environment's network proxy, which overwrites this header;
        # STUDIO_ELEVENLABS_VIA_PROXY=1 says so. A key in ELEVENLABS_API_KEY also works.
        key = os.environ.get("ELEVENLABS_API_KEY") or ("proxy-injected" if os.environ.get("STUDIO_ELEVENLABS_VIA_PROXY") == "1" else "")
        if not key:
            raise PaidCallRefused("ElevenLabs key not configured (ELEVENLABS_API_KEY or STUDIO_ELEVENLABS_VIA_PROXY=1)")
        s = dict(req.settings)
        body = json.dumps({"text": req.text, "model_id": req.model or "eleven_multilingual_v2",
                           "voice_settings": {k: v for k, v in s.items() if k in ("stability", "similarity_boost", "style")}}).encode()
        r = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{req.voice}/with-timestamps?output_format=pcm_24000",
            data=body, headers={"xi-api-key": key, "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(r, timeout=120) as resp:  # no automatic retry on ambiguous failures
            rid = resp.headers.get("request-id")
            data = json.loads(resp.read())
        pcm = base64.b64decode(data["audio_base64"])
        import wave
        with wave.open(str(out_raw), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(pcm)
        al = data.get("alignment") or {}
        words = _chars_to_words(al.get("characters", []), al.get("character_start_times_seconds", []),
                                al.get("character_end_times_seconds", []))
        return {"words": words, "provider_meta": {"request_id": rid}}


def _chars_to_words(chars, starts, ends):
    words, cur = [], None
    for c, s, e in zip(chars, starts, ends):
        if c.isspace():
            if cur:
                words.append(cur)
            cur = None
            continue
        if cur is None:
            cur = {"text": c, "start": s, "end": e, "whitespace": " "}
        else:
            cur["text"] += c
            cur["end"] = e
    if cur:
        words.append(cur)
    return words


PROVIDERS = {p.name: p for p in (KokoroProvider(), MockPaidProvider(), ElevenLabsProvider())}


def _rate(path: Path) -> int:
    import wave
    with wave.open(str(path), "rb") as wf:
        return wf.getframerate()


def normalize_wav(src: Path, dst: Path, resample: float = 1.0) -> int:
    """Any input -> 48 kHz mono s16 PCM WAV. Returns sample count (measured from the file).
    resample != 1 reinterprets the source rate (asetrate), raising speed and pitch together."""
    tmp = dst.with_suffix(".tmp.wav")
    af = "aresample=resampler=soxr"
    if abs(resample - 1.0) > 1e-9:
        af = f"asetrate={_rate(src) * resample:.6f}," + af
    subprocess.run([str(tool_path("ffmpeg")), "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", str(SAMPLE_RATE),
                    "-c:a", "pcm_s16le", "-af", af, str(tmp)], check=True)
    os.replace(tmp, dst)
    import wave
    with wave.open(str(dst), "rb") as wf:
        assert wf.getframerate() == SAMPLE_RATE and wf.getnchannels() == 1
        return wf.getnframes()


def cached(req: VoiceRequest) -> dict | None:
    meta = CACHE / req.key() / "meta.json"
    if not meta.exists():
        return None
    m = read_json(meta)
    wav = CACHE / req.key() / "audio_48k.wav"
    if not wav.exists() or sha256_file(wav) != m["audio_sha256"]:
        return None  # corrupt cache entry: treated as a miss, but the files are kept for inspection
    return {**m, "wav": str(wav)}


def synthesize(req: VoiceRequest, approval: dict | None = None) -> dict:
    """Return cached clip metadata or synthesize. Paid providers need an approval covering req.key()."""
    hit = cached(req)
    if hit:
        return {**hit, "cache": "hit"}
    rs = float(dict(req.settings).get("resample", 1.0))
    if not 0.5 <= rs <= 2.0:  # validated before any (possibly paid) provider call
        raise ValueError(f"resample factor out of range: {rs}")
    prov = PROVIDERS[req.provider]
    if prov.paid:
        from studio.approvals import check_paid_item
        check_paid_item(approval, req.key())  # raises PaidCallRefused
    d = CACHE / req.key()
    d.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / "raw.wav"
        t0 = time.time()
        res = prov.synthesize(req, raw)
        raw_copy = d / "source_raw.wav"
        atomic_write_bytes(raw_copy, raw.read_bytes())  # keep the provider's original bytes
    n = normalize_wav(raw_copy, d / "audio_48k.wav", rs)
    words = []
    for w in res["words"]:
        s, e = seconds_to_sample(str(round(w["start"] / rs, 6))), seconds_to_sample(str(round(w["end"] / rs, 6)))
        words.append({"text": w["text"], "start_sample": min(s, n), "end_sample": min(max(e, s), n),
                      "whitespace": w.get("whitespace", " ")})
    meta = {"schema_version": 1, "request": {"provider": req.provider, "model": req.model, "voice": req.voice,
                                             "settings": dict(req.settings), "text": req.text},
            "key": req.key(), "samples": n, "sample_rate": SAMPLE_RATE, "words": words,
            "audio_sha256": sha256_file(d / "audio_48k.wav"), "source_sha256": sha256_file(raw_copy),
            "provider_meta": res.get("provider_meta", {}), "elapsed_s": round(time.time() - t0, 2),
            "approval_id": (approval or {}).get("id"), "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    atomic_write_json(d / "meta.json", meta)
    return {**meta, "wav": str(d / "audio_48k.wav"), "cache": "miss"}
