"""Standard rigid six-part block rig (block_person@1.1.0) — host-side definition + forward kinematics.

Conventions (docs/DECISIONS.md D-005):
- meters, Blender world Z up, character faces -Y (toward a default front camera).
  A character facing -Y has its own left hand on +X. Part names use the actor's own left/right.
- Root origin on the floor between the feet. Root yaw rotates about +Z.
- Pivots: hips (legs), shoulders (arms), neck (head). Torso is fixed to the root
  (plus a root-level bob/lean). No elbows/knees.
- Joint channels are rotations in radians: (pitch about X, roll about Y, yaw about Z),
  applied in XYZ Euler order on the part's pivot. NEGATIVE pitch swings a hanging limb's
  bottom toward -Y (forward); e.g. pointing straight ahead is shoulder pitch -pi/2.

The Blender side builds exactly this geometry from the same JSON (rig_spec()).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

RIG_ID = "block_person"
RIG_VERSION = "1.1.0"

STUD = 0.35
LIMB_W = STUD          # arm/leg width (x) and depth (y)
LIMB_L = 2 * STUD      # arm/leg length
TORSO = (2 * STUD, STUD, 2 * STUD)  # w, d, h
HEAD = 1.2 * STUD
HIP_Z = LIMB_L
SHOULDER_Z = HIP_Z + TORSO[2] - STUD / 2
NECK_Z = HIP_Z + TORSO[2]

PARTS = ("torso", "head", "arm_l", "arm_r", "leg_l", "leg_r")
JOINTS = ("hip_l", "hip_r", "shoulder_l", "shoulder_r", "neck")

# part -> (pivot in root space, box center relative to pivot, box size (x, y, z))
GEOMETRY = {
    "torso": ((0.0, 0.0, HIP_Z), (0.0, 0.0, TORSO[2] / 2), (TORSO[0], TORSO[1], TORSO[2])),
    "head": ((0.0, 0.0, NECK_Z), (0.0, 0.0, HEAD / 2), (HEAD, HEAD, HEAD)),
    "arm_l": ((TORSO[0] / 2 + LIMB_W / 2, 0.0, SHOULDER_Z), (0.0, 0.0, STUD / 2 - LIMB_L / 2), (LIMB_W, LIMB_W, LIMB_L)),
    "arm_r": ((-(TORSO[0] / 2 + LIMB_W / 2), 0.0, SHOULDER_Z), (0.0, 0.0, STUD / 2 - LIMB_L / 2), (LIMB_W, LIMB_W, LIMB_L)),
    "leg_l": ((LIMB_W / 2, 0.0, HIP_Z), (0.0, 0.0, -LIMB_L / 2), (LIMB_W, LIMB_W, LIMB_L)),
    "leg_r": ((-LIMB_W / 2, 0.0, HIP_Z), (0.0, 0.0, -LIMB_L / 2), (LIMB_W, LIMB_W, LIMB_L)),
}
JOINT_PART = {"hip_l": "leg_l", "hip_r": "leg_r", "shoulder_l": "arm_l", "shoulder_r": "arm_r", "neck": "head"}

# sockets: part -> local offset from the part's pivot
SOCKETS = {
    "hand_l": ("arm_l", (0.0, 0.0, STUD / 2 - LIMB_L)),
    "hand_r": ("arm_r", (0.0, 0.0, STUD / 2 - LIMB_L)),
    "head_top": ("head", (0.0, 0.0, HEAD)),
    "face": ("head", (0.0, -HEAD / 2, HEAD / 2)),
    "back": ("torso", (0.0, TORSO[1] / 2, TORSO[2] / 2)),
}
FACE_PLANE_OFFSET = 0.002  # face decal sits this far in front of the head surface (avoid z-fighting)
COUNTER_HEIGHT = 0.35       # overhead label anchor above head_top
# Face decal layers: (name, extra -Y offset, center (x, z) and side length as fractions of HEAD).
# Planes are SQUARE because atlas cells are square: a non-square plane distorts every glyph
# (1.0.0 used 0.9x0.36 planes, which squashed eyes/mouths 2.5x vertically). Listed back-to-front.
FACE_LAYERS = (
    ("eyes", 0.0, (0.0, 0.55), 0.90),
    ("mouth", 0.0004, (0.0, 0.23), 0.62),
    ("brows", 0.0008, (0.0, 0.75), 0.90),
)


def rig_spec() -> dict:
    return {"id": RIG_ID, "version": RIG_VERSION, "stud": STUD,
            "parts": {p: {"pivot": GEOMETRY[p][0], "center": GEOMETRY[p][1], "size": GEOMETRY[p][2]} for p in PARTS},
            "joints": JOINT_PART, "sockets": {k: {"part": v[0], "offset": v[1]} for k, v in SOCKETS.items()},
            "face_plane_offset": FACE_PLANE_OFFSET,
            "face_layers": [{"name": n, "dy": dy, "center": [cx * HEAD, cz * HEAD], "side": side * HEAD}
                            for n, dy, (cx, cz), side in FACE_LAYERS],
            "counter_height": COUNTER_HEIGHT, "forward": "-Y", "up": "+Z"}


# ---------------------------------------------------------------- tiny linear algebra (no numpy dependency)
Vec = tuple[float, float, float]


def rot_x(a: float, v: Vec) -> Vec:
    c, s = math.cos(a), math.sin(a)
    return (v[0], c * v[1] - s * v[2], s * v[1] + c * v[2])


def rot_y(a: float, v: Vec) -> Vec:
    c, s = math.cos(a), math.sin(a)
    return (c * v[0] + s * v[2], v[1], -s * v[0] + c * v[2])


def rot_z(a: float, v: Vec) -> Vec:
    c, s = math.cos(a), math.sin(a)
    return (c * v[0] - s * v[1], s * v[0] + c * v[1], v[2])


def rot_xyz(e: Vec, v: Vec) -> Vec:
    """Blender XYZ Euler: X applied first, then Y, then Z."""
    return rot_z(e[2], rot_y(e[1], rot_x(e[0], v)))


def add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


@dataclass(frozen=True)
class Pose:
    """World-space pose of one actor at one frame. Joint euler = (x, y, z) radians."""

    root_loc: Vec
    root_yaw: float = 0.0
    root_pitch: float = 0.0  # body lean (about root X), applied at the hips
    joints: tuple[tuple[str, Vec], ...] = ()

    def joint(self, name: str) -> Vec:
        for k, v in self.joints:
            if k == name:
                return v
        return (0.0, 0.0, 0.0)


def _to_world(pose: Pose, p_root: Vec) -> Vec:
    # lean about the hip height, then yaw, then translate
    hip = (0.0, 0.0, HIP_Z)
    p = add(rot_x(pose.root_pitch, (p_root[0] - hip[0], p_root[1] - hip[1], p_root[2] - hip[2])), hip) \
        if p_root[2] >= HIP_Z - 1e-9 else p_root
    return add(rot_z(pose.root_yaw, p), pose.root_loc)


def part_point(pose: Pose, part: str, local_from_pivot: Vec) -> Vec:
    """World position of a point given relative to a part's pivot (unrotated part space)."""
    pivot = GEOMETRY[part][0]
    joint = next((j for j, p in JOINT_PART.items() if p == part), None)
    rotated = rot_xyz(pose.joint(joint), local_from_pivot) if joint else local_from_pivot
    if part in ("leg_l", "leg_r"):
        # legs hang from the hips and do not inherit torso lean
        return add(rot_z(pose.root_yaw, add(pivot, rotated)), pose.root_loc)
    return _to_world(pose, add(pivot, rotated))


def part_corners(pose: Pose, part: str) -> list[Vec]:
    _, center, size = GEOMETRY[part]
    out = []
    for sx in (-0.5, 0.5):
        for sy in (-0.5, 0.5):
            for sz in (-0.5, 0.5):
                out.append(part_point(pose, part, (center[0] + sx * size[0], center[1] + sy * size[1], center[2] + sz * size[2])))
    return out


def socket_world(pose: Pose, socket: str) -> Vec:
    part, off = SOCKETS[socket]
    return part_point(pose, part, off)


def lowest_leg_point(pose: Pose, leg: str) -> Vec:
    return min(part_corners(pose, leg), key=lambda c: c[2])
