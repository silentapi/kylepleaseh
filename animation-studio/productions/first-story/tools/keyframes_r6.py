"""Key-scene stills for script rev 6 (owner request, D-027): one rendered frame per big moment, with badges, FX,
captions and day cards composited, plus a contact sheet keyed to the voice-read timeline. Not the storyboard gate:
a look/feel check to read along with `previews/voice_r6_full_read.m4a` and to find what needs fixing.

Run from the studio root:  python productions/first-story/tools/keyframes_r6.py [scene ...]
"""
import json
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from studio.compiler.shotspec import build_shot_spec
from studio.compositing.fx import draw_fx
from studio.compositing.overlay import LabelStyle, draw_labels, labels_for_frame
from studio.pipeline import PROFILES
from studio.rendering.worker import RenderJob, run

P = Path(__file__).resolve().parents[1]
OUT = P / "previews" / "keyframes_r6"
FONT = str(ROOT / "assets/fonts/Anton-Regular.ttf")
PROD = yaml.safe_load(open(P / "production.yaml"))
BADGE = PROD["cast"][0]["labels"][0]
TOY = {"head": "round", "finish": "plastic", "face": "toy"}
SKIN = (0.95, 0.62, 0.38)  # linear; lit ~sRGB (235,190,150) (D-019)
LOOK = dict(view_transform="Standard", look="None", exposure=-0.1)  # D-019 grade
ENV_DAY = {"palette": "candy_town", "sun_energy": 3.5, "sun_rot_deg": (42, -20), "sky": (0.05, 0.28, 0.95), "sky_height": 1400}

BASE = {c["id"]: c["appearance"] for c in PROD["cast"]}
APP = {
    "pip": dict(BASE["pip"], skin=SKIN, shirt=(1.0, 0.36, 0.0)),
    "dot": dict(BASE["dot"], skin=SKIN),
    "bigsby": dict(BASE["bigsby"], skin=(0.92, 0.58, 0.40), hair={"style": "tall_hat", "color": [0.05, 0.05, 0.06]}, hat_text="1,000,000"),
    "bigsby_bare": dict(BASE["bigsby"], skin=(0.92, 0.58, 0.40), hair={"style": "flat", "color": [0.55, 0.55, 0.58]}),
    "grandma": dict(BASE["nana"]),
    "bunt": BASE["bunt"], "gus": BASE["gus"], "rio": BASE["rio"],
    "baker": dict(BASE["gus"], shirt=(0.97, 0.97, 0.95), hair={"style": "cap", "color": [0.97, 0.97, 0.95]}),
}
COUNT = {"pip": 0, "dot": 3310, "bigsby": 0, "bigsby_bare": 0, "grandma": 50000, "bunt": 4201, "gus": 77005,
         "rio": 12880, "baker": 23400}


def A(aid, loc, yaw=0, app=None, count=None, badge=True, **over):
    ap = dict(APP[app or aid], **TOY, **over)
    return {"id": aid, "appearance": ap, "start": {"loc": tuple(loc), "yaw_deg": yaw},
            "_count": COUNT.get(app or aid, 0) if count is None else count, "_badge": badge}


def act(aid, action, start=0, dur=40, **params):
    return {"id": f"{aid}_{action}_{start}", "actor": aid, "action": action, "start": start, "duration": dur, "params": params}


def sign(pid, loc, size, color, text, text_color=(0.08, 0.08, 0.1), rot=(0, 0, 0), emit=0.0):
    return {"id": pid, "kind": "sign", "size": size, "center": (0, 0, size[2] / 2), "color": color, "loc": loc,
            "rot": rot, "text": text, "text_color": text_color, "emit": emit}


def box(pid, loc, size, color, rot=(0, 0, 0), emit=0.0):
    return {"id": pid, "kind": "box", "size": size, "center": (0, 0, size[2] / 2), "color": color, "loc": loc, "rot": rot, "emit": emit}


def cyl(pid, loc, r, h, color, emit=0.0):
    return {"id": pid, "kind": "cylinder", "radius": r, "height": h, "color": color, "loc": loc, "emit": emit}


LOW = dict(eye=(0.25, -2.3, 0.75), target=(0.1, 1.0, 1.45), lens=24, dof_fstop=4.0)  # two-shots
CLOSE = dict(eye=(0.2, -1.35, 1.0), target=(0.05, 1.0, 1.6), lens=24, dof_fstop=3.2)  # reference: waist-up, low


def cam(eye, target, lens=24, f=4.0):
    return dict(eye=eye, target=target, lens=lens, dof_fstop=f)


SCENES = {}


def scene(sid, shot, actors, camera, env=None, props=(), actions=(), fx=(), caption=None, card=None, big=None,
          frame=20, world=(0.3, 0.5, 1.0), strength=0.35, lights=(), note="", xo=0.0, prof=None):
    SCENES[sid] = dict(xo=xo, prof=prof or {}, shot=shot, actors=actors, camera=camera, env=env or ENV_DAY, props=list(props), actions=list(actions),
                       fx=list(fx), caption=caption, card=card, big=big, frame=frame, world=world, strength=strength,
                       lights=list(lights), note=note)


def huss(aid, size=1.6, frame=14, ev="h"):
    return {"fx": "huss_cloud", "actor": aid, "frame": frame, "frames": 26, "size": size, "event": ev}


# --------------------------------------------------------------------------------------------- the scenes
scene("k01_town", "sh01_town",
      [A("bunt", (-1.9, 1.6, 0), 15), A("gus", (1.8, 1.4, 0), -15), A("rio", (0.1, 2.6, 0), 0), A("grandma", (-0.6, 0.6, 0), 10)],
      cam((0.0, -3.6, 0.85), (0.0, 1.5, 1.7), 22), xo=-9.0, note="hook: every head has a number")
scene("k03_except", "sh03_except",
      [A("pip", (0.0, 1.0, 0), 0), A("gus", (-1.5, 2.2, 0), 20), A("rio", (1.5, 2.3, 0), -20)],
      dict(LOW, eye=(0.2, -1.9, 0.8)), xo=4.5, actions=[act("pip", "expression", eyes="squint", brows="angry"), act("pip", "lean", pitch_deg=10),
                    act("pip", "cheer", rate_hz=3.0)],
      fx=[huss("pip", 1.4, 10)], caption="HUSS!", note="meme hook: everybody's huge, except Pip (red 0)")
scene("k04_goldfish", "sh04_zero",
      [A("pip", (-0.4, 1.0, 0), 10)],
      CLOSE, xo=31.5, props=[box("stand", (0.45, 0.9, 0), (0.35, 0.35, 1.0), (1.0, 0.55, 0.75)),
                  cyl("bowl", (0.45, 0.9, 1.0), 0.2, 0.3, (0.6, 0.88, 1.0)),
                  box("fish", (0.45, 0.68, 1.12), (0.16, 0.03, 0.1), (1.0, 0.45, 0.05)),
                  sign("fishbadge", (0.45, 0.85, 1.42), (0.3, 0.03, 0.16), (0.1, 0.75, 0.3), "40", (1, 1, 1))],
      actions=[act("pip", "expression", eyes="half", brows="skeptical"), act("pip", "look_at", target=(0.45, 0.8, 1.2))],
      note="goldfish badge is a sign prop placeholder (labels only exist for actors)")
scene("k06_mayor", "sh06_mayor",
      [A("bigsby", (0.0, 1.3, 0), 0, badge=False)],
      cam((0.1, -1.5, 1.0), (0.0, 1.3, 2.05), 24), xo=-18.0, actions=[act("bigsby", "cheer", rate_hz=1.5),
                                                          act("bigsby", "expression", brows="raised")],
      fx=[{"fx": "sparkle", "actor": "bigsby", "frame": 0, "frames": 60, "size": 0.8, "event": "sp"}],
      note="number painted on the tall hat; real badge hidden while the hat is on")
scene("k07_rule", "sh07_rule",
      [A("bigsby", (-0.45, 1.2, 0), 15, badge=False)],
      LOW, xo=13.5, props=[sign("banished", (0.75, 1.5, 0), (1.0, 0.08, 0.6), (0.98, 0.95, 0.9), "BANISHED\nAT 12 ->", (0.85, 0.05, 0.05)),
                  box("post", (0.75, 1.56, 0), (0.07, 0.07, 1.4), (0.45, 0.3, 0.2))],
      actions=[act("bigsby", "point", target=(0.75, 1.5, 1.7), hand="l"), act("bigsby", "expression", eyes="squint", brows="angry")],
      note="the rule; mountain arrow sign")
scene("k08_birthday", "sh08_birthday",
      [A("pip", (0.45, 1.0, 0), -15)],
      CLOSE, xo=-4.5, props=[sign("calendar", (-0.45, 1.1, 1.0), (0.55, 0.05, 0.65), (0.98, 0.98, 0.98), "SATURDAY\n12!", (0.85, 0.05, 0.05))],
      actions=[act("pip", "expression", eyes="wide", brows="sad"), act("pip", "look_at", target=(-0.45, 1.1, 1.3))],
      note="the deadline")
scene("k11_dot", "sh11_dot",
      [A("dot", (0.0, 1.0, 0), 0), A("pip", (1.1, 2.2, 0), -30)],
      dict(CLOSE, eye=(0.2, -1.6, 1.0)), xo=22.5, actions=[act("dot", "point", target=(0.3, -2.0, 1.0)), act("dot", "expression", eyes="squint", brows="raised"),
                    act("dot", "talk", cues=[[0, 40, "D"]]), act("pip", "expression", eyes="half", brows="sad")],
      caption="BROKEN", note="'Your butt is broken.'")
scene("k12_grandma", "sh12_grandma",
      [A("grandma", (0.25, 1.1, 0.0), -10)],
      CLOSE, xo=-22.5, props=[box("bench_seat", (-0.55, 1.2, 0), (0.9, 0.5, 0.42), (1.0, 0.78, 0.1)),
                  sign("reserved", (-0.55, 1.45, 0.42), (0.9, 0.08, 0.34), (1.0, 0.78, 0.1), "RESERVED", (0.35, 0.2, 0.02))],
      actions=[act("grandma", "expression", eyes="closed", brows="raised"), act("grandma", "lean", pitch_deg=-6)],
      note="Grandma's advice (standing in front of her bench: no sit action yet)")
scene("k15_beans", "sh15_beans",
      [A("pip", (0.0, 1.0, 0), 0)],
      CLOSE, xo=9.0, props=[cyl("can", (-0.33, 0.95, 1.05), 0.07, 0.16, (0.85, 0.15, 0.1))],
      actions=[act("pip", "pose_arm", hand="r", pitch_deg=-110), act("pip", "expression", eyes="squint", brows="angry")],
      fx=[huss("pip", 1.3, 8)], caption="HUSS!", card="MONDAY", note="training montage; sweatband not built yet")
scene("k19_window", "sh19_window",
      [A("bigsby", (0.0, 3.2, 0), 0, badge=False), A("pip", (1.1, 0.6, 0), -40)],
      cam((0.6, -1.6, 1.2), (0.3, 3.0, 1.75), 26),
      env=dict(ENV_DAY, time="golden", sun_energy=0.25, sky=(0.02, 0.03, 0.12)),
      props=[box("wall_l", (-1.25, 2.6, 0), (1.3, 0.2, 3.0), (0.55, 0.75, 1.0)),
             box("wall_r", (1.25, 2.6, 0), (1.3, 0.2, 3.0), (0.55, 0.75, 1.0)),
             box("wall_b", (0.0, 2.6, 0), (1.2, 0.2, 1.0), (0.55, 0.75, 1.0)),
             box("wall_t", (0.0, 2.6, 2.6), (1.2, 0.2, 0.4), (0.55, 0.75, 1.0)),
             box("frame_b", (0.0, 2.48, 0.98), (1.25, 0.08, 0.06), (1, 1, 1)),
             box("room", (0.0, 4.2, 0), (3.0, 0.2, 3.0), (0.95, 0.7, 0.35)),
             cyl("brush", (-0.32, 3.0, 1.55), 0.015, 0.35, (0.9, 0.7, 0.1))],
      lights=[{"id": "lamp", "type": "POINT", "loc": (0.6, 3.4, 2.3), "energy": 260, "color": (1.0, 0.75, 0.4), "radius": 0.3}],
      actions=[act("bigsby", "pose_arm", hand="r", pitch_deg=-120, roll_deg=-20), act("bigsby", "expression", eyes="squint"),
               act("pip", "expression", eyes="wide", brows="raised")],
      card="FRIDAY NIGHT", world=(0.1, 0.12, 0.3), strength=0.25, note="the clue: painting the number on his hat")
CROWD = [A("bunt", (-2.4, 4.0, 0), 160), A("gus", (-1.2, 4.6, 0), 175), A("rio", (1.2, 4.6, 0), -175),
         A("grandma", (2.4, 4.0, 0), -160), A("dot", (-0.6, 3.6, 0), 170)]
scene("k22_ten", "sh22_ten",
      [A("pip", (0.0, 1.6, 0.45), 0), A("bigsby", (1.0, 1.0, 0), -35, badge=False),
       A("bunt", (-1.9, 3.4, 0), 10), A("gus", (-0.9, 3.8, 0), 5), A("baker", (1.0, 3.9, 0), -5), A("rio", (2.0, 3.5, 0), -10),
       A("dot", (-1.4, 2.2, 0), 15)],
      cam((0.2, -1.7, 0.9), (0.2, 1.6, 2.0), 22), env=dict(ENV_DAY, plaza=True),
      props=[box("stage", (0.0, 1.6, 0), (1.5, 1.1, 0.45), (0.85, 0.25, 0.65)),
             sign("banner", (0.0, 5.5, 4.3), (3.2, 0.06, 0.65), (1.0, 0.85, 0.1), "BANISHING DAY", (0.5, 0.05, 0.05))],
      actions=[act("bigsby", "point", target=(0.0, 1.6, 1.8), hand="r"), act("bigsby", "expression", eyes="squint", brows="angry"),
               act("pip", "expression", eyes="wide", brows="sad"), act("dot", "expression", eyes="half", brows="sad")],
      big="10", card="SATURDAY", note="climax: the countdown")
scene("k23_push", "sh23_push",
      [A("pip", (0.0, 1.0, 0), 0)],
      cam((0.1, -1.0, 1.75), (0.0, 1.0, 1.7), 26, 2.8), xo=-27.0,
      actions=[act("pip", "expression", eyes="closed", brows="angry"), act("pip", "wiggle", start=0, dur=40, amp_deg=4)],
      big="3", note="straining; glasses fog not built yet")
scene("k30_reveal", "sh30_zero",
      [A("bigsby", (0.0, 1.2, 0), 0, app="bigsby_bare"), A("dot", (-1.1, 1.5, 0), 25)],
      dict(CLOSE, eye=(-0.1, -1.6, 1.0), target=(-0.3, 1.2, 1.55)), xo=-13.5, props=[sign("hat_held", (-0.72, 1.05, 0.95), (0.36, 0.3, 0.55), (0.05, 0.05, 0.06), "1,000,000", (1.0, 0.8, 0.05))],
      actions=[act("bigsby", "expression", eyes="wide", brows="sad"), act("dot", "pose_arm", hand="l", pitch_deg=-70),
               act("dot", "expression", eyes="wide", brows="raised")],
      caption="ZERO", note="twist: under the hat, a real 0")
scene("k32_turn", "sh32_turn",
      [A("bigsby", (-0.35, 0.3, 0), 180, app="bigsby_bare"), A("bunt", (-1.4, 2.6, 0), 170), A("gus", (-0.4, 2.9, 0), 180),
       A("rio", (0.6, 2.8, 0), 185), A("baker", (1.6, 2.5, 0), 195), A("dot", (0.15, 2.2, 0), 180)],
      cam((0.35, -1.6, 1.15), (0.0, 2.6, 1.6), 22), env=dict(ENV_DAY, plaza=True),
      actions=[act(a, "point", target=(-0.35, 0.3, 1.6)) for a in ("bunt", "gus", "rio", "baker", "dot")]
      + [act(a, "expression", eyes="angry", brows="angry") for a in ("bunt", "gus", "rio", "baker", "dot")],
      caption="BANISH!", note="over the mayor's shoulder; his real 0 over his head")
scene("k34_blast", "sh34_blast",
      [A("pip", (0.0, 1.0, 0), 0, count=1000001), A("grandma", (-1.5, 2.2, 0), 20), A("bigsby", (1.4, 2.4, 0), -20, app="bigsby_bare")],
      dict(LOW, eye=(0.2, -1.9, 0.85)), xo=18.0, actions=[act("pip", "expression", eyes="closed", brows="raised"), act("pip", "cheer"),
                    act("grandma", "expression", eyes="wide", brows="raised"), act("bigsby", "expression", eyes="wide", brows="sad")],
      fx=[huss("pip", 2.4, 6, "b1"), huss("pip", 2.0, 12, "b2"), huss("pip", 1.7, 16, "b3"),
          {"fx": "confetti", "actor": "pip", "frame": 0, "frames": 60, "size": 1.0, "event": "cf"}],
      caption="1,000,001", note="payoff; Grandma's wig flying not built yet")
scene("k36_rules", "sh36_rules",
      [A("pip", (-0.6, 1.0, 0), 20, count=1000001, hair={"style": "tall_hat", "color": [0.05, 0.05, 0.06]}, hat_text="BOSS"),
       A("bigsby", (0.7, 1.4, 0), -20, app="bigsby_bare")],
      dict(LOW, eye=(0.1, -1.9, 0.85)), xo=27.0, actions=[act("pip", "point", target=(0.7, 1.4, 1.2), hand="l"), act("pip", "expression", eyes="half", brows="raised"),
                    act("bigsby", "hop", hops=2, height=0.25), act("bigsby", "expression", eyes="squint", brows="sad")],
      fx=[huss("bigsby", 1.2, 10)], caption="HUSS!", note="ending: Pip coaches the mayor (squat action not built; hop used)")


# style test B (D-027): the reference's shot grammar + path-traced lighting
CROWD_ST = [A("bunt", (-1.6, 4.5, 0), 10), A("gus", (1.3, 5.5, 0), -10), A("rio", (-0.9, 8.0, 0), 5),
            A("grandma", (1.9, 7.0, 0), -15), A("baker", (0.4, 11.0, 0), 0)]
for tag, prof in (("eevee", {}), ("cycles", {"engine": "CYCLES", "samples": 96, "denoise": True})):
    scene(f"kB_close_{tag}", "sh03_except",
          [A("pip", (0.0, 1.0, 0), 0)] + CROWD_ST,
          cam((0.15, 0.05, 1.05), (0.0, 1.0, 1.75), 18, 2.2), xo=4.5, prof=prof, world=(0.45, 0.65, 1.0), strength=1.0,
          env=dict(ENV_DAY, sun_energy=4.0, length=120),
          actions=[act("pip", "expression", eyes="squint", brows="angry"), act("pip", "lean", pitch_deg=12),
                   act("pip", "pose_arm", hand="l", pitch_deg=-35, roll_deg=25), act("pip", "pose_arm", hand="r", pitch_deg=-35, roll_deg=-25)],
          note="style test B")


# --------------------------------------------------------------------------------------------- render + composite
def glow(img):
    g = img.filter(ImageFilter.GaussianBlur(16))
    img = Image.blend(img, ImageChops.screen(img, g), 0.22)
    return ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.10)).enhance(1.03)


def text_box(d, xy, text, size, fill, stroke=(0, 0, 0), sw=None):
    f = ImageFont.truetype(FONT, size)
    b = d.textbbox((0, 0), text, font=f)
    d.text((xy[0] - (b[2] - b[0]) / 2 - b[0], xy[1] - (b[3] - b[1]) / 2 - b[1]), text, font=f, fill=fill,
           stroke_width=sw if sw is not None else max(2, size // 12), stroke_fill=stroke)


def overlays(img, sc):
    w, h = img.size
    d = ImageDraw.Draw(img)
    if sc["card"]:
        f = ImageFont.truetype(FONT, int(w * 0.07))
        b = d.textbbox((0, 0), sc["card"], font=f)
        pw, ph = b[2] - b[0] + w * 0.08, b[3] - b[1] + w * 0.05
        x0, y0 = (w - pw) / 2, h * 0.09
        d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=ph / 2, fill=(255, 255, 255))
        text_box(d, (w / 2, y0 + ph / 2), sc["card"], int(w * 0.07), (30, 30, 40), sw=0)
    if sc["big"]:
        text_box(d, (w * 0.82, h * 0.30), sc["big"], int(w * 0.22), (255, 60, 60), (255, 255, 255), int(w * 0.012))
    if sc["caption"]:
        text_box(d, (w / 2, h * 0.66), sc["caption"], int(w * 0.13), (255, 224, 40))
    return img


def render(sid, sc):
    n = max([sc["frame"] + 1] + [a["start"] + a["duration"] for a in sc["actions"]])
    xo = sc["xo"]

    def X(v):
        return (v[0] + xo, *v[1:]) if isinstance(v, (list, tuple)) and len(v) == 3 else v
    actors = [{**{k: v for k, v in a.items() if not k.startswith("_")}, "start": {**a["start"], "loc": X(a["start"]["loc"])}}
              for a in sc["actors"]]
    props = [{**p, "loc": X(p["loc"])} for p in sc["props"]]
    acts = [{**a, "params": {k: X(v) for k, v in a["params"].items()}} for a in sc["actions"]]
    camera = {**{k: X(v) if k in ("eye", "target") else v for k, v in sc["camera"].items()}, "clip_end": 2000}
    lights = [{**L, "loc": X(L["loc"])} for L in sc["lights"]]
    shot = {"frames": n, "environment": {"module": "suburb", "params": sc["env"]}, "markers": {}, "actors": actors,
            "props": props, "prop_events": [], "actions": acts, "camera": camera,
            "world_color": sc["world"], "world_strength": sc["strength"], "lights": lights}
    spec = build_shot_spec(shot, seed=2027)
    prof = {**PROFILES["storyboard"], **LOOK, **sc.get("prof", {})}
    k = sc["frame"]
    raw = OUT / "raw" / sid
    r = run(RenderJob(job_id=f"kf6.{sid}", scene_module="shot", scene_spec=spec, profile=prof,
                      frames=[spec["frame_start"] + k], out_dir=str(raw), timeout_s=1800, retries=0, chunk_size=1))
    if r["status"] != "ok":
        raise RuntimeError(f"{sid}: {r['status']} {r['attempts'][-1]}")
    src = sorted(raw.glob("*.png"))[-1]
    img = glow(Image.open(src).convert("RGB"))
    for f in sc["fx"]:
        draw_fx(img, f, k, spec, 2027)
    st = {a["id"]: {"count": [a["_count"]] * n} for a in sc["actors"]}
    defs = [{"actor": a["id"], "key": "count", "format": BADGE["format"], "tones": BADGE["tones"], "roll_frames": 0}
            for a in sc["actors"] if a["_badge"]]
    draw_labels(img, labels_for_frame(k, spec, st, defs, *img.size, LabelStyle(style="pill")), LabelStyle(style="pill"), None)
    img = overlays(img, sc)
    img.save(OUT / f"{sid}.png")
    return r["attempts"][-1].get("frame_seconds")


def sheet():
    tl = {t["shot"]: t for t in json.load(open(P / "audio/voice_r6_timeline.json"))}
    lines = {s: (sp, t) for s, sp, t, _, _ in json.load(open(P / "audio/script_r6_lines.json"))}
    tiles = []
    f1, f2 = ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 19)
    import textwrap
    for sid, sc in SCENES.items():
        p = OUT / f"{sid}.png"
        if not p.exists():
            continue
        im = Image.open(p).convert("RGB")
        im = im.resize((450, int(450 * im.height / im.width)))
        tile = Image.new("RGB", (im.width, im.height + 150), (20, 20, 24))
        tile.paste(im, (0, 0))
        d = ImageDraw.Draw(tile)
        t = tl.get(sc["shot"], {}).get("start_s", 0)
        d.text((10, im.height + 6), f"{int(t // 60)}:{t % 60:04.1f}  {sc['shot']}", font=f1, fill=(255, 214, 60))
        sp, tx = lines[sc["shot"]]
        y = im.height + 42
        for wl in textwrap.wrap(f"{ {'pip': 'PIP', 'dot': 'DOT', 'bigsby': 'MAYOR'}[sp] }: {tx}", 44)[:4]:
            d.text((10, y), wl, font=f2, fill=(235, 235, 235))
            y += 24
        tiles.append(tile)
    cols = 4
    tw, th = tiles[0].size
    sh = Image.new("RGB", (cols * tw, ((len(tiles) + cols - 1) // cols) * th), (10, 10, 12))
    for i, t in enumerate(tiles):
        sh.paste(t, ((i % cols) * tw, (i // cols) * th))
    sh.save(OUT / "keyframes_sheet.png")
    return OUT / "keyframes_sheet.png"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    todo = sys.argv[1:] or list(SCENES)
    for sid in todo:
        print(sid, render(sid, SCENES[sid]), flush=True)
    print(sheet())
