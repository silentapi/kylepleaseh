"""Render queue (D-038, D-043): episodes in order, each split over N render processes balanced by frame count.

Shots whose 720p frames are already complete on disk are skipped (not re-rendered after purely additive scene-code
changes); pass --force=ep:shot,... to re-render specific shots. --procs=N sets the number of parallel render
processes (default 2; 3 keeps an RTX 3080 busy while each process does its CPU-side frame preparation).
  python productions/monster-town/tools/rqueue.py ep2_taker ep4_swapper ... [--procs=3] [--force=ep2_taker:s04]
"""
import importlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def opt(name, default):
    for x in sys.argv[1:]:
        if x.startswith(f"--{name}="):
            return x.split("=", 1)[1]
    return default


def plan(ep, force, nproc):
    import kit as K
    importlib.import_module(ep)
    todo = []
    for s in K.SHOTS.values():
        d = K.OUT / "w720" / s.id
        have = len(list(d.glob("frame_*.png"))) if d.exists() else 0
        if have >= s.n and f"{ep}:{s.id}" not in force:
            continue
        todo.append((s.n - have if f"{ep}:{s.id}" not in force else s.n, s.id))
    buckets = [[] for _ in range(nproc)]
    load = [0] * nproc
    for n, sid in sorted(todo, reverse=True):  # largest first, into the least-loaded bucket
        k = load.index(min(load))
        buckets[k].append(sid)
        load[k] += n
    return buckets


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    force = set(filter(None, opt("force", "").split(",")))
    nproc = int(opt("procs", "2"))
    for ep in args:
        out = subprocess.run([sys.executable, __file__, "--plan", ep, f"--procs={nproc}", *([f"--force={','.join(force)}"] if force else [])],
                             capture_output=True, text=True, cwd=HERE)
        buckets = [[x for x in ln.split() if x != "-"] for ln in out.stdout.strip().splitlines()[-nproc:]]
        print(time.strftime("%H:%M:%S"), ep, " | ".join(" ".join(b) for b in buckets), flush=True)
        procs = [subprocess.Popen([sys.executable, "kit.py", ep, "render", *ids, "--w=720", "--spp=6"], cwd=HERE) for ids in buckets if ids]
        for p in procs:
            p.wait()
        print(time.strftime("%H:%M:%S"), ep, "done", [p.returncode for p in procs], flush=True)


if __name__ == "__main__":
    if "--plan" in sys.argv:
        ep = sys.argv[sys.argv.index("--plan") + 1]
        for b in plan(ep, set(filter(None, opt("force", "").split(","))), int(opt("procs", "2"))):
            print(" ".join(b) or "-")
    else:
        main()
