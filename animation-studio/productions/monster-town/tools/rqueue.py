"""Render queue (D-038): episodes in order, each split over two render processes balanced by frame count.

Shots whose 720p frames are already complete on disk are skipped (not re-rendered after purely additive scene-code
changes); pass --force=ep:shot,... to re-render specific shots.
  python productions/monster-town/tools/rqueue.py ep2_taker ep4_swapper ... [--force=ep2_taker:s04]
"""
import importlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def plan(ep, force):
    import kit as K
    importlib.import_module(ep)
    todo = []
    for s in K.SHOTS.values():
        d = K.OUT / "w720" / s.id
        have = len(list(d.glob("frame_*.png"))) if d.exists() else 0
        if have >= s.n and f"{ep}:{s.id}" not in force:
            continue
        todo.append((s.n - have if f"{ep}:{s.id}" not in force else s.n, s.id))
    a, b, na, nb = [], [], 0, 0
    for n, sid in sorted(todo, reverse=True):
        if na <= nb:
            a.append(sid)
            na += n
        else:
            b.append(sid)
            nb += n
    return a, b, na, nb


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    force = set()
    for x in sys.argv[1:]:
        if x.startswith("--force="):
            force |= set(x[8:].split(","))
    for ep in args:
        out = subprocess.run([sys.executable, __file__, "--plan", ep, *[f"--force={','.join(force)}" for _ in [0] if force]], capture_output=True, text=True, cwd=HERE)
        a, b = [[x for x in ln.split() if x != "-"] for ln in out.stdout.strip().splitlines()[-2:]]
        print(time.strftime("%H:%M:%S"), ep, "A:", a, "B:", b, flush=True)
        procs = [subprocess.Popen([sys.executable, "kit.py", ep, "render", *ids, "--w=720", "--spp=6"], cwd=HERE) for ids in (a, b) if ids]
        for p in procs:
            p.wait()
        print(time.strftime("%H:%M:%S"), ep, "done", [p.returncode for p in procs], flush=True)


if __name__ == "__main__":
    if "--plan" in sys.argv:
        ep = sys.argv[sys.argv.index("--plan") + 1]
        force = set()
        for x in sys.argv[1:]:
            if x.startswith("--force="):
                force |= set(x[8:].split(","))
        a, b, na, nb = plan(ep, force)
        print(" ".join(a) or "-")
        print(" ".join(b) or "-")
    else:
        main()
