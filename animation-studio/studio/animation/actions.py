"""Action timeline evaluation (host side). Produces baked per-frame tracks for one shot.

Channels (exclusive ownership; docs/ANIMATION.md):
  root      root location + yaw
  legs      hip_l, hip_r (+ root bob while walking)
  arm_l     shoulder_l        arm_r  shoulder_r
  head      neck
  eyes      eye atlas cell    brows  brow atlas cell     mouth  mouth atlas cell
  lean      body pitch at the pelvis

Two action instances on the same actor that claim the same channel with overlapping
[start, end) intervals are rejected (ChannelConflict): no silent overwrite.
Unclaimed channels fall back to seeded procedural defaults (idle sway, blinking, rest mouth).
After an action ends its channels HOLD their final value until another action claims
them or `release_to` returns them to rest over `blend_out` frames.

Compilation walks frames in increasing order ONCE, on the host, to resolve where each
action starts (e.g. the root position where a walk begins). Rendering reads only the baked
result, so render order never affects the image.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any

from studio.animation import gait
from studio.characters.face_atlas import BROW_CELLS, EYE_CELLS, MOUTH_CELLS
from studio.characters.rig import NECK_Z, Pose, socket_world
from studio.common.timeline import Interval

BLINKABLE = ("open", "wide", "look_left", "look_right", "look_up", "angry", "sad")
CHANNELS = ("root", "legs", "arm_l", "arm_r", "head", "eyes", "brows", "mouth", "lean")


class ChannelConflict(ValueError):
    pass


class ActionError(ValueError):
    pass


@dataclass(frozen=True)
class ActionInstance:
    id: str
    actor: str
    action: str
    start: int
    duration: int
    params: dict = field(default_factory=dict)

    @property
    def interval(self) -> Interval:
        return Interval(self.start, self.start + self.duration)


# action name -> (version, channels claimed (may depend on params), required params)
def claimed_channels(a: ActionInstance) -> tuple[str, ...]:
    p = a.params
    if a.action == "walk_to":
        free = set(p.get("free_arms", ()))  # e.g. ["r"]: that arm is left to a concurrent hold (carrying)
        if not free <= {"l", "r"}:
            raise ActionError(f"{a.id}: free_arms must be a subset of ['l', 'r']")
        return ("root", "legs") + tuple("arm_" + s for s in ("l", "r") if s not in free)
    if a.action == "turn_to":
        return ("root", "legs")
    if a.action == "look_at":
        return ("head",)
    if a.action == "talk":
        return ("mouth",)
    if a.action == "point":
        return ("arm_" + p.get("hand", "r"),)
    if a.action in ("hold", "pose_arm"):
        return ("arm_" + p.get("hand", "r"),)
    if a.action == "expression":
        return tuple(c for c in ("eyes", "brows") if c in p)
    if a.action == "lean":
        return ("lean",)
    if a.action == "hop":
        return ("root", "legs")
    if a.action == "wiggle":
        return ("lean",)
    if a.action == "cheer":
        return ("arm_l", "arm_r")
    if a.action in ("release", "attach_prop"):
        return ()
    raise ActionError(f"unknown action {a.action!r}")


ACTION_VERSIONS = {"walk_to": "1.1.0", "turn_to": "1.0.0", "look_at": "1.0.0", "talk": "1.0.0", "point": "1.0.0",
                   "hold": "1.0.0", "pose_arm": "1.0.0", "expression": "1.0.0", "lean": "1.0.0", "release": "1.0.0",
                   "attach_prop": "1.0.0", "hop": "1.0.0", "wiggle": "1.0.0", "cheer": "1.0.0"}


def check_conflicts(actions: list[ActionInstance]) -> None:
    by_actor: dict[str, list[ActionInstance]] = {}
    for a in actions:
        if a.duration < 1:
            raise ActionError(f"{a.id}: duration must be >= 1")
        by_actor.setdefault(a.actor, []).append(a)
    for actor, acts in by_actor.items():
        acts.sort(key=lambda x: (x.start, x.id))
        for i, a in enumerate(acts):
            for b in acts[i + 1:]:
                if b.start >= a.interval.end:
                    break
                shared = set(claimed_channels(a)) & set(claimed_channels(b))
                if shared and a.interval.overlaps(b.interval):
                    raise ChannelConflict(f"{actor}: {a.id} and {b.id} both claim {sorted(shared)} "
                                          f"in overlapping frames {a.interval} / {b.interval}")


def smoothstep(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def angle_lerp(a: float, b: float, t: float) -> float:
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * t


@dataclass
class ActorState:
    loc: list[float]
    yaw: float
    joints: dict[str, list[float]]
    lean: float = 0.0
    root_z: float = 0.0
    eyes: int = 0
    eye_base: int = 0
    brows: int = 0
    mouth: int = 0


REST_JOINTS = {"hip_l": [0.0, 0.0, 0.0], "hip_r": [0.0, 0.0, 0.0], "shoulder_l": [0.0, 0.0, 0.0],
               "shoulder_r": [0.0, 0.0, 0.0], "neck": [0.0, 0.0, 0.0]}


def yaw_towards(src: tuple[float, float], dst: tuple[float, float]) -> float:
    """Yaw that makes an actor (forward = -Y) face from src toward dst."""
    dx, dy = dst[0] - src[0], dst[1] - src[1]
    return math.atan2(dx, -dy)


def compile_actor_tracks(actor_id: str, start_state: dict, actions: list[ActionInstance], n_frames: int,
                         seed: int, markers: dict[str, tuple[float, float, float]],
                         actor_positions_hint: dict[str, Any] | None = None) -> dict:
    """Evaluate one actor's tracks for local frames [0, n_frames)."""
    rng = random.Random(f"{seed}:{actor_id}")
    acts = sorted([a for a in actions if a.actor == actor_id], key=lambda a: (a.start, a.id))
    for a in acts:
        if a.start < 0 or a.start + a.duration > n_frames:
            raise ActionError(f"{a.id}: frames [{a.start},{a.start + a.duration}) outside shot [0,{n_frames})")
    st = ActorState(loc=list(start_state["loc"]), yaw=math.radians(start_state.get("yaw_deg", 0.0)),
                    joints={k: list(v) for k, v in REST_JOINTS.items()},
                    eyes=EYE_CELLS.index(start_state.get("eyes", "open")),
                    eye_base=EYE_CELLS.index(start_state.get("eyes", "open")),
                    brows=BROW_CELLS.index(start_state.get("brows", "neutral")),
                    mouth=MOUTH_CELLS.index("X"))
    # seeded blink schedule (eyes channel default)
    blinks = set()
    f = rng.randint(20, 70)
    while f < n_frames:
        blinks.update({f, f + 1, f + 2})
        f += rng.randint(55, 130)
    sway_phase = rng.uniform(0, 2 * math.pi)
    sway_rate = rng.uniform(0.6, 0.9)
    # per-action precomputation, resolved lazily at action start (needs state at that frame)
    prepared: dict[str, dict] = {}
    held: dict[str, Any] = {}  # channel -> value held after the action ended

    out = {"root_loc": [], "root_yaw": [], "root_pitch": [], "joints": {k: [] for k in REST_JOINTS},
           "face": {"eyes": [], "brows": [], "mouth": []}}

    for fr in range(n_frames):
        active = [a for a in acts if a.interval.contains(fr)]
        owned: dict[str, ActionInstance] = {}
        for a in active:
            for c in claimed_channels(a):
                owned[c] = a
        for a in active:
            if a.id not in prepared:
                prepared[a.id] = _prepare(a, st, markers)
        # ---- defaults for unowned channels
        t_sec = fr / 30.0
        sway = 0.02 * math.sin(2 * math.pi * sway_rate * t_sec / 3 + sway_phase)
        for side in ("l", "r"):
            ch = "arm_" + side
            if ch not in owned and ch not in held:
                st.joints["shoulder_" + side] = [sway * (1 if side == "l" else -1), 0.0, 0.0]
        if "head" not in owned and "head" not in held:
            st.joints["neck"] = [0.0, 0.0, 0.5 * sway]
        if "mouth" not in owned:
            st.mouth = MOUTH_CELLS.index("X")
        # ---- owned channels
        for a in active:
            _apply(a, prepared[a.id], fr, st, held)
        # ---- blink overlay on top of the intended eye cell (expression may change eye_base)
        st.eyes = EYE_CELLS.index("closed") if (fr in blinks and EYE_CELLS[st.eye_base] in BLINKABLE) else st.eye_base
        # ---- channels whose action just ended keep their last value (hold) ...
        for a in acts:
            if a.interval.end == fr + 1:
                _on_end(a, prepared.get(a.id), st, held)
        out["root_loc"].append([st.loc[0], st.loc[1], st.loc[2] + st.root_z])
        out["root_yaw"].append(st.yaw)
        out["root_pitch"].append(st.lean)
        for k in REST_JOINTS:
            out["joints"][k].append(list(st.joints[k]))
        out["face"]["eyes"].append(st.eyes)
        out["face"]["brows"].append(st.brows)
        out["face"]["mouth"].append(st.mouth)
    out["final_state"] = {"loc": list(st.loc), "yaw_deg": math.degrees(st.yaw), "eyes": EYE_CELLS[st.eye_base],
                          "brows": BROW_CELLS[st.brows]}
    return out


def _target_point(p: dict, markers: dict) -> tuple[float, float, float]:
    t = p.get("target")
    if isinstance(t, str):
        if t not in markers:
            raise ActionError(f"unknown marker/target {t!r}")
        return tuple(markers[t])
    if isinstance(t, (list, tuple)) and len(t) == 3:
        return tuple(float(v) for v in t)
    raise ActionError(f"bad target {t!r}")


def _prepare(a: ActionInstance, st: ActorState, markers: dict) -> dict:
    p = a.params
    if a.action == "walk_to":
        tgt = _target_point(p, markers)
        start = (st.loc[0], st.loc[1])
        dist = math.hypot(tgt[0] - start[0], tgt[1] - start[1])
        if dist < 0.05:
            raise ActionError(f"{a.id}: walk distance {dist:.3f} m too short")
        yaw = yaw_towards(start, (tgt[0], tgt[1]))
        frames = gait.walk_frames(dist, a.duration - 1, p.get("max_stride_deg", 24.0), p.get("first", "l"))
        speed = dist / (a.duration / 30.0)
        if speed > 3.5:
            raise ActionError(f"{a.id}: {speed:.2f} m/s exceeds walk limit 3.5 m/s; use more frames")
        return {"start": start, "yaw0": st.yaw, "yaw": yaw, "dist": dist, "frames": frames,
                "turn_frames": min(8, a.duration // 4)}
    if a.action == "turn_to":
        if "yaw_deg" in p:
            yaw = math.radians(p["yaw_deg"])
        else:
            tgt = _target_point(p, markers)
            yaw = yaw_towards((st.loc[0], st.loc[1]), (tgt[0], tgt[1]))
        return {"yaw0": st.yaw, "yaw": yaw}
    if a.action == "look_at":
        tgt = _target_point(p, markers)
        return {"target": tgt, "neck0": list(st.joints["neck"])}
    if a.action == "point":
        tgt = _target_point(p, markers)
        return {"target": tgt, "j0": list(st.joints["shoulder_" + p.get("hand", "r")])}
    if a.action in ("hold", "pose_arm"):
        pitch = math.radians(p.get("pitch_deg", -80.0 if a.action == "hold" else 0.0))
        roll = math.radians(p.get("roll_deg", 0.0))
        return {"j0": list(st.joints["shoulder_" + p.get("hand", "r")]), "j1": [pitch, roll, 0.0]}
    if a.action == "talk":
        cues = p["cues"]  # [[local_start_frame, local_end_frame, "A".."X"], ...] relative to action start
        cell = [MOUTH_CELLS.index("X")] * a.duration
        for s, e, v in cues:
            if v not in MOUTH_CELLS:
                raise ActionError(f"{a.id}: unknown mouth shape {v}")
            for k in range(max(0, s), min(a.duration, e)):
                cell[k] = MOUTH_CELLS.index(v)
        return {"cells": cell}
    if a.action == "expression":
        return {}
    if a.action == "lean":
        return {"l0": st.lean, "l1": math.radians(p.get("pitch_deg", 0.0))}
    if a.action == "wiggle":
        return {"l0": st.lean}
    if a.action == "cheer":
        return {"j0": {s: list(st.joints["shoulder_" + s]) for s in ("l", "r")}}
    return {}


def _apply(a: ActionInstance, pr: dict, fr: int, st: ActorState, held: dict) -> None:
    k = fr - a.start
    n = a.duration
    p = a.params
    for c in claimed_channels(a):
        held.pop(c, None)
    blend_in = p.get("blend_in", 6)
    w = smoothstep((k + 1) / blend_in) if blend_in > 0 else 1.0
    if a.action == "walk_to":
        tf = pr["turn_frames"]
        st.yaw = angle_lerp(pr["yaw0"], pr["yaw"], smoothstep((k + 1) / max(tf, 1)))
        wf = pr["frames"][min(k, len(pr["frames"]) - 1)]
        dirx, diry = math.sin(pr["yaw"]), -math.cos(pr["yaw"])
        st.loc[0] = pr["start"][0] + dirx * wf.s
        st.loc[1] = pr["start"][1] + diry * wf.s
        st.root_z = wf.root_z
        st.joints["hip_l"] = [wf.hip_l, 0.0, 0.0]
        st.joints["hip_r"] = [wf.hip_r, 0.0, 0.0]
        free = set(p.get("free_arms", ()))
        if "l" not in free:
            st.joints["shoulder_l"] = [wf.shoulder_l, 0.0, 0.0]
        if "r" not in free:
            st.joints["shoulder_r"] = [wf.shoulder_r, 0.0, 0.0]
    elif a.action == "turn_to":
        x = smoothstep((k + 1) / n)
        st.yaw = angle_lerp(pr["yaw0"], pr["yaw"], x)
        # small shuffle: legs scissor slightly and return (feet stay under the hips)
        sh = 0.12 * math.sin(math.pi * x)
        st.joints["hip_l"], st.joints["hip_r"] = [sh, 0.0, 0.0], [-sh, 0.0, 0.0]
        st.root_z = 0.0
    elif a.action == "look_at":
        tgt = pr["target"]
        head = (st.loc[0], st.loc[1], NECK_Z + 0.2)
        world_yaw = yaw_towards((head[0], head[1]), (tgt[0], tgt[1]))
        rel = (world_yaw - st.yaw + math.pi) % (2 * math.pi) - math.pi
        lim = math.radians(p.get("max_yaw_deg", 70))
        rel = max(-lim, min(lim, rel))
        horiz = math.hypot(tgt[0] - head[0], tgt[1] - head[1])
        pitch = math.atan2(tgt[2] - head[2], max(horiz, 1e-6))  # up positive
        pitch = max(-0.5, min(0.5, pitch))
        # face is -Y; a NEGATIVE rotation about X tilts the face upward
        goal = [-pitch, 0.0, rel]
        st.joints["neck"] = [lerp(pr["neck0"][i], goal[i], w) for i in range(3)]
    elif a.action == "point":
        side = p.get("hand", "r")
        tgt = pr["target"]
        sh = (st.loc[0], st.loc[1], 1.2)
        world_yaw = yaw_towards((sh[0], sh[1]), (tgt[0], tgt[1]))
        rel = (world_yaw - st.yaw + math.pi) % (2 * math.pi) - math.pi
        horiz = math.hypot(tgt[0] - sh[0], tgt[1] - sh[1])
        elev = math.atan2(tgt[2] - sh[2], max(horiz, 1e-6))
        # arm hangs down; pitch -pi/2 = straight forward; more negative = upward
        goal = [-math.pi / 2 - elev, 0.0, max(-1.2, min(1.2, rel))]
        j0 = pr["j0"]
        st.joints["shoulder_" + side] = [lerp(j0[i], goal[i], w) for i in range(3)]
    elif a.action in ("hold", "pose_arm"):
        side = p.get("hand", "r")
        st.joints["shoulder_" + side] = [lerp(pr["j0"][i], pr["j1"][i], w) for i in range(3)]
    elif a.action == "talk":
        st.mouth = pr["cells"][k]
    elif a.action == "expression":
        if "eyes" in p:
            st.eye_base = EYE_CELLS.index(p["eyes"])
        if "brows" in p:
            st.brows = BROW_CELLS.index(p["brows"])
    elif a.action == "lean":
        st.lean = lerp(pr["l0"], pr["l1"], w)
    elif a.action == "hop":
        # `hops` parabolic jumps of `height` m spread evenly over the action; legs tuck while airborne
        hops, h = int(p.get("hops", 1)), float(p.get("height", 0.25))
        ph = (k / n) * hops
        x = ph - int(ph)
        st.root_z = 4 * h * x * (1 - x)
        tuck = 0.35 * math.sin(math.pi * x)
        st.joints["hip_l"], st.joints["hip_r"] = [-tuck, 0.0, 0.0], [-tuck, 0.0, 0.0]
    elif a.action == "wiggle":
        # comic butt-wiggle / shudder: body pitch oscillates around the held lean, decaying at the end
        amp = math.radians(p.get("amp_deg", 7.0))
        rate = p.get("rate_hz", 6.0)
        env = min(1.0, (k + 1) / 3) * min(1.0, (n - k) / 4)
        st.lean = pr["l0"] + amp * env * math.sin(2 * math.pi * rate * k / 30.0)
    elif a.action == "cheer":
        # both arms up, pumping out of phase; roll spreads them into a V
        rate = p.get("rate_hz", 2.5)
        for i, side in enumerate(("l", "r")):
            pump = 0.25 * math.sin(2 * math.pi * rate * k / 30.0 + i * math.pi)
            goal = [-math.pi + 0.3 + pump, (0.35 if side == "l" else -0.35), 0.0]
            j0 = pr["j0"][side]
            st.joints["shoulder_" + side] = [lerp(j0[j], goal[j], w) for j in range(3)]


def _on_end(a: ActionInstance, pr: dict | None, st: ActorState, held: dict) -> None:
    p = a.params
    if a.action == "walk_to":
        st.root_z = 0.0
        st.joints["hip_l"] = [0.0, 0.0, 0.0]
        st.joints["hip_r"] = [0.0, 0.0, 0.0]
    if a.action in ("turn_to", "hop"):
        st.root_z = 0.0
        st.joints["hip_l"] = [0.0, 0.0, 0.0]
        st.joints["hip_r"] = [0.0, 0.0, 0.0]
    if a.action == "wiggle" and pr:
        st.lean = pr["l0"]
    if p.get("hold_after", a.action in ("look_at", "point", "hold", "pose_arm", "expression", "lean")):
        for c in claimed_channels(a):
            if c in ("eyes", "arm_l", "arm_r", "head", "brows", "lean"):
                held[c] = True


def pose_from_tracks(tracks: dict, k: int) -> Pose:
    return Pose(root_loc=tuple(tracks["root_loc"][k]), root_yaw=tracks["root_yaw"][k],
                root_pitch=tracks["root_pitch"][k],
                joints=tuple((j, tuple(v[k])) for j, v in tracks["joints"].items()))


# ------------------------------------------------------------------ props
def compile_prop_tracks(prop: dict, events: list[dict], actor_tracks: dict[str, dict], n_frames: int) -> dict:
    """Prop world transform per frame. events: [{frame, type: attach|detach, actor, socket}] (local frames).

    attach: from `frame` on, the prop follows the socket, keeping the world offset it had at
            the attach frame (so it does not jump). detach: it stays at its world transform from
            the frame before (rests where released; no physics, unless `drop_to_floor`).
    """
    loc = list(prop["loc"])
    rot = list(prop.get("rot", (0.0, 0.0, 0.0)))
    evs = sorted(events, key=lambda e: (e["frame"], 0 if e["type"] == "detach" else 1))
    attached = None
    out = {"loc": [], "rot": []}
    ei = 0
    for fr in range(n_frames):
        while ei < len(evs) and evs[ei]["frame"] == fr:
            e = evs[ei]
            if e["type"] == "attach":
                if attached:
                    raise ActionError(f"prop {prop['id']} attached twice at frame {fr}")
                pose = pose_from_tracks(actor_tracks[e["actor"]], fr)
                sock = socket_world(pose, e["socket"])
                yaw = pose.root_yaw
                d = (loc[0] - sock[0], loc[1] - sock[1], loc[2] - sock[2])
                if e.get("snap", True):
                    d = tuple(e.get("offset", (0.0, -0.05, -0.12)))
                    d = _rotz(yaw, d)
                attached = {"actor": e["actor"], "socket": e["socket"], "local": _rotz(-yaw, d),
                            "yaw0": yaw, "rot0": list(rot)}
            elif e["type"] == "detach":
                if not attached:
                    raise ActionError(f"prop {prop['id']} detached while not attached at frame {fr}")
                attached = None
                if e.get("drop_to_floor"):
                    loc[2] = prop.get("rest_z", 0.0)
            ei += 1
        if attached:
            pose = pose_from_tracks(actor_tracks[attached["actor"]], fr)
            sock = socket_world(pose, attached["socket"])
            off = _rotz(pose.root_yaw, attached["local"])
            loc = [sock[0] + off[0], sock[1] + off[1], sock[2] + off[2]]
            rot = [attached["rot0"][0], attached["rot0"][1], attached["rot0"][2] + pose.root_yaw - attached["yaw0"]]
        out["loc"].append(list(loc))
        out["rot"].append(list(rot))
    return out


def _rotz(a: float, v) -> tuple[float, float, float]:
    c, s = math.cos(a), math.sin(a)
    return (c * v[0] - s * v[1], s * v[0] + c * v[1], v[2])
