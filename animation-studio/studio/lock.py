"""One active production: OS advisory lock + persisted owner record with stale recovery.

The lock file holds {production, pid, host, started}. A second process cannot take the
flock while the holder lives. If the holder died, the kernel releases the flock; the
stale record is then replaced only after confirming that pid is not alive (or is a
different program), and the takeover is logged.
"""
from __future__ import annotations

import fcntl
import json
import os
import socket
import time
from contextlib import contextmanager
from pathlib import Path

from studio.common.tools import STUDIO_ROOT

LOCK = Path(os.environ.get("STUDIO_LOCK", STUDIO_ROOT / ".cache" / "active_production.lock"))
ACTIVE = LOCK.with_suffix(".json")


class LockHeld(RuntimeError):
    pass


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes()
        return b"studio" in cmd or b"pytest" in cmd or b"python" in cmd
    except OSError:
        return True


@contextmanager
def production_lock(production: str):
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            holder = json.loads(ACTIVE.read_text()) if ACTIVE.exists() else {}
            raise LockHeld(f"another studio process holds the production lock: {holder}")
        takeover = None
        if ACTIVE.exists():
            prev = json.loads(ACTIVE.read_text())
            if prev.get("pid") and prev["pid"] != os.getpid() and _alive(prev["pid"]) and prev.get("production") != production:
                raise LockHeld(f"production {prev['production']} is active (pid {prev['pid']} alive)")
            takeover = prev
        rec = {"production": production, "pid": os.getpid(), "host": socket.gethostname(),
               "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "recovered_from": takeover}
        ACTIVE.write_text(json.dumps(rec))
        yield rec
    finally:
        try:
            if ACTIVE.exists() and json.loads(ACTIVE.read_text()).get("pid") == os.getpid():
                ACTIVE.unlink()
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
