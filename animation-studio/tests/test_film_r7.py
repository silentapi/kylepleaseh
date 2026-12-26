"""Shot-list integrity for the Blender-animated film (D-029)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "productions" / "first-story" / "tools"))
import film_r7 as F  # noqa: E402
import shots_r7 as Z  # noqa: E402


def test_shots_cover_timeline_without_gaps():
    ss = [F.SHOTS[i] for i, _ in Z.CUT]
    assert len(ss) == len(F.SHOTS)
    assert ss[0].f0 == 0 and all(a.f1 == b.f0 for a, b in zip(ss, ss[1:]))
    assert all(s.n >= 8 for s in ss)


def test_every_shot_compiles_with_full_length_tracks():
    for s in F.SHOTS.values():
        sp = s.compile()
        assert len(sp["camera"]["loc"]) == s.n and all(len(p["tracks"]["loc"]) == s.n for p in sp["props"]), s.id


def test_pip_shows_zero_until_the_payoff():
    order = [i for i, _ in Z.CUT]
    for i in order[: order.index("s35_number")]:
        for a in F.SHOTS[i].actors:
            if a.id == "pip":
                assert a.count == 0, i
