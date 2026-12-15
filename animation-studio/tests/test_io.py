import os

import pytest

from studio.common.io import atomic_write_json, canonical_json, hash_obj, read_json, safe_join


def test_canonical_json_sorted_and_stable():
    assert canonical_json({"b": 1, "a": [1, 2]}) == b'{"a":[1,2],"b":1}'
    assert hash_obj({"b": 1, "a": 2}) == hash_obj({"a": 2, "b": 1})


def test_non_finite_rejected():
    for bad in (float("nan"), float("inf")):
        with pytest.raises(ValueError):
            canonical_json({"x": [1, {"y": bad}]})


def test_atomic_write_roundtrip(tmp_path):
    p = atomic_write_json(tmp_path / "d" / "x.json", {"k": 1})
    assert read_json(p) == {"k": 1}
    assert not [f for f in os.listdir(p.parent) if f.endswith(".tmp")]


def test_safe_join_blocks_traversal_and_symlink(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "ok.txt").write_text("x")
    assert safe_join(root, "ok.txt") == (root / "ok.txt").resolve()
    for bad in ("../x", "/etc/passwd", "a/../../x", "a\x00b"):
        with pytest.raises(ValueError):
            safe_join(root, bad)
    os.symlink("/etc", root / "link")
    with pytest.raises(ValueError):
        safe_join(root, "link/passwd")
