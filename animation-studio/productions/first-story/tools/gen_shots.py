"""Writes shots/*.yaml and storyboard.yaml for revision 2 ("HUSS"). The YAML files are the source of truth
once written; this script only keeps camera/light/huss conventions consistent. Run from the studio root:
    python productions/first-story/tools/gen_shots.py
"""
from pathlib import Path

import yaml

D = Path(__file__).resolve().parents[1]
SKY = [0.42, 0.62, 1.0]
SHOTS, BOARD = [], []


def fill(eye, tgt, energy=220):
    """Soft camera-side fill (the suburb env supplies the sun)."""
    return [{"id": "fill", "type": "AREA", "loc": [eye[0] * 0.5, eye[1] - 1.5, max(2.5, eye[2] + 1.0)],
             "target": [tgt[0], tgt[1], 1.3], "energy": energy, "color": [1.0, 0.95, 0.9], "size": 4}]


def cam(eye, tgt, lens, purpose, **kw):
    return {"preset": "custom", "eye": list(eye), "target": list(tgt), "lens": lens, "purpose": purpose,
            **{k: (list(v) if isinstance(v, tuple) else v) for k, v in kw.items()}}


def at(line, word=-1, edge="end", offset=0):
    return {"line": line, "word": word, "edge": edge, "offset": offset}


def huss(eid, actor, when, seed, size=1.6, reps=1, caption=True, shake=0.0, count=1):
    eff = [{"type": "increment_state", "actor": actor, "key": "count", "amount": count},
           {"type": "play_sound", "sound": f"huss:{reps}:{seed}", "gain_db": 2.0},
           {"type": "fx", "fx": "huss_cloud", "actor": actor, "frames": 26, "size": size}]
    if caption:
        eff.append({"type": "caption", "text": "HUSS!", "color": "yellow", "frames": 16})
    if shake:
        eff.append({"type": "camera_shake", "strength": shake, "frames": 14})
    return {"id": eid, "at": when, "effects": eff}


def _sx(v, xo):
    return [v[0] + xo, v[1], v[2]] if isinstance(v, (list, tuple)) and len(v) == 3 else v


def shot(sid, loc, purpose, actors, lines, camera, beat, still, est, actions=(), events=(), ambience=None,
         min_frames=45, tail=10, markers=None, labels_visible=True, xo=0.0):
    """xo shifts the whole set-up along the street so shots don't all sit in front of the same house."""
    if xo:
        actors = [(a, _sx(p, xo), *rest) for a, p, *rest in actors]
        camera = {k: (_sx(v, xo) if k in ("eye", "target", "eye_end", "target_end") else v) for k, v in camera.items()}
        markers = {k: _sx(v, xo) for k, v in (markers or {}).items()} or None
        actions = [{**a, "params": {**a.get("params", {}), **({"target": _sx(a["params"]["target"], xo)}
                                                              if "target" in a.get("params", {}) else {})}}
                   if "params" in a else a for a in actions]
    s = {"schema_version": 1, "id": sid, "location": loc, "purpose": purpose, "min_frames": min_frames, "tail": tail,
         "actors": [{"id": a, "start": {"loc": [float(c) for c in p], "yaw_deg": y, **x}} for a, p, y, *rest in actors
                    for x in [rest[0] if rest else {}]],
         "lines": [dict(id=i, speaker=sp, text=t, **({"at": w} if w is not None else {})) for i, sp, t, w in lines],
         "actions": list(actions), "events": list(events), "camera": camera,
         "lights": fill(camera["eye"], camera["target"]), "world_color": SKY, "world_strength": 0.9,
         "labels_visible": labels_visible}
    if ambience:
        s["ambience"] = ambience
    if markers:
        s["markers"] = markers
    SHOTS.append(s)
    BOARD.append({"shot": sid, "purpose": purpose, "est_seconds": est, "beat": beat, "still_frame": still})


N = "narrator"
# ------------------------------------------------------------------------------------------------ act 1: the rule
shot("sh01_town", "street", "hook: the world and its numbers",
     [("bunt", (-2.2, 1.1, 0), 80), ("gus", (2.6, 0.8, 0), -90), ("rio", (0.3, 1.5, 0), 10), ("nana", (-0.9, 0.4, 0), 20)],
     [("n1", N, "In my town, everybody has a number over their head.", 6)],
     cam((0.0, -6.2, 1.5), (0.0, 1.0, 2.0), 24, "wide street, slow push", eye_end=(0.0, -5.0, 1.45), dof_fstop=4.0),
     "Wide candy street; neighbours with badges.", 40, 2.6, xo=4.5,
     actions=[{"id": "w1", "actor": "bunt", "action": "walk_to", "start": 0, "duration": 70, "params": {"target": [-0.6, 1.0, 0]}},
              {"id": "w2", "actor": "gus", "action": "walk_to", "start": 0, "duration": 70, "params": {"target": [1.2, 0.8, 0]}}],
     ambience="street_ambience")
shot("sh02_bunt", "street", "prove the rule on screen: huss -> number goes up",
     [("bunt", (0.0, 1.0, 0), 0)],
     [("n2", N, "Every time you huss, it goes up.", 30)],
     cam((0.25, -2.6, 1.45), (0.0, 1.0, 1.75), 32, "medium on Mrs. Bunt", dof_fstop=2.8),
     "Mrs. Bunt wiggles: HUSS! 4,201 -> 4,202.", 26, 2.4, xo=-9.0,
     actions=[{"id": "wg", "actor": "bunt", "action": "wiggle", "start": 10, "duration": 14},
              {"id": "ex", "actor": "bunt", "action": "expression", "start": 10, "duration": 30, "params": {"eyes": "squint", "brows": "raised"}}],
     events=[huss("h1", "bunt", 14, 1)])
shot("sh03_lineup", "street", "bigger is cooler",
     [("rio", (-1.3, 1.1, 0), 8), ("gus", (0.0, 1.3, 0), 0), ("nana", (1.3, 1.1, 0), -8)],
     [("n3", N, "Huss means fart. And here, bigger is cooler.", 6)],
     cam((0.0, -4.4, 1.35), (0.0, 1.2, 1.85), 26, "three-shot, proud lineup", dof_fstop=4.0),
     "Rio, Gus and Nana show off green badges. Rio hops.", 60, 2.8, xo=9.0,
     actions=[{"id": "hp", "actor": "rio", "action": "hop", "start": at("n3", -1, "start", -6), "duration": 16, "params": {"hops": 1, "height": 0.3}},
              {"id": "pr", "actor": "nana", "action": "expression", "start": 0, "duration": 20, "params": {"brows": "raised"}}])
shot("sh04_mayor", "plaza", "the town's hero: one million",
     [("bigsby", (0.0, 5.0, 0), 0)],
     [("n4", N, "Mayor Bigsby? One million. Legend.", 8)],
     cam((0.0, 1.4, 1.0), (0.0, 5.0, 2.05), 30, "low angle hero shot", dof_fstop=3.5),
     "Mayor Bigsby, gold 1,000,000, sparkles and confetti.", 40, 2.4,
     actions=[{"id": "ch", "actor": "bigsby", "action": "cheer", "start": 6, "duration": 50}],
     events=[{"id": "sp", "at": 4, "effects": [{"type": "fx", "fx": "sparkle", "actor": "bigsby", "frames": 60, "size": 1.3},
                                               {"type": "fx", "fx": "confetti", "actor": "bigsby", "frames": 70},
                                               {"type": "play_sound", "sound": "sparkle"}]}])
# ------------------------------------------------------------------------------------------------ act 2: zero
shot("sh05_pip", "street", "introduce the hero and his problem",
     [("pip", (0.0, 1.0, 0), 0)],
     [("n5", N, "And me? Pip. Zero.", 14)],
     cam((0.2, -2.5, 1.4), (0.0, 1.0, 1.75), 32, "medium, centred", dof_fstop=2.8),
     "Pip, red badge: 0. Record scratch.", 40, 2.0, xo=18.0,
     actions=[{"id": "sh", "actor": "pip", "action": "expression", "start": 0, "duration": 30, "params": {"eyes": "half", "brows": "skeptical"}}],
     events=[{"id": "rs", "at": 2, "effects": [{"type": "play_sound", "sound": "record_scratch"},
                                               {"type": "camera_shake", "strength": 1.0, "frames": 8}]}])
shot("sh06_stare", "street", "everyone notices",
     [("pip", (0.0, 1.6, 0), 0), ("bunt", (-1.9, 0.6, 0), 90), ("gus", (1.9, 0.5, 0), -90), ("rio", (1.4, 0.1, 0), -150)],
     [("n6", N, "Not one huss. Ever.", 12)],
     cam((-0.3, -5.4, 1.7), (0.0, 1.0, 1.7), 24, "wide, Pip boxed in by stares", dof_fstop=4.0),
     "Neighbours turn and stare. Gasp.", 30, 2.2, xo=18.0,
     actions=[{"id": "t1", "actor": "bunt", "action": "turn_to", "start": 0, "duration": 10, "params": {"target": [0.0, 1.6, 0]}},
              {"id": "t2", "actor": "gus", "action": "turn_to", "start": 3, "duration": 10, "params": {"target": [0.0, 1.6, 0]}},
              {"id": "t3", "actor": "rio", "action": "turn_to", "start": 6, "duration": 10, "params": {"target": [0.0, 1.6, 0]}},
              {"id": "e1", "actor": "pip", "action": "expression", "start": 0, "duration": 30, "params": {"eyes": "wide"}}],
     events=[{"id": "gp", "at": 8, "effects": [{"type": "play_sound", "sound": "gasp"}]}])
shot("sh07_dot", "street", "the sibling dig",
     [("dot", (0.0, 1.0, 0), 0)],
     [("d1", "dot", "Your butt is broken!", 6)],
     cam((-0.3, -2.4, 1.5), (0.0, 1.0, 1.8), 34, "medium on Dot", dof_fstop=2.8),
     "Dot points and laughs.", 20, 1.8, xo=-4.5,
     markers={"pip": (1.5, -1.5, 1.4)},
     actions=[{"id": "pt", "actor": "dot", "action": "point", "start": 2, "duration": 30, "params": {"target": "pip"}},
              {"id": "lg", "actor": "dot", "action": "expression", "start": 0, "duration": 30, "params": {"eyes": "squint", "brows": "raised"}},
              {"id": "hp", "actor": "dot", "action": "hop", "start": at("d1", -1, "end"), "duration": 12, "params": {"hops": 1, "height": 0.15}}])
shot("sh08_beans", "street", "attempt 1",
     [("pip", (0.0, 1.0, 0), 0)],
     [("n7", N, "So I tried beans.", 6)],
     cam((0.4, -2.3, 1.3), (0.0, 1.0, 1.6), 34, "medium, Pip straining", dof_fstop=2.8),
     "Pip strains and wiggles; stink lines, no huss. 0.", 30, 1.8, xo=13.5,
     actions=[{"id": "ex", "actor": "pip", "action": "expression", "start": 0, "duration": 40, "params": {"eyes": "squint", "brows": "angry"}},
              {"id": "wg", "actor": "pip", "action": "wiggle", "start": 12, "duration": 24, "params": {"amp_deg": 5}}],
     events=[{"id": "st", "at": 18, "effects": [{"type": "fx", "fx": "stink_lines", "actor": "pip", "frames": 30, "size": 1.3}]}])
shot("sh09_soda", "street", "attempt 2 (burps don't count)",
     [("pip", (0.0, 1.0, 0), 0)],
     [("n8", N, "Soda. Burps don't count.", 20)],
     cam((-0.4, -2.3, 1.45), (0.0, 1.0, 1.7), 36, "medium, Pip burps", dof_fstop=2.8),
     "Pip burps. White BURP. Still 0.", 10, 2.0, xo=-13.5,
     actions=[{"id": "mo", "actor": "pip", "action": "talk", "start": 4, "duration": 14, "params": {"cues": [[0, 14, "D"]]}},
              {"id": "ex", "actor": "pip", "action": "expression", "start": 4, "duration": 14, "params": {"eyes": "closed"}}],
     events=[{"id": "bp", "at": 4, "effects": [{"type": "play_sound", "sound": "burp"},
                                               {"type": "caption", "text": "BURP", "color": "white", "frames": 14}]}])
shot("sh10_jump", "street", "attempt 3",
     [("pip", (0.0, 1.0, 0), 0)],
     [("n9", N, "Jumping jacks. Nothing.", 40)],
     cam((0.0, -3.2, 1.2), (0.0, 1.0, 1.7), 28, "medium wide, Pip bouncing", dof_fstop=3.5),
     "Pip bounces three times. Boing x3. Still 0.", 20, 2.4, xo=-22.5,
     actions=[{"id": "hp", "actor": "pip", "action": "hop", "start": 0, "duration": 36, "params": {"hops": 3, "height": 0.35}},
              {"id": "ch", "actor": "pip", "action": "cheer", "start": 0, "duration": 36, "params": {"rate_hz": 2.5}}],
     events=[{"id": f"b{i}", "at": i * 12, "effects": [{"type": "play_sound", "sound": f"boing:{i}"}]} for i in range(3)])
shot("sh11_sad", "street", "low point",
     [("pip", (0.0, 1.2, 0), -10, {"eyes": "sad", "brows": "sad"})],
     [("n10", N, "Then came the Huss Festival.", 10)],
     cam((1.2, -1.6, 3.6), (0.0, 1.2, 1.2), 30, "high angle, Pip alone, slow pull back",
         eye_end=(1.6, -2.4, 4.4), dof_fstop=4.0),
     "Pip alone and sad.", 30, 2.2, xo=-9.0,
     actions=[{"id": "lean", "actor": "pip", "action": "lean", "start": 0, "duration": 12, "params": {"pitch_deg": 8}}])
# ------------------------------------------------------------------------------------------------ act 3: the festival
CROWD = [("bunt", (-2.6, 4.2, 0), 25), ("gus", (-1.2, 4.9, 0), 10), ("rio", (1.2, 4.9, 0), -10), ("nana", (2.6, 4.2, 0), -25),
         ("bigsby", (0.0, 6.3, 0), 0)]
shot("sh12_festival", "plaza", "the mandatory chant: the whole town HUSSes",
     CROWD + [("dot", (-1.7, 2.3, 0), 160), ("pip", (1.7, 2.3, 0), -160, {"eyes": "wide"})],
     [],
     cam((0.0, -1.2, 2.2), (0.0, 5.0, 2.0), 24, "festival wide over Pip and Dot's shoulders", eye_end=(0.0, -0.6, 2.15), dof_fstop=5.6),
     "Plaza packed; crowd chants HUSS! HUSS! HUSS! HUSS!, clouds pop, badges tick.", 40, 2.6, min_frames=78,
     actions=[{"id": f"c_{a}", "actor": a, "action": "cheer", "start": i * 2, "duration": 72}
              for i, a in enumerate(["bunt", "gus", "rio", "nana", "bigsby"])],
     events=[{"id": "chant", "at": 4, "effects": [{"type": "play_sound", "sound": "chant:4:0", "gain_db": 2.0}]}] +
            [{"id": f"cap{i}", "at": 4 + i * 13, "effects": [{"type": "caption", "text": "HUSS!", "color": "yellow", "frames": 12}]}
             for i in range(4)] +
            [{"id": f"h_{a}", "at": 6 + i * 13, "effects": [
                {"type": "increment_state", "actor": a, "key": "count", "amount": 1},
                {"type": "fx", "fx": "huss_cloud", "actor": a, "frames": 24, "size": 1.4}]}
             for i, a in enumerate(["gus", "nana", "rio", "bunt"])],
     ambience="street_ambience")
shot("sh13_call", "plaza", "the challenge",
     [("bigsby", (0.0, 5.0, 0), 0)],
     [("b1", "bigsby", "And now... the kid with ZERO!", 4)],
     cam((0.3, 1.8, 1.25), (0.0, 5.0, 2.0), 34, "low medium, mayor points down the lens", dof_fstop=2.8),
     "The mayor points straight at Pip.", 50, 2.6,
     markers={"pip": (0.4, 0.0, 1.2)},
     actions=[{"id": "pt", "actor": "bigsby", "action": "point", "start": at("b1", -1, "start", -8), "duration": 30, "params": {"target": "pip"}},
              {"id": "ex", "actor": "bigsby", "action": "expression", "start": 0, "duration": 20, "params": {"brows": "raised"}}])
shot("sh14_watch", "plaza", "pressure",
     [("pip", (0.0, 2.6, 0), 0, {"eyes": "wide"})],
     [("n11", N, "Everybody was watching.", 6)],
     cam((0.0, 0.1, 1.75), (0.0, 2.6, 1.85), 40, "close, slow push", eye_end=(0.0, 0.5, 1.78), dof_fstop=2.0),
     "Close on Pip, eyes wide.", 30, 1.8,
     actions=[{"id": "lk", "actor": "pip", "action": "look_at", "start": 20, "duration": 20, "params": {"target": [-2.5, -0.5, 1.9]}}])
shot("sh15_joke", "plaza", "the setup",
     [("dot", (-0.4, 2.4, 0), 45), ("pip", (0.45, 2.6, 0), -40)],
     [("d2", "dot", "Hey Pip. What's brown and sticky?", 4)],
     cam((0.05, -0.6, 1.7), (0.0, 2.5, 1.85), 34, "two-shot, both cheated to camera, Dot leans in", dof_fstop=2.8),
     "Dot leans in with a joke.", 40, 2.4,
     actions=[{"id": "ln", "actor": "dot", "action": "lean", "start": 0, "duration": 10, "params": {"pitch_deg": 6}},
              {"id": "ex", "actor": "dot", "action": "expression", "start": 0, "duration": 20, "params": {"brows": "raised"}}])
shot("sh16_what", "plaza", "beat",
     [("pip", (0.0, 2.6, 0), -15)],
     [("p1", "pip", "What?", 4)],
     cam((0.3, 0.5, 1.75), (0.0, 2.6, 1.82), 44, "close on Pip", dof_fstop=2.0),
     "Pip, confused.", 12, 1.0, min_frames=30,
     actions=[{"id": "ex", "actor": "pip", "action": "expression", "start": 0, "duration": 20, "params": {"brows": "skeptical"}}])
shot("sh17_stick", "plaza", "the punchline",
     [("dot", (0.0, 2.4, 0), 15)],
     [("d3", "dot", "A stick.", 4)],
     cam((-0.3, 0.3, 1.75), (0.0, 2.4, 1.82), 44, "close on Dot, deadpan", dof_fstop=2.0),
     "Dot, deadpan.", 12, 1.0, min_frames=30,
     actions=[{"id": "ex", "actor": "dot", "action": "expression", "start": 0, "duration": 20, "params": {"eyes": "half"}}])
shot("sh18_payoff", "plaza", "the payoff: HUSS! HUSS! HUSS!",
     [("pip", (0.0, 3.0, 0), 0)],
     [("p2", "pip", "HUSS! HUSS! HUSS!", 16)],
     cam((0.0, -0.6, 1.5), (0.0, 3.0, 1.9), 28, "medium wide, room for the clouds", dof_fstop=4.0),
     "Pip cracks up, then HUSS x3: giant clouds, shake, badge rolls 0 -> 1,000,001.", 38, 3.4, min_frames=96,
     actions=[{"id": "lg", "actor": "pip", "action": "talk", "start": 0, "duration": 14, "params": {"cues": [[0, 4, "D"], [4, 7, "C"], [7, 11, "D"], [11, 14, "C"]]}},
              {"id": "ex", "actor": "pip", "action": "expression", "start": 0, "duration": 16, "params": {"eyes": "squint"}},
              {"id": "ex2", "actor": "pip", "action": "expression", "start": 16, "duration": 60, "params": {"eyes": "wide", "brows": "raised"}},
              {"id": "wg", "actor": "pip", "action": "wiggle", "start": 16, "duration": 30, "params": {"amp_deg": 9, "rate_hz": 7}},
              {"id": "hp", "actor": "pip", "action": "hop", "start": 18, "duration": 30, "params": {"hops": 3, "height": 0.22}}],
     events=[{"id": "big", "at": 16, "effects": [
                 {"type": "increment_state", "actor": "pip", "key": "count", "amount": 1000001},
                 {"type": "play_sound", "sound": "huss:3:7", "gain_db": 4.0},
                 {"type": "play_sound", "sound": "slot_roll", "gain_db": -2.0},
                 {"type": "camera_shake", "strength": 3.0, "frames": 30}]}] +
            [{"id": f"cl{i}", "at": 16 + i * 8, "effects": [
                {"type": "fx", "fx": "huss_cloud", "actor": "pip", "frames": 34, "size": 2.4 + i * 0.6},
                {"type": "caption", "text": "HUSS!", "color": "yellow", "frames": 8 if i < 2 else 20}]} for i in range(3)])
shot("sh19_compare", "plaza", "the new record",
     [("bigsby", (-0.75, 3.6, 0), 15), ("pip", (0.75, 3.4, 0), -15)],
     [("n12", N, "One million... and one.", 10)],
     cam((0.0, -1.2, 1.8), (0.0, 3.5, 2.2), 30, "two-shot framed for both badges", dof_fstop=4.0),
     "Mayor's gold 1,000,000 next to Pip's 1,000,001. Mayor's jaw drops.", 50, 2.4,
     actions=[{"id": "jaw", "actor": "bigsby", "action": "talk", "start": 30, "duration": 40, "params": {"cues": [[0, 40, "D"]]}},
              {"id": "ex", "actor": "bigsby", "action": "expression", "start": 30, "duration": 30, "params": {"eyes": "wide", "brows": "raised"}},
              {"id": "lk", "actor": "bigsby", "action": "look_at", "start": 20, "duration": 14, "params": {"target": [0.75, 3.4, 2.3]}}])
shot("sh20_cheer", "plaza", "the town celebrates",
     [("pip", (0.0, 3.2, 0), 0)] + [(a, (p[0], p[1] + 1.0, 0), y) for a, p, y in CROWD[:4]] + [("dot", (-1.1, 2.7, 0), 20)],
     [("n13", N, "Turns out I wasn't broken. I was saving it.", 8)],
     cam((0.0, -1.8, 1.6), (0.0, 4.0, 2.0), 24, "wide celebration, slow push", eye_end=(0.0, -1.0, 1.6), dof_fstop=5.6),
     "Crowd cheers, confetti, Pip bounces.", 40, 3.0,
     actions=[{"id": "hp", "actor": "pip", "action": "hop", "start": 4, "duration": 60, "params": {"hops": 4, "height": 0.3}},
              {"id": "cp", "actor": "pip", "action": "cheer", "start": 4, "duration": 60}] +
             [{"id": f"c_{a}", "actor": a, "action": "cheer", "start": 2 + i * 3, "duration": 70}
              for i, a in enumerate(["bunt", "gus", "rio", "nana", "dot"])],
     events=[{"id": "cf", "at": 2, "effects": [{"type": "fx", "fx": "confetti", "actor": "pip", "frames": 90},
                                               {"type": "play_sound", "sound": "cheer", "gain_db": -2.0}]}])
shot("sh21_button", "street", "button gag",
     [("pip", (0.0, 1.0, 0), 0)],
     [("p3", "pip", "Anyway. Huss you later.", 6)],
     cam((0.15, -1.6, 1.62), (0.0, 1.0, 1.85), 40, "close to camera, deadpan", dof_fstop=2.2),
     "Pip to camera; a tiny cloud; 1,000,002.", 56, 2.4, tail=24, xo=9.0,
     actions=[{"id": "wk", "actor": "pip", "action": "expression", "start": at("p3", -1, "end"), "duration": 12, "params": {"eyes": "half"}},
              {"id": "wg", "actor": "pip", "action": "wiggle", "start": at("p3", -1, "end", 2), "duration": 10, "params": {"amp_deg": 4}}],
     events=[huss("h_end", "pip", at("p3", -1, "end", 4), 9, size=0.9, caption=False)])

if __name__ == "__main__":
    out = D / "shots"
    out.mkdir(exist_ok=True)
    for s in SHOTS:
        (out / f"{s['id']}.yaml").write_text(yaml.safe_dump(s, sort_keys=False, default_flow_style=None, width=140))
    board = {"schema_version": 1, "production": "first-story",
             "premise": "In this town everyone has a number above their head for how many times they've farted.",
             "logline": "In a town where a big fart count makes you cool, the only kid stuck on zero gets one shot at the "
                        "Huss Festival, and it turns out he's been saving it.",
             "shots": BOARD}
    (D / "storyboard.yaml").write_text(yaml.safe_dump(board, sort_keys=False, width=140))
    print(len(SHOTS), "shots;", round(sum(b["est_seconds"] for b in BOARD), 1), "s estimated")
