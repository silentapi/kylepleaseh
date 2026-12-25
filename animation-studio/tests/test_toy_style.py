"""D-019 toy style options: opt-in only, older appearances and specs unchanged."""
from PIL import Image

from studio.characters.face_atlas import BROW_CELLS, CELL, EYE_CELLS, MOUTH_CELLS, build_toy_atlases
from studio.schemas.models import Appearance


def test_appearance_defaults_keep_old_look():
    a = Appearance(skin=(1, 0.8, 0.2), shirt=(1, 0, 0), pants=(0, 0, 1))
    assert (a.head, a.finish, a.face) == ("block", "matte", "cartoon")


def test_toy_atlases_match_cartoon_cells(tmp_path):
    at = build_toy_atlases(tmp_path)
    for name, cells in (("mouth", MOUTH_CELLS), ("eyes", EYE_CELLS), ("brows", BROW_CELLS)):
        assert at[name]["cells"] == cells
        im = Image.open(at[name]["path"])
        assert im.size == (CELL * len(cells), CELL) and im.mode == "RGBA"


def test_toy_atlas_key_only_when_used():
    from studio.compiler.shotspec import build_shot_spec
    base = {"frames": 1, "environment": {"module": "stage", "params": {}}, "markers": {}, "props": [], "prop_events": [],
            "actions": [], "camera": {"eye": (0, -4, 1.5), "target": (0, 0, 1.2), "lens": 35}, "lights": []}
    ap = {"skin": (1, 0.8, 0.2), "shirt": (1, 0, 0), "pants": (0, 0, 1)}
    s1 = build_shot_spec({**base, "actors": [{"id": "a", "appearance": ap, "start": {"loc": (0, 0, 0), "yaw_deg": 0}}]}, seed=1)
    assert "atlases_toy" not in s1
    s2 = build_shot_spec({**base, "actors": [{"id": "a", "appearance": {**ap, "face": "toy"}, "start": {"loc": (0, 0, 0), "yaw_deg": 0}}]}, seed=1)
    assert set(s2["atlases_toy"]) == {"mouth", "eyes", "brows"}
