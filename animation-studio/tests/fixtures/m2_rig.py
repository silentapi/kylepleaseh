"""M2 rig/animation fixture: lineup + walk + turn + look + pickup/hold/talk/point/release."""
from studio.cameras.camera import look_at_euler


def light(id_, typ, loc, target, energy, color=(1, 1, 1), size=2.0):
    return {"id": id_, "type": typ, "loc": loc, "rot": list(look_at_euler(loc, target)), "energy": energy,
            "color": color, "size": size}


APPEAR = {
    "hero": {"skin": (1.0, 0.80, 0.22), "shirt": (0.12, 0.36, 0.85), "pants": (0.14, 0.15, 0.22),
             "shoes": (0.08, 0.06, 0.05), "hair": {"style": "cap", "color": (0.28, 0.16, 0.07)}},
    "b": {"skin": (0.62, 0.42, 0.28), "shirt": (0.80, 0.18, 0.14), "pants": (0.22, 0.32, 0.18),
          "shoes": (0.9, 0.9, 0.9), "hair": {"style": "flat", "color": (0.05, 0.04, 0.04)}},
    "c": {"skin": (0.95, 0.76, 0.62), "shirt": (0.15, 0.55, 0.35), "pants": (0.30, 0.22, 0.12),
          "shoes": (0.1, 0.1, 0.12), "hair": {"style": "tophat", "color": (0.06, 0.06, 0.07)}},
    "d": {"skin": (0.85, 0.62, 0.45), "shirt": (0.92, 0.88, 0.80), "pants": (0.10, 0.10, 0.12),
          "shoes": (0.5, 0.1, 0.1), "hair": {"style": "bald", "color": (0, 0, 0)}},
}


def shot(frames=150):
    cues = [[0, 4, "A"], [4, 9, "C"], [9, 13, "B"], [13, 19, "D"], [19, 23, "E"], [23, 27, "F"], [27, 31, "G"],
            [31, 35, "H"], [35, 40, "B"], [40, 45, "X"]]
    return {
        "frames": frames,
        "environment": {"module": "stage", "params": {"grid": True}},
        "markers": {"mid": (0.0, 0.2, 0.0), "lookB": (2.2, 1.5, 1.9), "pointAt": (-3.0, -2.0, 2.2)},
        "actors": [
            {"id": "hero", "appearance": APPEAR["hero"], "start": {"loc": (-3.0, 0.2, 0.0), "yaw_deg": -90}},
            {"id": "b", "appearance": APPEAR["b"], "start": {"loc": (2.2, 1.5, 0.0), "yaw_deg": 200}},
            {"id": "c", "appearance": APPEAR["c"], "start": {"loc": (3.4, 2.6, 0.0), "yaw_deg": 210, "brows": "skeptical"}},
            {"id": "d", "appearance": APPEAR["d"], "start": {"loc": (-2.4, 3.0, 0.0), "yaw_deg": 150, "eyes": "half"}},
        ],
        "props": [{"id": "mug", "kind": "cylinder", "radius": 0.1, "height": 0.22, "color": (0.85, 0.25, 0.2),
                   "loc": (-0.525, -0.17, 0.676)},
                  {"id": "pedestal", "kind": "box", "size": (0.4, 0.4, 0.676), "center": (0, 0, 0.338),
                   "color": (0.35, 0.33, 0.30), "loc": (-0.525, -0.17, 0.0)}],
        "prop_events": [{"prop": "mug", "frame": 68, "type": "attach", "actor": "hero", "socket": "hand_r", "snap": False},
                        {"prop": "mug", "frame": 132, "type": "detach"}],
        "actions": [
            {"id": "w1", "actor": "hero", "action": "walk_to", "start": 0, "duration": 50, "params": {"target": "mid"}},
            {"id": "t1", "actor": "hero", "action": "turn_to", "start": 50, "duration": 10, "params": {"yaw_deg": 0}},
            {"id": "reach", "actor": "hero", "action": "hold", "start": 58, "duration": 10,
             "params": {"hand": "r", "pitch_deg": -35, "blend_in": 8}},
            {"id": "lift", "actor": "hero", "action": "hold", "start": 70, "duration": 40,
             "params": {"hand": "r", "pitch_deg": -75, "blend_in": 10}},
            {"id": "lower", "actor": "hero", "action": "hold", "start": 110, "duration": 20,
             "params": {"hand": "r", "pitch_deg": -35, "blend_in": 12}},
            {"id": "lk", "actor": "hero", "action": "look_at", "start": 70, "duration": 60, "params": {"target": "lookB"}},
            {"id": "talk", "actor": "hero", "action": "talk", "start": 75, "duration": 45, "params": {"cues": cues}},
            {"id": "pt", "actor": "hero", "action": "point", "start": 100, "duration": 40,
             "params": {"hand": "l", "target": "pointAt", "blend_in": 6}},
            {"id": "ex", "actor": "b", "action": "expression", "start": 90, "duration": 60,
             "params": {"eyes": "wide", "brows": "raised"}},
            {"id": "lb", "actor": "b", "action": "look_at", "start": 40, "duration": 110, "params": {"target": "mid"}},
            {"id": "rel", "actor": "hero", "action": "pose_arm", "start": 134, "duration": 16,
             "params": {"hand": "r", "pitch_deg": 0, "blend_in": 10}},
        ],
        "camera": {"eye": (0.6, -9.5, 2.3), "eye_end": (0.3, -8.0, 2.1), "target": (0.0, 1.0, 1.25), "lens": 30, "lens_end": 32},
        "lights": [light("key", "AREA", (4.5, -6, 6), (0, 0.5, 1), 1400, (1, 0.93, 0.82), 3),
                   light("fill", "AREA", (-6, -4, 3), (0, 0.5, 1), 380, (0.72, 0.8, 1.0), 4),
                   light("rim", "AREA", (0, 5.5, 5), (0, 0.5, 1.5), 900, (1, 1, 1), 2)],
    }
