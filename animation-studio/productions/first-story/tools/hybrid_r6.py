"""Hybrid shot pipeline for script rev 6 (D-028): Blender blockout per shot (staging, cast, camera, badge anchors) ->
AI re-render of the blockout (Higgsfield, owner-funded D-020/D-028) -> our compositor adds badges, FX, captions.

  python productions/first-story/tools/hybrid_r6.py layout [shot ...]   # raw blockouts + anchors.json + sheet
  python productions/first-story/tools/hybrid_r6.py prompts             # prompts.json for the AI re-render
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keyframes_r6 as K  # noqa: E402  (helpers: A, act, sign, box, cyl, cam, ENV_DAY ...)
from keyframes_r6 import A, act, box, cam, cyl, sign  # noqa: E402

from studio.compiler.shotspec import build_shot_spec  # noqa: E402
from studio.compositing.overlay import LabelStyle, labels_for_frame  # noqa: E402
from studio.pipeline import PROFILES  # noqa: E402
from studio.rendering.worker import RenderJob, run  # noqa: E402

P = K.P
OUT = P / "previews" / "hybrid_r6"
STYLE = ("Re-render this exact frame as a polished, high-end 3D animated short in the style of a blocky toy-avatar game "
         "(Roblox-like R6 characters). Keep exactly the same composition, camera angle, characters, poses, clothing "
         "colours, hair, glasses, hats and positions. Keep the characters blocky: rectangular torso, rectangular arms "
         "and legs, rounded-cylinder head with a simple printed toy face. Upgrade the rendering: smooth glossy plastic "
         "materials with subtle bevels, soft global illumination, ambient occlusion and contact shadows, gentle bloom, "
         "bright saturated colours, rich detailed set dressing, shallow depth of field. Do not add any floating numbers, "
         "badges, captions or new text; keep existing sign text exactly as written. ")
SHOTS = {}


def shot(sid, line, actors, camera, prompt, env=None, props=(), actions=(), xo=0.0, world=(0.3, 0.5, 1.0),
         strength=0.35, lights=(), frame=20, reuse=None):
    if any(p["id"] == "ceiling" for p in props):  # interiors: ceiling blocks the sun, add a soft room light
        lights = list(lights) + [{"id": "room_key", "type": "POINT", "loc": (0.3, -0.6, 2.6), "energy": 140,
                                  "color": (1.0, 0.95, 0.88), "radius": 1.0}]
    SHOTS[sid] = dict(line=line, actors=actors, camera=camera, prompt=prompt, env=env or K.ENV_DAY, props=list(props),
                      actions=list(actions), xo=xo, world=world, strength=strength, lights=list(lights), frame=frame,
                      reuse=reuse)


def room(back=(1.0, 0.85, 0.6), side=(0.95, 0.75, 0.55), floor=(0.75, 0.5, 0.32), depth=2.6, half=2.0):
    """Interior blockout: floor, back wall and side walls in front of the street (camera sits inside)."""
    return [box("floor", (0, 0.5, 0.0), (2 * half + 0.4, 6.0, 0.03), floor),
            box("wall_b", (0, depth, 0), (2 * half + 0.4, 0.2, 3.4), back),
            box("wall_l", (-half, 0.0, 0), (0.2, 6.0, 3.4), side),
            box("wall_r", (half, 0.0, 0), (0.2, 6.0, 3.4), side),
            box("ceiling", (0, 0.5, 3.0), (2 * half + 0.4, 6.0, 0.1), (0.98, 0.97, 0.94))]


def window(x, z, y=2.48, w=0.9, h=0.8, color=(0.55, 0.8, 1.0)):
    return [box(f"win_{x}", (x, y, z), (w, 0.04, h), color, emit=0.4), box(f"winf_{x}", (x, y - 0.02, z - 0.05), (w + 0.1, 0.05, 0.08), (1, 1, 1))]


ECU = lambda z=1.72, y=0.15, x=0.05, lens=28: cam((x, y, z), (0.0, 1.0, z), lens, 2.4)   # face fills frame
MCU = lambda z=1.55, y=-0.6, x=0.1, lens=24: cam((x, y, z), (0.0, 1.0, z + 0.05), lens, 3.0)  # chest up, badge visible
CLOSE, LOW = K.CLOSE, K.LOW
NIGHT = dict(K.ENV_DAY, time="golden", sun_energy=0.25, sky=(0.02, 0.03, 0.12))
PLAZA = dict(K.ENV_DAY, plaza=True)
CROWD_BACK = [A("bunt", (-1.9, 3.4, 0), 10), A("gus", (-0.8, 3.9, 0), 5), A("baker", (0.9, 4.0, 0), -5),
              A("rio", (2.0, 3.5, 0), -10)]
STAGE = [box("stage", (0.0, 1.6, 0), (2.2, 1.3, 0.55), (0.85, 0.25, 0.65)),
         sign("banner", (0.0, 6.0, 3.6), (3.4, 0.06, 0.7), (1.0, 0.85, 0.1), "BANISHING DAY", (0.6, 0.05, 0.05))]
HUSS_FX = "Bright green cartoon fart puffs burst out behind him. "

# ------------------------------------------------------------------------------------------------- the shots
shot("s01_town", "sh01_town",
     [A("bunt", (-1.2, 1.4, 0), 25), A("gus", (1.3, 2.4, 0), -20), A("rio", (-0.4, 4.5, 0), 5),
      A("grandma", (1.6, 6.5, 0), -10), A("baker", (-1.5, 8.5, 0), 15), A("dot", (0.6, 10.5, 0), 0)],
     cam((0.1, -2.6, 0.7), (0.0, 6.0, 1.9), 18, 5.0), xo=-9.0,
     prompt="A busy sunny suburban street receding into the distance, colourful houses on both sides, neighbours "
            "standing along the sidewalk, blue sky with puffy clouds.")
shot("s02_fart", "sh02_bunt",
     [A("bunt", (0.0, 1.0, 0), 10)], MCU(), xo=-4.5,
     actions=[act("bunt", "expression", eyes="closed", brows="raised"), act("bunt", "lean", pitch_deg=-8)],
     prompt="A woman on a sunny street with a relieved, satisfied face; a small green cartoon fart puff floats behind her.")
shot("s03_huge", "sh03_except",
     [A("gus", (-0.9, 1.3, 0), 15), A("rio", (0.0, 1.6, 0), 0), A("grandma", (0.95, 1.3, 0), -15)],
     cam((0.1, -1.8, 1.0), (0.0, 1.5, 1.75), 22, 4.0), xo=13.5,
     actions=[act(a, "expression", eyes="half", brows="raised") for a in ("gus", "rio", "grandma")],
     prompt="Three proud, smug neighbours standing shoulder to shoulder on a sunny suburban street, chests puffed out.")
shot("s03_pip", "sh03_except",
     [A("pip", (0.0, 1.0, 0), 0), A("gus", (-1.5, 2.2, 0), 20), A("rio", (1.5, 2.3, 0), -20)],
     dict(LOW, eye=(0.2, -1.9, 0.8)), xo=4.5,
     actions=[act("pip", "expression", eyes="squint", brows="angry"), act("pip", "lean", pitch_deg=10), act("pip", "cheer", rate_hz=3.0)],
     prompt="(already re-rendered: C_hybrid_k03)", reuse="style_tests/C_hybrid_k03.png")
shot("s04_fish", "sh04_zero",
     [A("pip", (-0.6, 1.3, 0), -55)], cam((0.3, -0.55, 1.3), (0.25, 1.0, 1.25), 24, 2.8),
     props=room() + window(0.6, 1.4) + [box("stand", (0.45, 0.9, 0), (0.4, 0.4, 1.0), (1.0, 0.55, 0.75)),
                                        cyl("bowl", (0.45, 0.9, 1.0), 0.2, 0.3, (0.6, 0.88, 1.0)),
                                        box("fish", (0.45, 0.7, 1.12), (0.16, 0.03, 0.1), (1.0, 0.45, 0.05))],
     actions=[act("pip", "expression", eyes="half", brows="skeptical"), act("pip", "look_at", target=(0.45, 0.8, 1.2))],
     prompt="Inside a cozy living room. The boy stares flatly at a round glass goldfish bowl with a smug orange goldfish, "
            "on a pink stand.")
shot("s05_hall", "sh05_runs",
     [A("gus", (-1.0, 3.0, 0), 20), A("bunt", (1.1, 3.3, 0), -20)],
     cam((0.0, -2.5, 0.6), (0.0, 8.0, 3.2), 18, 6.0), env=PLAZA,
     props=[box("hall", (0, 8.5, 0), (6.0, 2.5, 4.2), (0.98, 0.95, 0.88)),
            box("roof", (0, 8.5, 4.2), (6.4, 2.7, 0.5), (0.95, 0.75, 0.2)),
            cyl("dome", (0, 8.5, 4.7), 1.2, 1.2, (1.0, 0.8, 0.15)),
            box("steps", (0, 7.0, 0), (4.0, 0.8, 0.35), (0.9, 0.9, 0.9))] +
           [cyl(f"col{i}", (x, 7.2, 0.35), 0.18, 3.8, (1, 1, 1)) for i, x in enumerate((-2.2, -1.1, 0, 1.1, 2.2))],
     prompt="A grand, gaudy town hall with white columns, a shiny gold dome, red carpet and gold flags, on a sunny town square.")
shot("s06_mayor", "sh06_mayor",
     [A("bigsby", (0.0, 1.3, 0), 0, badge=False)], cam((0.1, -1.5, 0.9), (0.0, 1.3, 2.1), 22, 4.0), xo=-18.0,
     actions=[act("bigsby", "cheer", rate_hz=1.5), act("bigsby", "expression", brows="raised")],
     prompt="Low hero angle on the smug mayor in a green suit and gold bowtie, wearing a very tall black top hat with "
            "'1,000,000' painted in gold on the front. Gold confetti and sparkles in the air.")
shot("s07_rule", "sh07_rule",
     [A("bigsby", (-0.45, 1.2, 0), 15, badge=False)], LOW, xo=13.5,
     props=[sign("banished", (0.75, 1.5, 0), (1.0, 0.08, 0.6), (0.98, 0.95, 0.9), "ZERO AT 12?\nBANISHED", (0.85, 0.05, 0.05)),
            box("post", (0.75, 1.56, 0), (0.07, 0.07, 1.4), (0.45, 0.3, 0.2))],
     actions=[act("bigsby", "point", target=(0.75, 1.5, 1.7), hand="l"), act("bigsby", "expression", eyes="squint", brows="angry")],
     prompt="The stern mayor in his tall black top hat points at a big official wooden notice sign.")
shot("s07_banish", "sh07_rule",
     [A("rio", (0.2, 3.0, 0), 180)], cam((0.0, -1.2, 1.2), (0.0, 6.0, 1.3), 22, 5.0), xo=36.0,
     props=[box("suitcase", (0.55, 2.95, 0.3), (0.35, 0.15, 0.3), (0.6, 0.35, 0.15)),
            sign("bye", (-1.3, 4.5, 0), (1.1, 0.08, 0.55), (0.95, 0.85, 0.2), "TOWN LIMIT\nBYE!", (0.1, 0.1, 0.1)),
            box("signpost", (-1.3, 4.56, 0), (0.07, 0.07, 1.6), (0.45, 0.3, 0.2))],
     actions=[act("rio", "expression", eyes="sad", brows="sad")],
     prompt="Seen from behind, a lonely kid carrying a small brown suitcase trudges out of town past a 'TOWN LIMIT' sign, "
            "the road leading off into empty hills, grey rain cloud overhead.")
shot("s08_cal", "sh08_birthday",
     [A("pip", (0.55, 1.0, 0), -25)], cam((-0.15, -1.4, 1.1), (-0.1, 1.5, 1.5), 24, 3.2),
     props=room(back=(0.55, 0.75, 1.0), side=(0.5, 0.7, 0.95)) +
           [sign("calendar", (-0.45, 2.45, 1.0), (0.6, 0.05, 0.7), (0.98, 0.98, 0.98), "SATURDAY\n12!", (0.85, 0.05, 0.05))],
     actions=[act("pip", "expression", eyes="wide", brows="sad"), act("pip", "look_at", target=(-0.45, 2.4, 1.3))],
     prompt="The boy's bedroom with posters and a bed. He looks nervously at a wall calendar with Saturday circled in red.")
shot("s09_clench", "sh09_problem",
     [A("pip", (0.0, 1.0, 0), 0)], MCU(1.5, -0.3),
     props=room(back=(0.55, 0.75, 1.0), side=(0.5, 0.7, 0.95)),
     actions=[act("pip", "expression", eyes="closed", brows="angry"), act("pip", "lean", pitch_deg=8)],
     prompt="In his bedroom the boy clenches and strains, fists balled, face scrunched, cheeks red, big sweat drops flying.")
shot("s10_dot", "sh10_sister",
     [A("dot", (0.0, 1.2, 0), 0)], MCU(1.5, -0.6),
     props=room(back=(0.75, 0.95, 0.6), side=(0.7, 0.9, 0.55)) + [box("couch", (0, 1.6, 0), (1.8, 0.7, 0.55), (0.9, 0.3, 0.35)),
                                                             box("couchb", (0, 1.95, 0.55), (1.8, 0.2, 0.55), (0.9, 0.3, 0.35))],
     actions=[act("dot", "expression", eyes="half", brows="neutral"), act("dot", "pose_arm", hand="r", pitch_deg=-75)],
     prompt="In the living room, his big sister lounges in front of a red couch, scrolling her phone with a bored deadpan "
            "face, not looking up.")
shot("s11_broken", "sh11_dot",
     [A("dot", (0.0, 1.0, 0), 0)], MCU(1.55, -0.4),
     props=room(back=(0.75, 0.95, 0.6), side=(0.7, 0.9, 0.55)),
     actions=[act("dot", "point", target=(0.3, -2.0, 1.0)), act("dot", "expression", eyes="squint", brows="raised"),
              act("dot", "talk", cues=[[0, 40, "D"]])],
     prompt="The sister points straight at the camera, teasing smirk, mouth open mid-sentence, in the living room.")
shot("s12_grandma", "sh12_grandma",
     [A("grandma", (0.15, 1.1, 0.0), -10)], CLOSE,
     props=room(back=(1.0, 0.8, 0.85), side=(0.95, 0.75, 0.8)) + window(-0.9, 1.4) +
           [box("chair", (0.15, 1.6, 0), (1.0, 0.7, 0.5), (0.55, 0.3, 0.6)), box("chairb", (0.15, 1.95, 0.5), (1.0, 0.2, 0.8), (0.55, 0.3, 0.6)),
            cyl("lamp", (-1.2, 1.9, 0), 0.06, 1.6, (0.9, 0.75, 0.3))],
     lights=[{"id": "lamp", "type": "POINT", "loc": (-1.1, 1.6, 1.9), "energy": 120, "color": (1.0, 0.8, 0.5), "radius": 0.3}],
     actions=[act("grandma", "expression", eyes="closed", brows="raised"), act("grandma", "lean", pitch_deg=-6)],
     prompt="Grandma in her cozy flowery living room holds a cup of tea, giving a calm, wise, knowing smile, warm lamp light.")
shot("s13_notime", "sh13_notime",
     [A("pip", (0.0, 1.0, 0), 0)], MCU(1.5, -0.5),
     props=room(back=(0.55, 0.75, 1.0), side=(0.5, 0.7, 0.95)) + [cyl("clock", (-0.36, 0.85, 1.15), 0.12, 0.08, (0.9, 0.1, 0.1))],
     actions=[act("pip", "pose_arm", hand="r", pitch_deg=-85), act("pip", "expression", eyes="wide", brows="sad")],
     prompt="In his bedroom the boy holds up a ringing red alarm clock, panicking, eyes wide.")
shot("s14_train", "sh14_train",
     [A("pip", (0.0, 1.0, 0), 0)], dict(LOW, eye=(0.2, -1.9, 0.8)), xo=40.5,
     env=dict(K.ENV_DAY, time="golden", sun_energy=2.5, sky=(0.95, 0.55, 0.3)),
     actions=[act("pip", "cheer", rate_hz=2.0), act("pip", "expression", eyes="squint", brows="angry")],
     prompt="Sunrise training montage on the front lawn: the boy wears a red sweatband and does fierce jumping jacks, "
            "orange sunrise sky, determined face.")
shot("s15_beans", "sh15_beans",
     [A("pip", (0.0, 1.2, 0), 0)], MCU(1.45, -0.5),
     props=room(back=(1.0, 0.95, 0.55), side=(0.95, 0.9, 0.5)) + [box("table", (0, 0.75, 0), (1.6, 0.8, 0.8), (0.75, 0.5, 0.3)),
                                                             cyl("can", (-0.3, 0.75, 0.8), 0.08, 0.18, (0.85, 0.15, 0.1)),
                                                             cyl("bowl", (0.25, 0.7, 0.8), 0.15, 0.08, (1, 1, 1))],
     actions=[act("pip", "pose_arm", hand="r", pitch_deg=-110), act("pip", "expression", eyes="squint", brows="angry")],
     prompt="At the kitchen table the boy, in a red sweatband, shovels baked beans into his mouth straight from a big can, "
            "a bowl of beans in front of him." )
shot("s17_tight", "sh17_tighter",
     [A("pip", (0.0, 1.0, 0), 0)], cam((0.1, -1.3, 0.9), (0.0, 1.0, 1.4), 22, 3.0), xo=40.5,
     actions=[act("pip", "lean", pitch_deg=20), act("pip", "expression", eyes="closed", brows="angry")],
     prompt="On the front lawn the boy, in a red sweatband, crouches and strains as hard as he can, face bright red, "
            "veins popping, sweat flying, nothing happening.")
shot("s19_night", "sh19_window",
     [A("pip", (0.4, 0.7, 0), -70), A("bigsby", (-0.8, 3.4, 0), 10, badge=False)],
     cam((1.4, -1.6, 1.1), (-0.2, 2.5, 1.6), 22, 4.0), env=NIGHT,
     props=[box("wall_l", (-1.85, 2.6, 0), (1.3, 0.2, 3.2), (0.55, 0.75, 1.0)), box("wall_r", (0.65, 2.6, 0), (1.3, 0.2, 3.2), (0.55, 0.75, 1.0)),
            box("wall_b", (-0.6, 2.6, 0), (1.2, 0.2, 1.0), (0.55, 0.75, 1.0)), box("wall_t", (-0.6, 2.6, 2.6), (1.2, 0.2, 0.6), (0.55, 0.75, 1.0)),
            box("room", (0.0, 4.4, 0), (4.0, 0.2, 3.2), (0.95, 0.7, 0.35))],
     lights=[{"id": "lamp", "type": "POINT", "loc": (-0.3, 3.5, 2.3), "energy": 260, "color": (1.0, 0.75, 0.4), "radius": 0.3}],
     actions=[act("pip", "cheer", rate_hz=2.0), act("pip", "expression", eyes="half", brows="neutral")],
     world=(0.1, 0.12, 0.3), strength=0.25,
     prompt="Night on a quiet street. The boy in a red sweatband jogs past the brightly lit window of a big house; inside "
            "the warm room the mayor stands with his back half turned.")
shot("s19_paint", "sh19_window",
     [A("bigsby", (0.0, 3.2, 0), 0, badge=False)], cam((0.3, -0.6, 1.5), (0.0, 3.2, 1.9), 30, 4.0), env=NIGHT,
     props=[box("wall_l", (-1.25, 2.6, 0), (1.3, 0.2, 3.2), (0.55, 0.75, 1.0)), box("wall_r", (1.25, 2.6, 0), (1.3, 0.2, 3.2), (0.55, 0.75, 1.0)),
            box("wall_b", (0.0, 2.6, 0), (1.2, 0.2, 1.0), (0.55, 0.75, 1.0)), box("wall_t", (0.0, 2.6, 2.6), (1.2, 0.2, 0.6), (0.55, 0.75, 1.0)),
            box("room", (0.0, 4.4, 0), (3.0, 0.2, 3.2), (0.95, 0.7, 0.35)), cyl("brush", (-0.32, 3.0, 1.55), 0.015, 0.35, (0.9, 0.7, 0.1))],
     lights=[{"id": "lamp", "type": "POINT", "loc": (0.6, 3.4, 2.3), "energy": 260, "color": (1.0, 0.75, 0.4), "radius": 0.3}],
     actions=[act("bigsby", "pose_arm", hand="r", pitch_deg=-120, roll_deg=-20), act("bigsby", "expression", eyes="squint")],
     world=(0.1, 0.12, 0.3), strength=0.25,
     prompt="Seen through a window at night: inside a warm lamp-lit room, the mayor in his green suit holds a small "
            "paintbrush and secretly paints the gold '1,000,000' onto the front of his tall black top hat, sneaky face, "
            "a can of gold paint nearby.")
shot("s19_why", "sh19b_why",
     [A("pip", (0.0, 1.0, 0), 0)], ECU(1.7, 0.1), env=NIGHT, xo=4.5,
     lights=[{"id": "glow", "type": "POINT", "loc": (-0.9, 0.2, 2.0), "energy": 90, "color": (1.0, 0.75, 0.4), "radius": 0.3}],
     actions=[act("pip", "expression", eyes="squint", brows="skeptical")], world=(0.1, 0.12, 0.3), strength=0.25,
     prompt="Night close-up of the boy's face, one eyebrow raised, deeply suspicious squint, warm window light on one "
            "side of his face, dark blue night behind.")
shot("s21_crowd", "sh21_saturday",
     [A("bigsby", (0.0, 1.6, 0.55), 180, badge=False)] + [A("bunt", (-1.6, -0.2, 0), 180), A("gus", (-0.5, -0.5, 0), 180),
                                                         A("rio", (0.6, -0.3, 0), 180), A("grandma", (1.6, -0.1, 0), 180),
                                                         A("dot", (-1.0, 0.6, 0), 175), A("baker", (1.1, 0.7, 0), 185)],
     cam((0.3, -3.6, 3.0), (0.0, 2.0, 1.4), 20, 6.0), env=PLAZA, props=STAGE,
     prompt="High wide shot of the packed town square: the whole town crowds in front of a pink stage with a yellow "
            "'BANISHING DAY' banner, bunting, balloons and food stalls, the mayor in his tall hat on stage.")
shot("s21_baker", "sh21_saturday",
     [A("baker", (0.0, 1.2, 0), -10)], MCU(1.5, -0.7), env=PLAZA,
     props=[box("cart", (0.65, 1.0, 0), (0.8, 0.6, 0.9), (0.95, 0.2, 0.2)), box("popbox", (0.65, 1.0, 0.9), (0.7, 0.5, 0.5), (1.0, 0.95, 0.7))],
     actions=[act("baker", "expression", eyes="open", brows="raised"), act("baker", "pose_arm", hand="l", pitch_deg=-80)],
     prompt="At the festival, a cheerful baker in a white chef hat sells popcorn from a red-and-white striped popcorn "
            "cart, holding up a striped bag of popcorn, bunting and balloons behind him.")
shot("s22_ten", "sh22_ten",
     [A("bigsby", (0.0, 1.6, 0.55), 0, badge=False)], cam((0.2, -0.4, 0.9), (0.0, 1.6, 2.4), 20, 4.0), env=PLAZA, props=STAGE,
     actions=[act("bigsby", "point", target=(0.0, -1.0, 0.8), hand="r"), act("bigsby", "expression", eyes="squint", brows="angry")],
     prompt="Low worm's-eye angle up at the mayor on the pink stage, pointing down at the camera with a mean grin, tall "
            "black top hat, yellow banner and blue sky behind him.")
shot("s23_push", "sh23_push",
     [A("pip", (0.0, 1.0, 0), 0)], ECU(1.7, 0.15), env=PLAZA,
     actions=[act("pip", "expression", eyes="closed", brows="angry"), act("pip", "wiggle", start=0, dur=40, amp_deg=4)],
     prompt="Extreme close-up of the boy straining with all his might, face bright red, his red glasses completely fogged "
            "up white, sweat drops, festival crowd blurred behind.")
shot("s24_count", "sh24_count",
     [A("bigsby", (0.0, 1.2, 0), 0, badge=False)], MCU(1.85, -0.3), env=PLAZA,
     actions=[act("bigsby", "pose_arm", hand="r", pitch_deg=-150), act("bigsby", "expression", eyes="squint", brows="angry"),
              act("bigsby", "talk", cues=[[0, 40, "D"]])],
     prompt="The mayor on stage shouts a countdown, holding three fingers up high, gloating, tall black top hat, festival behind.")
shot("s26_yell", "sh26_yell",
     [A("pip", (0.0, 1.0, 0), 0)], dict(LOW, eye=(0.1, -1.6, 0.8)), env=PLAZA,
     actions=[act("pip", "point", target=(0.3, 4.0, 3.0), hand="r"), act("pip", "expression", eyes="wide", brows="angry"),
              act("pip", "talk", cues=[[0, 40, "D"]])],
     prompt="The boy yells at the top of his lungs and points up toward the stage, mouth wide open, festival crowd behind.")
shot("s27_no", "sh27_no",
     [A("bigsby", (0.0, 1.0, 0), 0, badge=False)], MCU(1.9, -0.3), env=PLAZA,
     actions=[act("bigsby", "pose_arm", hand="l", pitch_deg=-160), act("bigsby", "pose_arm", hand="r", pitch_deg=-160),
              act("bigsby", "expression", eyes="wide", brows="sad"), act("bigsby", "talk", cues=[[0, 40, "D"]])],
     prompt="The panicked mayor clutches his tall black top hat down onto his head with both hands, shouting 'No!', sweating.")
shot("s28_dot", "sh28_sister",
     [A("dot", (0.0, 1.0, 0), 0)], dict(LOW, eye=(0.1, -1.6, 0.8)), env=PLAZA,
     actions=[act("dot", "pose_arm", hand="l", pitch_deg=-60, roll_deg=30), act("dot", "pose_arm", hand="r", pitch_deg=-60, roll_deg=-30),
              act("dot", "expression", eyes="squint", brows="angry")],
     prompt="The sister cracks her knuckles with a fierce, determined glare, heroic low angle, festival crowd behind her.")
shot("s29_grab", "sh29_grab",
     [A("bigsby", (0.35, 1.3, 0), -20, badge=False), A("dot", (-0.55, 1.0, 0.25), 25)],
     cam((0.0, -1.7, 1.2), (0.0, 1.2, 1.9), 22, 4.0), env=PLAZA, props=STAGE[1:],
     actions=[act("dot", "pose_arm", hand="r", pitch_deg=-165), act("dot", "expression", eyes="squint", brows="angry"),
              act("bigsby", "expression", eyes="wide", brows="sad")],
     prompt="On the stage the sister leaps up beside the shocked mayor, her hand reaching for his tall black top hat.")
shot("s30_wet", "sh30_zero",
     [A("dot", (0.0, 1.0, 0), 0, badge=False)], MCU(1.3, -0.4), env=PLAZA,
     props=[sign("hat_held", (0.0, 0.7, 0.95), (0.45, 0.35, 0.6), (0.05, 0.05, 0.06), "1,000,000", (1.0, 0.8, 0.05))],
     actions=[act("dot", "pose_arm", hand="l", pitch_deg=-60), act("dot", "pose_arm", hand="r", pitch_deg=-60),
              act("dot", "expression", eyes="wide", brows="raised")],
     prompt="Close on the tall black top hat in the sister's hands: the gold '1,000,000' paint is still wet, dripping and "
            "smearing onto her fingers.")
shot("s30_zero", "sh30_zero",
     [A("bigsby", (0.0, 1.2, 0), 0, app="bigsby_bare"), A("dot", (-1.1, 1.5, 0), 25)],
     dict(CLOSE, eye=(-0.1, -1.6, 1.0), target=(-0.3, 1.2, 1.55)), xo=-13.5,
     props=[sign("hat_held", (-0.72, 1.05, 0.95), (0.36, 0.3, 0.55), (0.05, 0.05, 0.06), "1,000,000", (1.0, 0.8, 0.05))],
     actions=[act("bigsby", "expression", eyes="wide", brows="sad"), act("dot", "pose_arm", hand="l", pitch_deg=-70),
              act("dot", "expression", eyes="wide", brows="raised")],
     prompt="(already re-rendered: C_hybrid_k30)", reuse="style_tests/C_hybrid_k30.png")
shot("s31_gasp", "sh31_why",
     [A("bunt", (-1.3, 1.6, 0), 15), A("gus", (-0.3, 2.0, 0), 5), A("rio", (0.8, 1.7, 0), -10), A("grandma", (1.7, 2.4, 0), -20),
      A("baker", (-2.0, 2.8, 0), 20)],
     cam((0.1, -0.5, 1.2), (0.0, 1.8, 1.8), 22, 4.0), env=PLAZA,
     actions=[act(a, "expression", eyes="wide", brows="raised") for a in ("bunt", "gus", "rio", "grandma", "baker")] +
             [act(a, "talk", cues=[[0, 40, "D"]]) for a in ("bunt", "gus", "rio", "grandma", "baker")],
     prompt="The festival crowd gasps in shock, mouths wide open, hands on cheeks, staring toward the stage.")
shot("s32_turn", "sh32_turn",
     [A("bigsby", (-0.35, 0.3, 0), 180, app="bigsby_bare"), A("bunt", (-1.4, 2.6, 0), 170), A("gus", (-0.4, 2.9, 0), 180),
      A("rio", (0.6, 2.8, 0), 185), A("baker", (1.6, 2.5, 0), 195), A("dot", (0.15, 2.2, 0), 180)],
     cam((0.35, -1.6, 1.15), (0.0, 2.6, 1.6), 22), env=PLAZA,
     actions=[act(a, "point", target=(-0.35, 0.3, 1.6)) for a in ("bunt", "gus", "rio", "baker", "dot")] +
             [act(a, "expression", eyes="angry", brows="angry") for a in ("bunt", "gus", "rio", "baker", "dot")],
     prompt="Over the bald mayor's shoulder: the angry crowd, led by the sister, all point at him, furious faces.")
shot("s33_relax", "sh33_relax",
     [A("pip", (0.0, 1.0, 0), 0)], MCU(1.55, -0.6), env=PLAZA,
     actions=[act("pip", "expression", eyes="closed", brows="raised")],
     prompt="The boy alone at the edge of the crowd, eyes closed, a calm peaceful smile, shoulders dropped, a warm "
            "golden sunbeam on him, everyone in the blurred background looking away.")
shot("s34_blast", "sh34_blast",
     [A("pip", (0.0, 1.0, 0), 0), A("grandma", (-1.5, 2.2, 0), 20), A("bigsby", (1.4, 2.4, 0), -20, app="bigsby_bare"),
      A("gus", (-0.6, 3.4, 0), 10), A("rio", (0.7, 3.6, 0), -10)],
     dict(LOW, eye=(0.2, -2.1, 0.85)), env=PLAZA,
     actions=[act("pip", "expression", eyes="closed", brows="raised"), act("grandma", "expression", eyes="wide", brows="raised"),
              act("bigsby", "expression", eyes="wide", brows="sad")],
     prompt="The town square at the festival: the boy stands calmly in the middle, eyes closed; behind him Grandma and the "
            "bald mayor turn to look, crowd behind.")
shot("s35_number", "sh35_number",
     [A("pip", (0.0, 1.0, 0), 0)], cam((0.1, -1.3, 1.0), (0.0, 1.0, 2.3), 22, 3.0), env=PLAZA,
     actions=[act("pip", "look_at", target=(0.0, 1.0, 3.5)), act("pip", "expression", eyes="wide", brows="raised")],
     prompt="Low angle: the boy looks straight up in amazement, glasses askew, hair smoking, green haze drifting, "
            "confetti falling, blue sky.")
shot("s36_rules", "sh36_rules",
     [A("pip", (-0.55, 1.6, 0.55), 15, hair={"style": "tall_hat", "color": [0.05, 0.05, 0.06]}),
      A("bigsby", (0.75, 0.9, 0), -20, app="bigsby_bare")],
     cam((0.1, -1.8, 0.9), (0.0, 1.4, 1.8), 22, 4.0), env=PLAZA, props=STAGE,
     actions=[act("pip", "point", target=(0.75, 0.9, 1.0), hand="l"), act("pip", "expression", eyes="half", brows="raised"),
              act("bigsby", "expression", eyes="squint", brows="sad")],
     prompt="The boy now wears the tall black top hat and stands on the stage like the boss, pointing down at the "
            "nervous bald mayor below him.")
shot("s36_train", "sh36_rules",
     [A("bigsby", (0.0, 1.0, 0), 0, app="bigsby_bare")], cam((0.1, -1.3, 0.9), (0.0, 1.0, 1.4), 22, 3.0), xo=40.5,
     actions=[act("bigsby", "lean", pitch_deg=20), act("bigsby", "expression", eyes="closed", brows="angry")],
     prompt="On the front lawn the bald mayor, now wearing a red sweatband, crouches and strains with a bright red face, "
            "sweat flying; a coach's whistle lies on the grass.")
shot("s37_dot", "sh37_button",
     [A("dot", (0.0, 1.0, 0), 0)], MCU(1.55, -0.4), xo=40.5,
     actions=[act("dot", "pose_arm", hand="r", pitch_deg=-75), act("dot", "expression", eyes="half", brows="neutral"),
              act("dot", "talk", cues=[[0, 40, "D"]])],
     prompt="On the front lawn the sister glances up from her phone with a flat, deadpan, unimpressed face, mid-sentence.")


# ------------------------------------------------------------------------------------------------- build
def spec_for(sc):
    n = max([sc["frame"] + 1] + [a["start"] + a["duration"] for a in sc["actions"]])
    xo = sc["xo"]

    def X(v):
        return (v[0] + xo, *v[1:]) if isinstance(v, (list, tuple)) and len(v) == 3 else v
    actors = [{**{k: v for k, v in a.items() if not k.startswith("_")}, "start": {**a["start"], "loc": X(a["start"]["loc"])}}
              for a in sc["actors"]]
    shotd = {"frames": n, "environment": {"module": "suburb", "params": sc["env"]}, "markers": {}, "actors": actors,
             "props": [{**p, "loc": X(p["loc"])} for p in sc["props"]], "prop_events": [],
             "actions": [{**a, "params": {k: X(v) for k, v in a["params"].items()}} for a in sc["actions"]],
             "camera": {**{k: X(v) if k in ("eye", "target") else v for k, v in sc["camera"].items()}, "clip_end": 2000},
             "world_color": sc["world"], "world_strength": sc["strength"], "lights": [{**L, "loc": X(L["loc"])} for L in sc["lights"]]}
    return build_shot_spec(shotd, seed=2028), n


def anchors(sid, sc, spec, n, w=1080, h=1920):
    """Badge anchors (head top + counter height) in fractions of the frame, for compositing on the AI image."""
    k = sc["frame"]
    st = {a["id"]: {"count": [0] * n} for a in sc["actors"]}
    defs = [{"actor": a["id"], "key": "count", "format": "{}"} for a in sc["actors"]]
    out = {}
    for lb in labels_for_frame(k, spec, st, defs, w, h, LabelStyle(style="pill")):
        aid = lb["id"].split(".")[0]
        a = next(x for x in sc["actors"] if x["id"] == aid)
        out[aid] = {"x": lb["x"] / w, "y": lb["y"] / h, "size": lb["size"] / w, "count": a["_count"],
                    "badge": a["_badge"], "app": a["appearance"].get("hair", {}).get("style")}
    return out


def layout(ids):
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    anc_p = OUT / "anchors.json"
    anc = json.load(open(anc_p)) if anc_p.exists() else {}
    for sid in ids:
        sc = SHOTS[sid]
        spec, n = spec_for(sc)
        anc[sid] = anchors(sid, sc, spec, n)
        if sc["reuse"]:
            print(sid, "reuse", sc["reuse"], flush=True)
            continue
        prof = {**PROFILES["storyboard"], **K.LOOK}
        tmp = OUT / "raw" / f"_{sid}"
        r = run(RenderJob(job_id=f"hy6.{sid}", scene_module="shot", scene_spec=spec, profile=prof,
                          frames=[spec["frame_start"] + sc["frame"]], out_dir=str(tmp), timeout_s=1800, retries=0, chunk_size=1))
        if r["status"] != "ok":
            print(sid, "FAILED", r["attempts"][-1], flush=True)
            continue
        src = sorted(tmp.glob("*.png"))[-1]
        Image.open(src).convert("RGB").save(OUT / "raw" / f"{sid}.png")
        print(sid, (r["attempts"] or [{}])[-1].get("frame_seconds"), flush=True)
        json.dump(anc, open(anc_p, "w"), indent=1)
    json.dump(anc, open(anc_p, "w"), indent=1)


def sheet(name="blockout_sheet.png", folder="raw", cols=7):
    tiles = []
    f = ImageFont.truetype(K.FONT, 22)
    for sid in SHOTS:
        p = OUT / folder / f"{sid}.png"
        if not p.exists():
            continue
        im = Image.open(p).convert("RGB").resize((270, 480))
        d = ImageDraw.Draw(im)
        for aid, a in json.load(open(OUT / "anchors.json")).get(sid, {}).items():
            if a["badge"]:
                d.ellipse((a["x"] * 270 - 5, a["y"] * 480 - 5, a["x"] * 270 + 5, a["y"] * 480 + 5), fill=(255, 0, 0))
        d.rectangle((0, 0, 270, 30), fill=(0, 0, 0))
        d.text((6, 3), sid, font=f, fill=(255, 220, 60))
        tiles.append(im)
    sh = Image.new("RGB", (cols * 270, ((len(tiles) + cols - 1) // cols) * 480))
    for i, t in enumerate(tiles):
        sh.paste(t, ((i % cols) * 270, (i // cols) * 480))
    sh.save(OUT / name)
    print(OUT / name)


if __name__ == "__main__":
    cmd, ids = sys.argv[1], sys.argv[2:]
    if cmd == "layout":
        layout(ids or list(SHOTS))
        sheet()
    elif cmd == "sheet":
        sheet(*(ids[:2]), *(int(x) for x in ids[2:3]))
    elif cmd == "prompts":
        json.dump({s: STYLE + "Scene: " + v["prompt"] for s, v in SHOTS.items() if not v["reuse"]},
                  open(OUT / "prompts.json", "w"), indent=1)
        print(len(SHOTS), "shots")
