"""Render-node dashboard (D-044): the GPU node at a glance.

Answers, in order: what can I post now (finished video + caption to copy), how far along is the whole run and when does
it end, what is rendering this second, the state of each episode (progress, finish time, video, voice, script), and how
the posted videos are doing on TikTok (public page numbers, refreshed every 15 min).
The page (dashboard.html, next to this file) updates in place every 5 s, so playing media and open sections stay put.
Standard library only; serves files from the studio folder only; binds to localhost by default.
  python scripts/gpu_node/dashboard.py [--port=8765] [--host=127.0.0.1] [--studio=PATH] [--no-tiktok]
then open http://localhost:8765
"""
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


def opt(name, default):
    for a in sys.argv[1:]:
        if a.startswith(f"--{name}="):
            return a.split("=", 1)[1]
    return default


HERE = Path(__file__).resolve().parent
STUDIO = Path(opt("studio", HERE.parents[1])).resolve()   # the repository root (D:\Development\cord-labs); only files under it are served
MT = STUDIO / "productions" / "monster-town"
TOOLS = MT / "tools"
FONTS = STUDIO / "assets" / "fonts"
# render-node folder (Blender, venv, logs): STUDIO_NODE, else <repo>\node, else the old layout's <repo>\..\node
NODE = Path(os.environ.get("STUDIO_NODE") or next((p for p in (STUDIO / "node", STUDIO.parent / "node") if p.is_dir()), STUDIO / "node"))
LOGS = NODE / "logs"
POSTED = STUDIO / "docs" / "shortform" / "posted.json"   # [{"title", "url"}] of our TikTok posts
EPISODES = ["ep2_taker", "ep4_swapper", "ep5_listener", "ep3_looker", "ep1_shadows"]   # render order
NUMBER = {"ep1_shadows": 1, "ep2_taker": 2, "ep3_looker": 3, "ep4_swapper": 4, "ep5_listener": 5}
TITLES = {"ep1_shadows": "The Shadows", "ep2_taker": "The Taker", "ep3_looker": "The Looker", "ep4_swapper": "The Swapper", "ep5_listener": "The Listener"}
EDIT_MIN = 6.0          # minutes to build a video after its frames are done (measured: about 5 on the PC)
RATE_WINDOW = 300       # seconds of recent frames used for the speed estimate
TIKTOK_EVERY = 900      # seconds between TikTok refreshes (public pages; keep it gentle)
TOTALS: dict[str, dict[str, int]] = {}
TIKTOK = {"posts": [], "account": None, "checked": None, "error": None}
_lock = threading.Lock()
_cache = {"t": 0.0, "v": None}


def load_totals():
    """Frames per shot per episode, computed in child processes (each episode module sets kit globals)."""
    cache = NODE / "frame_totals.json"
    if cache.exists():
        TOTALS.update(json.loads(cache.read_text()))
    code = "import json,sys,importlib; import kit as K; importlib.import_module(sys.argv[1]); print(json.dumps({s.id: s.n for s in K.SHOTS.values()}))"
    for ep in EPISODES:
        try:
            out = subprocess.run([sys.executable, "-c", code, ep], cwd=TOOLS, capture_output=True, text=True, timeout=180)
            TOTALS[ep] = json.loads(out.stdout.strip().splitlines()[-1])
        except Exception as e:  # noqa: BLE001
            print("frame totals: using cache for", ep, "-", type(e).__name__, flush=True)
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(TOTALS))
    except OSError:
        pass


def tiktok_stats(url):
    """Public numbers from a TikTok video page (the same data any visitor's browser receives)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    m = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', html, re.S)
    item = json.loads(m.group(1))["__DEFAULT_SCOPE__"]["webapp.video-detail"]["itemInfo"]["itemStruct"]
    st = item.get("statsV2") or item.get("stats") or {}
    num = lambda k: int(st.get(k) or 0)  # noqa: E731
    return dict(desc=item.get("desc", ""), posted=int(item.get("createTime") or 0), views=num("playCount"), likes=num("diggCount"),
                comments=num("commentCount"), shares=num("shareCount"), saves=num("collectCount")), item.get("authorStats") or {}


def tiktok_loop():
    while True:
        try:
            posts = json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else []
            out, account = [], None
            for p in posts:
                try:
                    s, a = tiktok_stats(p["url"])
                    out.append(dict(title=p.get("title", ""), url=p["url"], **s))
                    account = account or a
                except Exception as e:  # noqa: BLE001
                    out.append(dict(title=p.get("title", ""), url=p["url"], error=type(e).__name__))
                time.sleep(2)
            TIKTOK.update(posts=out, account=dict(followers=account.get("followerCount"), likes=account.get("heartCount"),
                                                  videos=account.get("videoCount")) if account else None,
                          checked=int(time.time()), error=None)
        except Exception as e:  # noqa: BLE001
            TIKTOK.update(error=type(e).__name__, checked=int(time.time()))
        time.sleep(TIKTOK_EVERY)


def captions():
    p = MT / "POST_CAPTIONS.md"
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\|\s*EP(\d)\s+[^|]*\|\s*(.+?)\s*\|\s*$", line)
            if m:
                out.update({ep: m.group(2) for ep in EPISODES if NUMBER[ep] == int(m.group(1))})
    return out


def gpu():
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.strip()
        name, util, used, total, temp = [x.strip() for x in q.split(",")]
        return dict(name=name.replace("NVIDIA GeForce ", ""), util=int(util), mem_used=int(used), mem_total=int(total), temp=int(temp))
    except Exception:  # noqa: BLE001
        return {}


_cpu = {"v": None, "t": 0.0}


def cpu():
    if time.time() - _cpu["t"] > 4:
        _cpu["t"] = time.time()
        try:
            if sys.platform == "win32":
                out = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).LoadPercentage"],
                                     capture_output=True, text=True, timeout=8).stdout
                _cpu["v"] = int(out.strip().splitlines()[-1])
            else:
                import os
                _cpu["v"] = min(100, round(100 * os.getloadavg()[0] / (os.cpu_count() or 1)))
        except Exception:  # noqa: BLE001
            pass
    return _cpu["v"]


def rel(p: Path):
    return "/f/" + p.resolve().relative_to(STUDIO).as_posix()


def episode(ep, log, now):
    w = MT / "previews" / ep / "w720"
    shots, newest, newest_t, done_all, total_all, recent = [], None, 0.0, 0, 0, 0
    for sid, n in TOTALS.get(ep, {}).items():
        d = w / sid
        frames = sorted(d.glob("frame_*.png")) if d.exists() else []
        done = min(len(frames), n)
        done_all += done
        total_all += n
        for f in frames[-60:]:                       # recent frames give the speed estimate right away
            t = f.stat().st_mtime
            recent += now - t <= RATE_WINDOW
            if t > newest_t:
                newest, newest_t = f, t
        shots.append(dict(id=sid, done=done, total=n))
    mp4 = MT / "previews" / f"{ep}.mp4"
    voice = MT / "audio" / ep / "read.wav"
    script = MT / "scripts" / f"{ep}.md"
    last = {k: max([i for i, ln in enumerate(log) if f"{ep} {k}" in ln], default=-1)
            for k in ("render start", "render end", "edit start", "edit READY", "edit FAILED", "edit SKIPPED")}
    if last["edit FAILED"] > last["edit start"] or last["edit SKIPPED"] > last["edit start"]:
        state = "failed"
    elif last["edit start"] > max(last["edit READY"], last["edit FAILED"]):
        state = "editing"
    elif mp4.exists():
        state = "ready"
    elif total_all and done_all >= total_all:
        state = "frames_done"
    elif last["render start"] > last["render end"] or (done_all and last["render start"] < 0):
        state = "rendering"
    else:
        state = "queued"
    problem = next((ln.split(" ", 1)[1] for ln in reversed(log) if f"{ep} edit FAILED" in ln or f"{ep} edit SKIPPED" in ln), None)
    return dict(id=ep, number=NUMBER[ep], title=TITLES[ep], state=state, done=done_all, total=total_all, shots=shots, recent=recent,
                problem=problem if state == "failed" else None,
                newest=rel(newest) if newest else None, newest_age=round(now - newest_t) if newest else None,
                video=rel(mp4) if mp4.exists() else None, video_mtime=int(mp4.stat().st_mtime) if mp4.exists() else None,
                voice=rel(voice) if voice.exists() else None, script=rel(script) if script.exists() else None)


def status():
    with _lock:
        if time.time() - _cache["t"] < 2 and _cache["v"]:
            return _cache["v"]
        now = time.time()
        logf = LOGS / "render_all.log"
        log = logf.read_text(encoding="utf-8", errors="replace").splitlines() if logf.exists() else []
        cap = captions()
        eps = [dict(episode(ep, log, now), caption=cap.get(ep, "")) for ep in EPISODES]
        rate = sum(e.pop("recent") for e in eps) / RATE_WINDOW        # frames per second over the last 5 minutes
        t = now                                                       # finish times, in render order
        for e in eps:
            left = e["total"] - e["done"]
            e["frames_at"] = e["video_at"] = None
            if e["state"] in ("rendering", "queued") and left > 0 and rate > 0:
                t += left / rate
                e["frames_at"], e["video_at"] = round(t), round(t + EDIT_MIN * 60)
            elif e["state"] in ("frames_done", "editing"):
                e["video_at"] = round(now + EDIT_MIN * 60 * (0.5 if e["state"] == "editing" else 1))
        done, total = sum(e["done"] for e in eps), sum(e["total"] for e in eps)
        unfinished = [e for e in eps if e["state"] not in ("ready", "failed")]
        ready = [e for e in eps if e["state"] == "ready"]
        v = dict(time=time.strftime("%H:%M:%S"), now_ts=round(now), gpu=gpu(), cpu=cpu(), log=log[-60:], episodes=eps, done=done, total=total,
                 rate=round(rate, 3),
                 all_done_at=max(e["video_at"] for e in unfinished) if unfinished and all(e["video_at"] for e in unfinished) else None,
                 rendering=next((e["id"] for e in eps if e["state"] == "rendering"), None),
                 latest_ready=max(ready, key=lambda e: e["video_mtime"])["id"] if ready else None,
                 next_ready=min((e for e in eps if e["video_at"]), key=lambda e: e["video_at"], default={}).get("id"),
                 totals_ready=all(TOTALS.get(ep) for ep in EPISODES), tiktok=TIKTOK)
        _cache.update(t=now, v=v)
        return v


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        try:
            if path == "/":
                return self.send(200, (HERE / "dashboard.html").read_bytes(), "text/html; charset=utf-8")
            if path == "/api/status":
                return self.send(200, json.dumps(status()).encode(), "application/json")
            if path.startswith("/font/"):
                p = FONTS / Path(path[6:]).name
                return self.file(p) if p.suffix == ".ttf" and p.is_file() else self.send(404, b"not found", "text/plain")
            if path.startswith("/f/"):
                p = (STUDIO / path[3:]).resolve()
                if STUDIO not in p.parents or not p.is_file():   # only files inside the studio folder
                    return self.send(404, b"not found", "text/plain")
                return self.file(p)
            return self.send(404, b"not found", "text/plain")
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def file(self, p: Path):
        ctype = {".md": "text/plain; charset=utf-8", ".ttf": "font/ttf"}.get(p.suffix) or mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        size = p.stat().st_size
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and rng.startswith("bytes="):     # video/audio seeking
            a, _, b = rng[6:].partition("-")
            start = int(a) if a else max(0, size - int(b or 0))
            end = min(int(b), size - 1) if (a and b) else size - 1
        with open(p, "rb") as f:
            f.seek(start)
            body = f.read(end - start + 1)
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store" if p.suffix == ".png" else "max-age=60")
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    threading.Thread(target=load_totals, daemon=True).start()
    if "--no-tiktok" not in sys.argv:
        threading.Thread(target=tiktok_loop, daemon=True).start()
    host, port = opt("host", "127.0.0.1"), int(opt("port", "8765"))
    print(f"dashboard on http://{'localhost' if host == '127.0.0.1' else host}:{port}  (studio {STUDIO})", flush=True)
    ThreadingHTTPServer((host, port), H).serve_forever()
