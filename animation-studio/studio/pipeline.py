"""Production pipeline stages (deterministic tools; Claude directs, these execute).

Directory: productions/<id>/
  production.yaml storyboard.yaml script.md shots/<shot>.yaml       (authoring, editable)
  compiled/<mode>/timeline.json, specs/<shot>.json                   (canonical, hashed)
  audio/ (mix stems, master), captions/                              (per revision)
  renders/<profile>/<shot>/frame_xxxxx.png + manifest                (resumable)
  composited/<profile>/frame_xxxxx.png                               (labels drawn)
  previews/ output/ reports/ approvals/ state.json
Gates: storyboard approval -> audio; (paid) voice-batch approval -> paid synthesis;
preview approval bound to the exact preview + compiled timeline + final profile -> final render.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

from studio import approvals, state
from studio.common.io import atomic_write_json, hash_obj, read_json, sha256_file
from studio.common.tools import STUDIO_ROOT, tool_path, tool_versions
from studio.schemas.models import Production, Shot, Storyboard, load

PROD_ROOT = STUDIO_ROOT / "productions"
# D-009: AgX Punchy keeps toy colours saturated; 3 shadow rays x 12 steps removes most soft-shadow grain.
LOOK = {"view_transform": "AgX", "look": "AgX - Punchy", "eevee": {"shadow_ray_count": 3, "shadow_step_count": 12}}
PROFILES = {
    "storyboard": {"name": "storyboard", "engine": "EEVEE", "samples": 16, "width": 540, "height": 960, **LOOK},
    "draft": {"name": "draft", "engine": "EEVEE", "samples": 4, "width": 360, "height": 640, **LOOK},
    "preview": {"name": "preview", "engine": "EEVEE", "samples": 8, "width": 540, "height": 960, **LOOK},
    "final": {"name": "final", "engine": "EEVEE", "samples": 16, "width": 1080, "height": 1920, **LOOK},
}
PATTERN = "frame_{frame:05d}.png"


def profile_for(d: Path, name: str) -> dict:
    """Pipeline profile with the production's colour settings (production.yaml `render`) merged in (D-010)."""
    prod = load(Production, d / "production.yaml")
    allowed = {"view_transform", "look", "exposure"}
    extra = {k: v for k, v in prod.render.items() if k in allowed}
    return dict(PROFILES[name], **extra)


def pdir(prod_id: str) -> Path:
    d = PROD_ROOT / prod_id
    if not (d / "production.yaml").exists():
        raise FileNotFoundError(f"no production at {d}")
    return d


def load_all(d: Path) -> tuple[Production, Storyboard, list[Shot]]:
    prod = load(Production, d / "production.yaml")
    sb = load(Storyboard, d / "storyboard.yaml")
    if sb.production != prod.id:
        raise ValueError("storyboard.production does not match production id")
    shots = [load(Shot, d / "shots" / f"{s.shot}.yaml") for s in sb.shots]
    return prod, sb, shots


def authoring_digests(d: Path) -> dict[str, str]:
    files = [d / "production.yaml", d / "storyboard.yaml", d / "script.md"] + sorted((d / "shots").glob("*.yaml"))
    return {str(f.relative_to(d)): sha256_file(f) for f in files if f.exists()}


# ----------------------------------------------------------------------------- audio
def line_requests(prod: Production, shots: list[Shot]):
    from studio.audio.tts import VoiceRequest
    cast = {c.id: c for c in prod.cast}
    reqs = {}
    for s in shots:
        for ln in s.lines:
            v = prod.narrator if ln.speaker == "narrator" else cast[ln.speaker].voice
            if v is None:
                raise ValueError(f"no voice for speaker {ln.speaker}")
            reqs[ln.id] = VoiceRequest(provider=v.provider, voice=v.voice, text=ln.text, model=v.model,
                                       settings=tuple(sorted(v.settings.items())))
    return reqs


def audio_plan(prod_id: str) -> dict:
    d = pdir(prod_id)
    prod, sb, shots = load_all(d)
    approvals.require(prod_id, "storyboard", authoring_digests(d) | board_digests(d))
    from studio.audio.tts import PROVIDERS, cached
    reqs = line_requests(prod, shots)
    items = [{"line_id": lid, "provider": r.provider, "voice": r.voice, "model": r.model, "settings": dict(r.settings),
              "text": r.text, "key": r.key(), "cache_hit": cached(r) is not None, "paid": PROVIDERS[r.provider].paid,
              "chars": len(r.text)} for lid, r in reqs.items()]
    billable = [i for i in items if i["paid"] and not i["cache_hit"]]
    plan = {"schema_version": 1, "production": prod_id, "items": items, "billable_items": len(billable),
            "billable_chars": sum(i["chars"] for i in billable), "estimated_cost": "unknown" if billable else 0}
    plan["digest"] = hash_obj({k: v for k, v in plan.items() if k != "digest"})
    atomic_write_json(d / "audio" / "batch_plan.json", plan)
    state.advance(d, "audio_planned", {"plan_digest": plan["digest"], "billable_items": len(billable)})
    return plan


def audio_generate(prod_id: str, approval_id: str | None = None) -> dict:
    d = pdir(prod_id)
    prod, sb, shots = load_all(d)
    approvals.require(prod_id, "storyboard", authoring_digests(d) | board_digests(d))
    from studio.audio.tts import synthesize
    plan = read_json(d / "audio" / "batch_plan.json")
    reqs = line_requests(prod, shots)
    if {i["key"] for i in plan["items"]} != {r.key() for r in reqs.values()}:
        raise approvals.ApprovalError("batch plan is stale: lines or voices changed; run `studio audio plan` again")
    appr = None
    if plan["billable_items"]:
        recs = [r for r in approvals.list_records(prod_id, "voice_batch") if r["id"] == approval_id]
        if not recs:
            raise approvals.ApprovalError("this batch has billable items: an operator voice_batch approval id is required")
        appr = recs[0]
    out = {}
    for lid, r in reqs.items():
        out[lid] = synthesize(r, approval=appr)
    atomic_write_json(d / "audio" / "lines.json", {k: {kk: vv for kk, vv in v.items()} for k, v in out.items()})
    state.advance(d, "audio_ready", {"lines": len(out), "misses": sum(1 for v in out.values() if v["cache"] == "miss")})
    return {"lines": len(out)}


# ----------------------------------------------------------------------------- compile
def compile_(prod_id: str, mode: str) -> dict:
    from studio.audio.lipsync import rhubarb_cues
    from studio.compiler.production import compile_production
    d = pdir(prod_id)
    prod, sb, shots = load_all(d)
    audio = read_json(d / "audio" / "lines.json") if mode == "actual" else None

    def lips(line_id, clip):
        text = next(l.text for s in shots for l in s.lines if l.id == line_id)
        return rhubarb_cues(clip["wav"], text)["mouthCues"]

    res = compile_production(prod, shots, audio, mode, lipsync=lips if mode == "actual" else None)
    out = d / "compiled" / mode
    for sid, spec in res["specs"].items():
        atomic_write_json(out / "specs" / f"{sid}.json", spec, pretty=False)
    tl = res["timeline"]
    tl["authoring_digests"] = authoring_digests(d)
    tl["tools"] = tool_versions()
    atomic_write_json(out / "timeline.json", tl)
    if mode == "actual":
        state.advance(d, "compiled", {"timeline_hash": hash_obj(tl), "frames": tl["total_frames"]})
    return {"timeline": str(out / "timeline.json"), "frames": tl["total_frames"], "shots": len(res["specs"])}


# ----------------------------------------------------------------------------- render
def render_shots(prod_id: str, mode: str, profile: str, frames: dict[str, list[int]] | None = None) -> dict:
    """Render all (or selected local frames of) shots. Resumable per shot."""
    from studio.rendering.worker import RenderJob, run
    d = pdir(prod_id)
    tl = read_json(d / "compiled" / mode / "timeline.json")
    results = {}
    for s in tl["shots"]:
        spec = read_json(d / "compiled" / mode / "specs" / f"{s['id']}.json")
        fs = spec["frame_start"]
        local = frames.get(s["id"]) if frames else None
        if frames is not None and not local:
            continue
        fl = [fs + k for k in (local if local is not None else range(spec["frames"]))]
        job = RenderJob(job_id=f"{prod_id}.{s['id']}.{profile}", scene_module="shot", scene_spec=spec,
                        profile=profile_for(d, profile), frames=fl, out_dir=str(d / "renders" / f"{profile}_{mode}" / s["id"]),
                        timeout_s=4 * 3600, retries=1, chunk_size=60)
        r = run(job)
        results[s["id"]] = {k: r[k] for k in ("status", "failed")} | {"rendered": len(r["rendered"]),
                                                                        "skipped_valid": len(r["skipped_valid"])}
        if r["status"] != "ok":
            state.record_failure(d, f"render {s['id']}", json.dumps(r["attempts"][-1:]))
            raise RuntimeError(f"render failed for {s['id']}: frames {r['failed'][:10]}")
    return results


def composite(prod_id: str, mode: str, profile: str, frames: dict[str, list[int]] | None = None) -> dict:
    from studio.compositing.overlay import LabelStyle, composite_sequence
    d = pdir(prod_id)
    prod, _, shots = load_all(d)
    shot_by_id = {s.id: s for s in shots}
    tl = read_json(d / "compiled" / mode / "timeline.json")
    out = d / "composited" / f"{profile}_{mode}"
    qa = []
    for s in tl["shots"]:
        spec = read_json(d / "compiled" / mode / "specs" / f"{s['id']}.json")
        if frames is not None and not frames.get(s["id"]):
            continue
        g0 = s["global_start"]
        st_local = {a: {k: v[g0:g0 + s["frames"]] for k, v in ks.items()} for a, ks in tl["state_timeline"].items()}
        in_shot = {a["id"] for a in spec["actors"]}
        defs = [{"actor": c.id, "key": lb.key, "format": lb.format, "tones": [t.model_dump() for t in lb.tones],
                 "roll_frames": lb.roll_frames} for c in prod.cast for lb in c.labels if c.id in in_shot]
        if not shot_by_id[s["id"]].labels_visible:
            defs = []
        sub = dict(spec)
        sel = frames.get(s["id"]) if frames else None
        fxs = [f for f in tl.get("fx", []) if f["shot"] == s["id"]]
        r = composite_sequence(d / "renders" / f"{profile}_{mode}" / s["id"], out, PATTERN, spec["frame_start"], sub,
                               st_local, defs, LabelStyle(style=prod.render.get("label_style", "text")), only=sel,
                               fx=fxs, seed=prod.seed,
                               caption_zone_frac=(0.12, 0.50, 0.88, 0.62) if prod.render.get("caption_style") == "pop"
                               else (0.08, 0.62, 0.92, 0.80))
        qa += [{"shot": s["id"], **q} for q in r["qa"]]
    atomic_write_json(d / "reports" / f"labels_qa_{profile}_{mode}.json", {"issues": qa})
    return {"dir": str(out), "label_issues": len(qa)}


# ----------------------------------------------------------------------------- sound + captions + assembly
def sfx_path(sound_id: str) -> Path:
    from studio.audio import synth
    from studio.audio.mix import write_wav
    from studio.audio.chant import CHANT_VERSION
    ver = CHANT_VERSION if sound_id.startswith("chant") else synth.GENERATOR_VERSION
    p = STUDIO_ROOT / ".cache" / "sfx" / f"{sound_id.replace(':', '_')}_g{ver}.wav"
    if not p.exists():
        name, *args = sound_id.split(":")
        gen = synth.GENERATORS.get(name)
        if name == "fart":
            a = gen(args[0] if args else "classic", int(args[1]) if len(args) > 1 else 0)
        elif name == "chant":  # chant:<reps>:<seed> -> crowd of local TTS voices chanting HUSS on a beat
            from studio.audio.chant import chant
            a = chant("Huss!", int(args[0]) if args else 3, int(args[1]) if len(args) > 1 else 0)
        elif name in ("huss", "crowd_huss"):  # huss:<reps>:<seed>
            a = gen(int(args[0]) if args else 3, int(args[1]) if len(args) > 1 else 0)
        else:
            a = gen(seed=int(args[0]) if args else 0)
        write_wav(p, a)
    return p


def bed_path(name: str, seconds: float, seed: int) -> Path:
    from studio.audio import synth
    from studio.audio.mix import write_wav
    p = STUDIO_ROOT / ".cache" / "sfx" / f"bed_{name}_{seconds:.3f}_{seed}_g{synth.GENERATOR_VERSION}.wav"
    if not p.exists():
        write_wav(p, synth.GENERATORS[name](seconds, seed=seed))
    return p


def mix_and_captions(prod_id: str, mode: str = "actual") -> dict:
    from studio.audio.captions import Word, write_captions
    from studio.audio.mix import mix
    d = pdir(prod_id)
    prod, _, shots = load_all(d)
    tl = read_json(d / "compiled" / mode / "timeline.json")
    spf = 1600
    n = tl["total_frames"] * spf
    clips = []
    for c in tl["audio_clips"]:
        if c["stem"] == "sfx":
            clips.append({"stem": "sfx", "path": str(sfx_path(c["sound"])), "at_sample": c["at_sample"],
                          "gain_db": c.get("gain_db", 0.0) - 4.0})
        else:
            clips.append({"stem": c["stem"], "path": c["path"], "at_sample": c["at_sample"], "gain_db": 0.0})
    shot_by_id = {s.id: s for s in shots}
    for s in tl["shots"]:
        amb = shot_by_id[s["id"]].ambience
        if amb:
            secs = s["frames"] / 30
            clips.append({"stem": "ambience", "path": str(bed_path(amb, secs, prod.seed)), "at_sample": s["global_start"] * spf,
                          "gain_db": -6.0, "fade_in": 480, "fade_out": 480})
    if prod.music:
        m = prod.music
        clips.append({"stem": "music", "path": str(bed_path(m["generator"], tl["total_frames"] / 30, prod.seed)),
                      "at_sample": 0, "gain_db": m.get("gain_db", -10.0)})
    rev = hash_obj(tl)[:12]
    out = d / "audio" / f"mix_{mode}_{rev}"
    rep = mix(n, clips, out)
    from studio.audio.captions import CaptionStyle, pop_style
    words = [Word(w["text"], w["start"], w["end"], w["speaker"]) for w in tl["caption_words"]]
    cst = pop_style() if prod.render.get("caption_style") == "pop" else CaptionStyle()
    cap = write_captions(words, d / "captions" / f"{mode}_{rev}", 1080, 1920, 30, cst, tl.get("pop_captions", []))
    return {"mix": rep, "captions": cap, "rev": rev}


def assemble(prod_id: str, mode: str, profile: str, mixres: dict, out_name: str) -> dict:
    from studio.audio.captions import FONT_DIR
    from studio.validation.video import validate_video
    d = pdir(prod_id)
    tl = read_json(d / "compiled" / mode / "timeline.json")
    pr = PROFILES[profile]
    frames_dir = d / "composited" / f"{profile}_{mode}"
    out = d / ("output" if profile == "final" else "previews") / out_name
    out.parent.mkdir(parents=True, exist_ok=True)
    ass = mixres["captions"]["ass"]
    tmp = out.with_suffix(".tmp.mp4")
    cmd = [str(tool_path("ffmpeg")), "-v", "error", "-y", "-framerate", "30", "-start_number", "1",
           "-i", str(frames_dir / "frame_%05d.png"), "-i", mixres["mix"]["master"],
           "-vf", f"ass={ass}:fontsdir={FONT_DIR}", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18" if profile == "final" else "21", "-pix_fmt", "yuv420p", "-r", "30", "-fps_mode", "cfr",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(tmp)]
    subprocess.run(cmd, check=True)
    tmp.replace(out)
    rep = validate_video(str(out), pr["width"], pr["height"], 30, tl["total_frames"], expect_audio=True)
    rep["command"] = cmd
    rep["sha256"] = sha256_file(out)
    atomic_write_json(d / "reports" / f"{out.stem}.validation.json", {k: v for k, v in rep.items() if k != "probe"} |
                      {"probe_streams": [{k: s.get(k) for k in ("codec_name", "width", "height", "r_frame_rate",
                                                                   "pix_fmt", "sample_rate", "nb_read_frames")}
                                         for s in rep["probe"]["streams"]]})
    return {"video": str(out), "validation": rep["status"], "errors": rep["errors"], "sha256": rep["sha256"]}


# ----------------------------------------------------------------------------- storyboard
def board_dir(d: Path) -> Path:
    return d / "previews" / "storyboard"


def board_digests(d: Path) -> dict[str, str]:
    b = board_dir(d)
    return {str(p.relative_to(d)): sha256_file(p) for p in sorted(b.glob("*.png"))} if b.exists() else {}


def storyboard(prod_id: str) -> dict:
    """Compile with estimated timing; render one representative still per shot; build the board sheet."""
    from PIL import Image, ImageDraw, ImageFont
    d = pdir(prod_id)
    prod, sb, shots = load_all(d)
    res = compile_(prod_id, "estimate")
    tl = read_json(d / "compiled" / "estimate" / "timeline.json")
    pick = {}
    for s, sbs in zip(tl["shots"], sb.shots):
        default = (s["lines"][0]["start"] + 8) if s["lines"] else s["frames"] // 2
        f = sbs.still_frame if sbs.still_frame is not None else default
        pick[s["id"]] = [min(s["frames"] - 1, max(0, f))]
    render_shots(prod_id, "estimate", "storyboard", pick)
    composite(prod_id, "estimate", "storyboard", pick)
    b = board_dir(d)
    b.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(STUDIO_ROOT / "assets/fonts/Anton-Regular.ttf"), 22)
    small = ImageFont.truetype(str(STUDIO_ROOT / "assets/fonts/Anton-Regular.ttf"), 17)
    tiles = []
    for i, (s, sh, sbs) in enumerate(zip(tl["shots"], shots, sb.shots)):
        spec_fs = s["frame_start"]
        src = d / "composited" / "storyboard_estimate" / PATTERN.format(frame=spec_fs + pick[s["id"]][0])
        still = Image.open(src).convert("RGB")
        still.save(b / f"{i + 1:02d}_{s['id']}.png")
        tile = Image.new("RGB", (still.width, still.height + 210), (22, 22, 26))
        tile.paste(still, (0, 0))
        dr = ImageDraw.Draw(tile)
        dr.text((12, still.height + 8), f"{i + 1}. {s['id']}  ~{s['frames'] / 30:.1f}s  (still @ local frame {pick[s['id']][0]})", font=font, fill=(255, 214, 60))
        y = still.height + 40
        import textwrap
        for txt in [sbs.beat] + [f"{l['speaker'].upper()}: {l['text']}" for l in s["lines"]]:
            for wl in textwrap.wrap(txt, 52)[:3]:
                if y > tile.height - 20:
                    break
                dr.text((12, y), wl, font=small, fill=(235, 235, 235))
                y += 21
        tiles.append(tile)
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    tw, th = tiles[0].size
    sheet = Image.new("RGB", (cols * tw, rows * th), (10, 10, 12))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
    sheet.save(b / "board_sheet.png")
    dig = authoring_digests(d) | board_digests(d)
    atomic_write_json(d / "reports" / "storyboard_digests.json", dig)
    state.advance(d, "storyboard_ready", {"digest": hash_obj(dig), "est_seconds": tl["total_frames"] / 30})
    return {"sheet": str(b / "board_sheet.png"), "shots": len(tiles), "est_seconds": round(tl["total_frames"] / 30, 1),
            "digests": dig}


# ----------------------------------------------------------------------------- preview / final
def preview(prod_id: str) -> dict:
    from studio.validation.contact_sheet import contact_sheet
    d = pdir(prod_id)
    state.require_at_least(d, "audio_ready")
    approvals.require(prod_id, "storyboard", authoring_digests(d) | board_digests(d))
    c = compile_(prod_id, "actual")
    rr = render_shots(prod_id, "actual", "preview")
    cp = composite(prod_id, "actual", "preview")
    mx = mix_and_captions(prod_id, "actual")
    av = assemble(prod_id, "actual", "preview", mx, f"preview_{mx['rev']}.mp4")
    tl = read_json(d / "compiled" / "actual" / "timeline.json")
    items = []
    for s in tl["shots"]:
        fs = s["frame_start"]
        for k in sorted({0, s["frames"] // 2, s["frames"] - 1} | {e["frame"] for e in s["events"] if e["frame"] < s["frames"]}):
            items.append((f"{s['id']} f{fs + k}", str(d / "composited" / "preview_actual" / PATTERN.format(frame=fs + k))))
    sheet = contact_sheet(items, d / "reports" / f"contact_preview_{mx['rev']}.png", cols=6, tile_w=180)
    if av["validation"] == "ok":
        state.advance(d, "preview_ready", {"video": av["video"], "sha256": av["sha256"], "timeline": hash_obj(tl)})
    return {"compile": c, "render": rr, "labels": cp, "mix_loudness": mx["mix"]["loudness"]["after"], "video": av,
            "contact_sheet": str(sheet)}


def preview_digests(d: Path, video: Path) -> dict[str, str]:
    tl = read_json(d / "compiled" / "actual" / "timeline.json")
    return {"preview_video": sha256_file(video), "timeline": hash_obj(tl), "final_profile": hash_obj(profile_for(d, "final"))}


def final(prod_id: str, preview_video: str) -> dict:
    d = pdir(prod_id)
    approvals.require(prod_id, "preview", preview_digests(d, Path(preview_video)))
    render_shots(prod_id, "actual", "final")
    composite(prod_id, "actual", "final")
    mx = mix_and_captions(prod_id, "actual")
    av = assemble(prod_id, "actual", "final", mx, f"{prod_id}_final.mp4")
    if av["validation"] == "ok":
        state.advance(d, "final_rendered", {"video": av["video"], "sha256": av["sha256"]})
        state.advance(d, "validated", {"report": f"reports/{prod_id}_final.validation.json"})
    return av
