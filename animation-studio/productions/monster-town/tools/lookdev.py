"""Look-dev stills for the Monster Town features (D-038). Not part of any episode.
  python productions/monster-town/tools/kit.py lookdev still L1 L2 ... --w=540 --spp=16 --sub=lookdev
"""
import math

import kit as K
from kit import Shot

K.use("ep2_taker")
D = 0.3
NIGHT = dict(kind="street", houses=[(-3.1, "navy"), (3.1, "red"), (9.3, "blue"), (-9.3, "lime")], trees=[(0.0, 4.6, 1, 1.15)], lit=True)
SUN = dict(kind="street", houses=[(-3.1, "lime"), (3.1, "red"), (9.3, "blue"), (-9.3, "navy")], trees=[(0.0, 4.6, 1, 1.15), (6.2, 4.4, 0, 1.1)])

s = Shot("L1", 0, D, NIGHT, sky="spooky")
s.actor("pip", x=-0.6, y=0.6, yaw=20, eyes="wide", brows="sad", mouth="frown", count=99)
s.actor("taker", x=0.9, y=1.6, yaw=-25, count=0, lp=30, rp=30, badge=True)
s.prop("drain", loc=(0.9, 1.4, 0.02), glow=40)
s.prop("lamp_post", loc=(-2.0, 1.9, 0))
s.prop("moon", loc=(8, 60, 30), scale=3.5)
s.cam(0, (0.1, -4.2, 1.5), (0.15, 1.2, 1.7), 30)

s = Shot("L2", 0, D, SUN, sky="sunset")
s.actor("pip", x=0, y=0.6, yaw=0, eyes="open", mouth="smile", badge=False, over=dict(no_shadow=True))
d = s.actor("pip_sh", "pip", x=0.6, y=0.9, yaw=40, badge=False, over=dict(shadow_only=True), lp=60, le=80, rp=10)
s.prop("flashlight", loc=(-0.9, 0.2, 1.0), rot=(0, 0, math.radians(-30)), energy=700)
s.actor("gus", x=-1.6, y=1.2, yaw=20, eyes="sad", mouth="frown", badge=False, over=dict(fade=[[0, 0.6]]))
s.cam(0, (0.2, -3.8, 1.6), (0.1, 1.5, 0.9), 28)

s = Shot("L3", 0, D, NIGHT, sky="dusk")
s.prop("bell_tower", loc=(4.0, 7.0, 0), time=(8, 59))
s.prop("ghost", loc=(-0.2, 1.0, 0.6), scale=1.0)
s.prop("slab", loc=(1.0, 0.6, 0), size=(0.5, 0.5, 0.9), color="#f58fb8")
s.prop("fishbowl", loc=(1.0, 0.6, 0.9), scale=1.3)
s.prop("glowfish", loc=(1.0, 0.6, 1.16), scale=1.3)
s.actor("baker", x=-1.6, y=1.2, yaw=25, eyes="happy", mouth="smile", badge=False, over=dict(glow_eyes=dict(color="#c45bff")))
s.prop("pie", attach=("baker", "hand_r", (0, -0.1, -0.05), (0, 0, 0), 0, 99))
s.cam(0, (0.3, -4.0, 1.6), (0.3, 1.5, 1.6), 28)

s = Shot("L4", 0, D, SUN, sky="day")
s.prop("giant_eye", loc=(0, 30, 16), scale=5.0, rot=(math.radians(20), 0, 0), iris="#e8b21a")
s.prop("giant_hand", loc=(2.0, 6, 6.0), scale=1.0, s=4.0, pose="open")
s.prop("mirror", loc=(-0.8, 0.8, 0.5), rot=(math.radians(-20), 0, 0))
s.actor("dot", x=0.4, y=0.9, eyes="wide", mouth="gasp", badge=False, pitch=-30, np=-25)
s.actor("bigsby", x=-1.7, y=1.6, badge=False, eyes="look_down", mouth="flat")
s.prop("roof_pole", attach=("bigsby", "hand_r", (0, 0, 0), (0, 0, 0), 0, 99))
s.actor("npc2", x=1.8, y=1.8, badge=False, over=dict(brim=dict(color="#f2d27a", r=0.7)), pitch=15)
s.cam(0, (0.0, -4.5, 0.9), (0.0, 4.0, 3.2), 24)

s = Shot("L5", 0, D, dict(kind="country"), sky="spooky")
s.prop("lake", loc=(0, 9, 0.02), size=(26, 12))
s.prop("dock", loc=(0, 3.2, 0))
s.prop("rowboat", loc=(1.5, 9, 0.05))
s.prop("woods", loc=(0, 18, 0), n=10, spread=30)
s.actor("listener", x=-1.2, y=3.0, yaw=30, badge=False)
s.actor("pip", x=1.5, y=9.1, yaw=180, count=1000001, eyes="wide", mouth="gasp", z=0.25)
s.prop("moon", loc=(-10, 60, 25), scale=3.0)
s.cam(0, (0.0, -6.0, 3.0), (0.0, 6.0, 1.5), 26)

s = Shot("L6", 0, D, SUN, sky="gold")
s.sky_over = dict(sun_rot=(62, 0, 105), sun=5.5, sun_soft=1.2)
s.actor("pip", x=0.9, y=0.8, eyes="open", mouth="smile", badge=False, over=dict(no_shadow=True))
from common import ik as _ik
s.actor("pip_sh", "pip", x=0.9, y=0.8, badge=False, over=dict(shadow_only=True), **_ik("l", 0.75, -0.1, 1.8, 60), **_ik("r", -0.75, -0.1, 1.8, 60), hl="open", hr="open", z=0.15)
s.actor("gus", x=-1.6, y=1.4, eyes="open", mouth="smile", badge=False)
s.cam(0, (0.0, -4.6, 2.8), (-0.4, 1.0, 0.5), 26)

s = Shot("L7", 0, D, SUN, sky="gold")
s.sky_over = dict(sun_rot=(50, 0, -35), sun=6.0, sun_soft=0.8)
s.prop("slab", loc=(0.3, 2.05, 0), size=(5.0, 0.25, 2.7), color="#f4e6c8", rough=0.8)
s.actor("pip", x=0.0, y=1.15, eyes="open", mouth="smile", badge=False, over=dict(no_shadow=True))
s.actor("pip_sh", "pip", x=0.75, y=1.15, badge=False, over=dict(shadow_only=True), **_ik("l", 0.75, -0.1, 1.8, 60), **_ik("r", -0.75, -0.1, 1.8, 60), hl="open", hr="open", z=0.15)
s.cam(0, (-0.6, -3.6, 1.4), (0.3, 1.5, 1.3), 28)
