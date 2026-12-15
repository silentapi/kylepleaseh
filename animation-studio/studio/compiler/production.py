"""Production compiler: authoring (YAML) + audio -> canonical global timeline + baked shot specs.

Audio source modes:
  "actual":   line durations and word timings come from synthesized clips (TTS cache).
  "estimate": storyboard stage only; durations estimated from text, no lip cues (flagged).

Global timeline: shots are laid end to end; shot k starts at sum of previous durations.
All frames are integers; intervals half-open. State events from all shots are applied in
stable (global_frame, priority, id) order; a value change at frame f is visible from f on.
Shot boundaries carry explicit state snapshots (actor transforms + state values).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from studio.common.io import hash_obj
from studio.common.timeline import SAMPLE_RATE, sample_to_frame_floor, samples_per_frame, samples_to_frames_ceil
from studio.compiler.shotspec import build_shot_spec
from studio.cameras.camera import look_at_euler
from studio.schemas.models import Anchor, Production, Shot

LEAD_FRAMES = 6


class CompileError(ValueError):
    pass


@dataclass
class LineTiming:
    id: str
    speaker: str
    text: str
    start: int            # shot-local frame
    frames: int
    samples: int
    words: list[dict]     # [{text, start, end}] shot-local frames
    clip: dict | None     # tts metadata (actual mode)
    cues: list | None = None  # [(local_start, local_end, shape)]


@dataclass
class CompiledShot:
    id: str
    global_start: int
    frames: int
    lines: list[LineTiming]
    spec: dict
    events: list[dict]
    state_snapshot_in: dict
    sounds: list[dict] = field(default_factory=list)


def estimate_samples(text: str) -> int:
    words = max(1, len(text.split()))
    return int((0.42 * words + 0.25) * SAMPLE_RATE)


def _resolve(t, lines: dict[str, LineTiming], what: str) -> int:
    if isinstance(t, int):
        return t
    if isinstance(t, Anchor):
        if t.line not in lines:
            raise CompileError(f"{what}: anchor line {t.line} not placed yet")
        ln = lines[t.line]
        if not ln.words:
            base = ln.start if t.edge == "start" else ln.start + ln.frames
        else:
            if not (-len(ln.words) <= t.word < len(ln.words)):
                raise CompileError(f"{what}: word index {t.word} out of range for line {t.line} ({len(ln.words)} words)")
            w = ln.words[t.word]
            base = w["start"] if t.edge == "start" else w["end"]
        return base + t.offset
    raise CompileError(f"{what}: bad time {t!r}")


def compile_production(prod: Production, shots: list[Shot], audio: dict[str, dict] | None, mode: str,
                       lipsync=None) -> dict:
    """audio: {line_id: tts meta with 'samples' and 'words' (sample offsets)} for mode 'actual'.
    lipsync: callable(line_id, clip) -> rhubarb mouthCues (seconds) or None."""
    if mode not in ("actual", "estimate"):
        raise ValueError(mode)
    fps = prod.fps
    spf = samples_per_frame(fps)
    cast = {c.id: c for c in prod.cast}
    locs = {l.id: l for l in prod.locations}
    state = {c.id: dict(c.initial_state) for c in prod.cast}
    actor_final: dict[str, dict] = {}
    compiled: list[CompiledShot] = []
    g = 0
    all_events = []
    for shot in shots:
        if shot.location not in locs:
            raise CompileError(f"shot {shot.id}: unknown location {shot.location}")
        # ---------------------------------------------------------------- lines
        placed: dict[str, LineTiming] = {}
        prev_end = LEAD_FRAMES
        for ln in shot.lines:
            if ln.speaker != "narrator" and ln.speaker not in cast:
                raise CompileError(f"line {ln.id}: unknown speaker {ln.speaker}")
            if ln.speaker != "narrator" and ln.speaker not in [a.id for a in shot.actors]:
                raise CompileError(f"line {ln.id}: speaker {ln.speaker} is not in shot {shot.id}")
            start = _resolve(ln.at, placed, f"line {ln.id}") if ln.at is not None else prev_end + (ln.gap if placed else 0)
            if mode == "actual":
                if audio is None or ln.id not in audio:
                    raise CompileError(f"line {ln.id}: no synthesized audio (run audio generate)")
                clip = audio[ln.id]
                n = clip["samples"]
                words = [{"text": w["text"], "start": start + sample_to_frame_floor(w["start_sample"], fps),
                          "end": start + max(sample_to_frame_floor(w["start_sample"], fps) + 1,
                                             samples_to_frames_ceil(w["end_sample"], fps))} for w in clip["words"]
                         if any(ch.isalnum() for ch in w["text"])]
                # punctuation tokens are attached to the previous word for captions
                toks = clip["words"]
                for i, w in enumerate(toks):
                    if not any(ch.isalnum() for ch in w["text"]) and words:
                        idx = sum(1 for t in toks[:i] if any(ch.isalnum() for ch in t["text"])) - 1
                        if idx >= 0:
                            words[idx]["text"] += w["text"]
            else:
                clip = None
                n = estimate_samples(ln.text)
                per = samples_to_frames_ceil(n, fps) / max(1, len(ln.text.split()))
                words = [{"text": w, "start": start + int(i * per), "end": start + int((i + 1) * per)}
                         for i, w in enumerate(ln.text.split())]
            lt = LineTiming(ln.id, ln.speaker, ln.text, start, samples_to_frames_ceil(n, fps), n, words, clip)
            if mode == "actual" and lipsync and ln.speaker != "narrator":
                lt.cues = lipsync(ln.id, clip)
            placed[ln.id] = lt
            prev_end = start + lt.frames
        # ---------------------------------------------------------------- resolve times
        acts = [{"id": a.id, "actor": a.actor, "action": a.action, "start": _resolve(a.start, placed, a.id),
                 "duration": a.duration, "params": dict(a.params)} for a in shot.actions]
        evs = [{"id": e.id, "frame": _resolve(e.at, placed, e.id), "priority": e.priority,
                "effects": [ef.model_dump() for ef in e.effects]} for e in shot.events]
        pevs = [{"prop": p.prop, "frame": _resolve(p.at, placed, f"prop {p.prop}"), "type": p.type, "actor": p.actor,
                 "socket": p.socket, "snap": p.snap} for p in shot.prop_events]
        ends = [l.start + l.frames for l in placed.values()] + [a["start"] + a["duration"] for a in acts] + \
               [e["frame"] + 1 for e in evs] + [p["frame"] + 1 for p in pevs]
        n_frames = max([shot.min_frames] + [x + shot.tail for x in ends])
        for t, what in [(a["start"], a["id"]) for a in acts] + [(e["frame"], e["id"]) for e in evs]:
            if t < 0:
                raise CompileError(f"{what}: resolves to negative frame {t} in shot {shot.id}")
        # talk actions from lip cues (speaker's mouth only)
        for lt in placed.values():
            if lt.speaker == "narrator":
                continue
            if lt.cues:
                from studio.audio.lipsync import cues_to_frames
                fr = cues_to_frames(lt.cues, lt.start, lt.samples, fps)
                cues = [[a - lt.start, b - lt.start, v] for a, b, v in fr]
            else:  # estimate mode: simple open/close flap so storyboard stills show talking faces
                cues = [[i, i + 3, "C" if (i // 3) % 2 == 0 else "B"] for i in range(0, lt.frames, 3)]
            acts.append({"id": f"talk_{lt.id}", "actor": lt.speaker, "action": "talk", "start": lt.start,
                         "duration": min(lt.frames, n_frames - lt.start), "params": {"cues": cues}})
        # ---------------------------------------------------------------- actors (continuity)
        actors = []
        snapshot_in = {"state": {k: dict(v) for k, v in state.items()}, "actors": {}}
        for sa in shot.actors:
            if sa.id not in cast:
                raise CompileError(f"shot {shot.id}: unknown actor {sa.id}")
            if sa.start == "continue":
                if sa.id not in actor_final:
                    raise CompileError(f"shot {shot.id}: actor {sa.id} has no previous shot to continue from")
                start = dict(actor_final[sa.id])
            else:
                start = sa.start.model_dump()
            snapshot_in["actors"][sa.id] = start
            actors.append({"id": sa.id, "appearance": cast[sa.id].appearance.model_dump(), "start": start})
        loc = locs[shot.location]
        cam = shot.camera.model_dump(exclude_none=True)
        lights = []
        for L in shot.lights:
            d = L.model_dump()
            tgt = d.pop("target")
            d["rot"] = list(look_at_euler(tuple(d["loc"]), tuple(tgt))) if tgt else [0.0, 0.0, 0.0]
            lights.append(d)
        shot_dict = {"frames": n_frames, "frame_start": g + 1,
                     "environment": {"module": loc.module, "params": {**loc.params, **prod.world.get("env_params", {})}},
                     "markers": dict(shot.markers), "actors": actors,
                     "props": [p.model_dump(exclude_none=True) for p in shot.props],
                     "prop_events": pevs, "actions": acts, "camera": cam, "lights": lights,
                     "world_color": shot.world_color, "world_strength": shot.world_strength,
                     "shakes": [{"frame": e["frame"], "frames": ef["frames"] or 12, "strength": ef["strength"]}
                                for e in evs for ef in e["effects"] if ef["type"] == "camera_shake"]}
        spec = build_shot_spec(shot_dict, prod.seed, fps)
        for aid, fs in spec["final_states"].items():
            actor_final[aid] = {"loc": tuple(fs["loc"]), "yaw_deg": fs["yaw_deg"], "eyes": fs["eyes"], "brows": fs["brows"]}
        for e in evs:
            all_events.append({**e, "global_frame": g + e["frame"], "shot": shot.id})
        compiled.append(CompiledShot(shot.id, g, n_frames, list(placed.values()), spec, evs, snapshot_in))
        # state must be advanced in global order before the next shot's snapshot
        shot_events = sorted([e for e in all_events if e["shot"] == shot.id],
                             key=lambda e: (e["global_frame"], e["priority"], e["id"]))
        for e in shot_events:
            for ef in e["effects"]:
                if ef["type"] in ("increment_state", "set_state"):
                    if ef["actor"] not in state or ef["key"] not in state[ef["actor"]]:
                        raise CompileError(f"event {e['id']}: unknown state {ef['actor']}.{ef['key']}")
                    state[ef["actor"]][ef["key"]] = (state[ef["actor"]][ef["key"]] + ef["amount"]
                                                     if ef["type"] == "increment_state" else ef["value"])
        g += n_frames
    total = g
    # ---------------------------------------------------------------- state timeline (global, per frame)
    timeline = state_timeline(prod, all_events, total)
    # ---------------------------------------------------------------- audio clips + caption words
    clips, words, fxs, pops = [], [], [], []
    for cs in compiled:
        for lt in cs.lines:
            words += [{"text": w["text"], "start": cs.global_start + w["start"], "end": cs.global_start + w["end"],
                       "speaker": lt.speaker} for w in lt.words]
            if lt.clip:
                clips.append({"stem": "narration" if lt.speaker == "narrator" else "dialogue", "path": lt.clip["wav"],
                              "at_sample": (cs.global_start + lt.start) * spf, "line": lt.id})
        for e in cs.events:
            for ef in e["effects"]:
                if ef["type"] == "play_sound":
                    clips.append({"stem": "sfx", "sound": ef["sound"], "gain_db": ef["gain_db"],
                                  "at_sample": (cs.global_start + e["frame"]) * spf, "event": e["id"]})
                elif ef["type"] == "fx":
                    fxs.append({"shot": cs.id, "frame": e["frame"], "global_frame": cs.global_start + e["frame"],
                                "fx": ef["fx"], "actor": ef["actor"], "frames": ef["frames"] or 24,
                                "size": ef["size"], "event": e["id"]})
                elif ef["type"] == "caption":
                    gf = cs.global_start + e["frame"]
                    pops.append({"start": gf, "end": gf + (ef["frames"] or 18), "text": ef["text"],
                                 "color": ef["color"], "event": e["id"]})
    result = {"schema_version": 1, "production": prod.id, "mode": mode, "fps": fps, "total_frames": total,
              "shots": [{"id": c.id, "global_start": c.global_start, "frames": c.frames,
                         "frame_start": c.spec["frame_start"], "spec_hash": hash_obj(c.spec),
                         "lines": [{"id": l.id, "speaker": l.speaker, "text": l.text, "start": l.start, "frames": l.frames,
                                    "clip_key": (l.clip or {}).get("key")} for l in c.lines],
                         "events": c.events, "snapshot_in": c.state_snapshot_in} for c in compiled],
              "state_timeline": timeline, "audio_clips": clips, "caption_words": words,
              "fx": fxs, "pop_captions": pops}
    return {"timeline": result, "specs": {c.id: c.spec for c in compiled}}


def state_timeline(prod: Production, events: list[dict], total: int) -> dict:
    """{actor: {key: [value at global frame f for f in range(total)]}} with stable event order."""
    cur = {c.id: dict(c.initial_state) for c in prod.cast}
    ordered = sorted(events, key=lambda e: (e["global_frame"], e["priority"], e["id"]))
    seen = set()
    for e in ordered:
        if e["id"] in seen:
            raise CompileError(f"duplicate event id {e['id']}")
        seen.add(e["id"])
        if not (0 <= e["global_frame"] < total):
            raise CompileError(f"event {e['id']} at frame {e['global_frame']} outside timeline")
    out = {a: {k: [] for k in ks} for a, ks in cur.items()}
    ei = 0
    for f in range(total):
        while ei < len(ordered) and ordered[ei]["global_frame"] == f:
            for ef in ordered[ei]["effects"]:
                if ef["type"] == "increment_state":
                    cur[ef["actor"]][ef["key"]] += ef["amount"]
                elif ef["type"] == "set_state":
                    cur[ef["actor"]][ef["key"]] = ef["value"]
            ei += 1
        for a, ks in cur.items():
            for k, v in ks.items():
                out[a][k].append(v)
    return out
