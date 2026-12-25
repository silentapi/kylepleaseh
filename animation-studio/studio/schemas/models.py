"""Strict authoring schemas (YAML in, canonical JSON out). schema_version 1.

Rules: unknown keys rejected, safe YAML only, no expressions, finite numbers, unique IDs,
references resolved at validation time. Units in authoring: meters and degrees.
Timing: shot-local integer frames, or anchors to spoken words resolved after audio exists:
    at: {line: l3, word: 2, edge: start, offset: -4}
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Annotated, Any, Literal, Union

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ID = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,47}$")]
PROD_ID = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,47}$")]  # production ids name directories (may use '-')
Color = tuple[float, float, float]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    @model_validator(mode="after")
    def _finite(self):
        def chk(v, path):
            if isinstance(v, float) and not math.isfinite(v):
                raise ValueError(f"non-finite number at {path}")
            if isinstance(v, (list, tuple)):
                for i, x in enumerate(v):
                    chk(x, f"{path}[{i}]")
            if isinstance(v, dict):
                for k, x in v.items():
                    chk(x, f"{path}.{k}")
        for name in type(self).model_fields:
            chk(getattr(self, name), name)
        return self


def _unit(c: Color) -> Color:
    if any(not (0.0 <= x <= 1.0) for x in c):
        raise ValueError("color components must be in [0, 1]")
    return c


# ----------------------------------------------------------------------------- cast
class Hair(Strict):
    style: Literal["cap", "flat", "tophat", "tall_hat", "bald", "spiky", "long", "bun", "afro", "swoop"]
    color: Color = (0.1, 0.08, 0.06)


class Appearance(Strict):
    skin: Color
    shirt: Color
    pants: Color
    shoes: Color | None = None
    arms: Literal["skin", "shirt"] = "skin"
    hair: Hair = Hair(style="bald")
    accessories: list[Literal["glasses", "goggles", "goggles_up", "headphones", "bowtie"]] = []
    accessory_color: Color = (0.08, 0.08, 0.1)
    accessory_color2: Color = (0.95, 0.25, 0.3)
    # D-019 visual-only options (rig geometry/kinematics unchanged; defaults keep older films identical):
    head: Literal["block", "round"] = "block"      # round = rounded cylinder inside the same head box
    finish: Literal["matte", "plastic"] = "matte"  # plastic = glossier toy-plastic shading
    face: Literal["cartoon", "toy"] = "cartoon"    # toy = small classic block-toy face atlas
    # D-027: text painted on the front of a tall_hat (e.g. a fake number); rendered host-side to a decal image
    hat_text: str | None = None
    hat_text_color: Color = (1.0, 0.80, 0.05)

    @field_validator("skin", "shirt", "pants", "shoes")
    @classmethod
    def _c(cls, v):
        return _unit(v) if v is not None else v


class Voice(Strict):
    provider: Literal["kokoro", "elevenlabs", "mock_elevenlabs"]
    voice: str
    model: str = ""
    settings: dict[str, float | str] = {}


class LabelTone(Strict):
    min: int | None = None   # inclusive
    max: int | None = None   # inclusive
    fill: Literal["black", "green", "red", "gold"]


class LabelDef(Strict):
    key: ID
    format: str = "{}"
    tones: list[LabelTone] = []      # first matching rule colours the badge (pill style)
    roll_frames: int = Field(default=0, ge=0, le=120)  # >0: value counts up/down over this many frames on change


class CastMember(Strict):
    id: ID
    name: str
    rig: Literal["block_person@1.1.0"] = "block_person@1.1.0"
    appearance: Appearance
    voice: Voice | None = None
    initial_state: dict[str, int] = {}
    labels: list[LabelDef] = []

    @model_validator(mode="after")
    def _labels_bound(self):
        for lb in self.labels:
            if lb.key not in self.initial_state:
                raise ValueError(f"label {lb.key} has no initial_state value")
        return self


class Location(Strict):
    id: ID
    module: Literal["street", "room", "stage", "suburb"]
    params: dict[str, Any] = {}


class Production(Strict):
    schema_version: Literal[1]
    id: PROD_ID
    title: str
    fps: Literal[30] = 30
    resolution: tuple[int, int] = (1080, 1920)
    seed: int
    world: dict[str, Any] = {}
    narrator: Voice | None = None
    cast: list[CastMember]
    locations: list[Location]
    music: dict[str, Any] = {}
    render: dict[str, str | float] = {}  # colour settings merged into every profile: view_transform, look, exposure

    @model_validator(mode="after")
    def _unique(self):
        for name, items in (("cast", self.cast), ("locations", self.locations)):
            ids = [i.id for i in items]
            if len(ids) != len(set(ids)):
                raise ValueError(f"duplicate {name} id")
        if "narrator" in [c.id for c in self.cast]:
            raise ValueError("'narrator' is reserved")
        return self


# ----------------------------------------------------------------------------- shots
class Anchor(Strict):
    line: ID
    word: int = 0          # index into the line's words; -1 = last word
    edge: Literal["start", "end"] = "start"
    offset: int = 0        # frames


Time = Union[int, Anchor]


class Line(Strict):
    id: ID
    speaker: str           # cast id or "narrator"
    text: str = Field(min_length=1, max_length=400)
    at: Time | None = None  # default: after previous line + gap
    gap: int = 8


class StartState(Strict):
    loc: tuple[float, float, float]
    yaw_deg: float = 0.0
    eyes: str = "open"
    brows: str = "neutral"


class ShotActor(Strict):
    id: ID
    start: StartState | Literal["continue"] = "continue"


class Action(Strict):
    id: ID
    actor: ID
    action: Literal["walk_to", "turn_to", "look_at", "point", "hold", "pose_arm", "expression", "lean", "hop", "wiggle",
                    "cheer", "talk"]  # manual talk = held mouth shape, e.g. params {cues: [[0, 30, "D"]]} for a jaw drop
    start: Time
    duration: int = Field(ge=1, le=3600)
    params: dict[str, Any] = {}


class Effect(Strict):
    type: Literal["increment_state", "set_state", "play_sound", "camera_shake", "fx", "caption"]
    actor: ID | None = None
    key: ID | None = None
    amount: int | None = None
    value: int | None = None
    sound: str | None = None   # procedural generator id, e.g. "fart:classic:3"
    gain_db: float = 0.0
    # camera_shake: decaying rotational jitter of `strength` degrees over `frames`
    # fx: composited 2D effect `fx` anchored to `actor` for `frames`
    # caption: big pop word (`text`) mid-frame for `frames`, e.g. the yellow "HUSS!"
    strength: float = 1.5
    frames: int | None = Field(default=None, ge=1, le=300)
    fx: Literal["huss_cloud", "sparkle", "confetti", "stink_lines"] | None = None
    size: float = 1.0
    text: str | None = Field(default=None, max_length=24)
    color: Literal["yellow", "white", "green", "red"] = "yellow"

    @model_validator(mode="after")
    def _shape(self):
        if self.type in ("increment_state", "set_state"):
            if not (self.actor and self.key):
                raise ValueError(f"{self.type} needs actor and key")
            if self.type == "increment_state" and self.amount is None:
                raise ValueError("increment_state needs amount")
            if self.type == "set_state" and self.value is None:
                raise ValueError("set_state needs value")
        if self.type == "play_sound" and not self.sound:
            raise ValueError("play_sound needs sound")
        if self.type == "fx" and not (self.fx and self.actor):
            raise ValueError("fx needs fx and actor")
        if self.type == "caption" and not self.text:
            raise ValueError("caption needs text")
        return self


class Event(Strict):
    id: ID
    at: Time
    priority: int = 0
    effects: list[Effect]


class PropDef(Strict):
    id: ID
    kind: Literal["box", "cylinder", "sign"]   # sign (D-027) = box with a text decal on its -Y face
    size: tuple[float, float, float] | None = None
    text: str | None = None
    text_color: Color = (0.08, 0.08, 0.10)
    center: tuple[float, float, float] = (0.0, 0.0, 0.0)
    radius: float | None = None
    height: float | None = None
    color: Color
    loc: tuple[float, float, float]
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0)
    emit: float = 0.0


class PropEvent(Strict):
    prop: ID
    at: Time
    type: Literal["attach", "detach"]
    actor: ID | None = None
    socket: Literal["hand_l", "hand_r", "head_top", "back"] | None = None
    snap: bool = False


class CameraMove(Strict):
    preset: Literal["establishing", "wide", "medium", "close_up", "over_shoulder", "low_angle", "high_angle", "two_shot",
                    "custom"] = "custom"
    eye: tuple[float, float, float] | dict
    target: tuple[float, float, float] | dict
    eye_end: tuple[float, float, float] | dict | None = None
    target_end: tuple[float, float, float] | dict | None = None
    lens: float = Field(default=35.0, ge=10, le=200)
    lens_end: float | None = None
    roll_deg: float = 0.0
    dof_fstop: float | None = Field(default=None, ge=0.5, le=64)  # shallow depth of field focused on target
    ease: Literal["smooth", "linear"] = "smooth"
    purpose: str = ""


class LightDef(Strict):
    id: ID
    type: Literal["AREA", "POINT", "SPOT", "SUN"]
    loc: tuple[float, float, float]
    target: tuple[float, float, float] | None = None
    energy: float = Field(ge=0)
    color: Color = (1.0, 1.0, 1.0)
    size: float = 2.0


class Shot(Strict):
    schema_version: Literal[1]
    id: ID
    location: ID
    purpose: str
    min_frames: int = Field(default=30, ge=1)
    tail: int = 12            # frames after the last line / event
    actors: list[ShotActor]
    markers: dict[str, tuple[float, float, float]] = {}
    lines: list[Line] = []
    actions: list[Action] = []
    events: list[Event] = []
    props: list[PropDef] = []
    prop_events: list[PropEvent] = []
    camera: CameraMove
    lights: list[LightDef]
    world_color: Color = (0.03, 0.035, 0.05)
    world_strength: float = Field(default=1.0, ge=0, le=10)
    labels_visible: bool = True
    ambience: str | None = None

    @model_validator(mode="after")
    def _ids(self):
        ids = [x.id for x in self.lines] + [x.id for x in self.actions] + [x.id for x in self.events]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise ValueError(f"duplicate ids in shot {self.id}: {sorted(dup)}")
        line_ids = {l.id for l in self.lines}
        for t in [a.start for a in self.actions] + [e.at for e in self.events] + [p.at for p in self.prop_events] + \
                 [l.at for l in self.lines]:
            if isinstance(t, Anchor) and t.line not in line_ids:
                raise ValueError(f"anchor references unknown line {t.line!r}")
        actor_ids = {a.id for a in self.actors}
        for a in self.actions:
            if a.actor not in actor_ids:
                raise ValueError(f"action {a.id} references actor {a.actor!r} not in shot")
        prop_ids = {p.id for p in self.props}
        for pe in self.prop_events:
            if pe.prop not in prop_ids:
                raise ValueError(f"prop event references unknown prop {pe.prop!r}")
        return self


class StoryboardShot(Strict):
    shot: ID
    purpose: str
    est_seconds: float = Field(gt=0, le=30)
    beat: str
    still_frame: int | None = Field(default=None, ge=0)  # shot-local frame for the board still (default: first line)


class Storyboard(Strict):
    schema_version: Literal[1]
    production: PROD_ID
    premise: str
    logline: str
    shots: list[StoryboardShot]


# ----------------------------------------------------------------------------- loading
def load_yaml(path: str | Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)  # safe loader: no python tags, no code execution


def load(model: type[Strict], path: str | Path):
    return model.model_validate(load_yaml(path))
