"""One active production: OS advisory lock + persisted owner record with stale recovery.

The lock file holds {production, pid, host, started}. A second process cannot take the
flock while the holder lives. If the holder died, the kernel releases the flock; the
stale record is then replaced only after confirming that pid is not alive (or is a
different program), and the takeover is logged.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from studio.common.tools import STUDIO_ROOT

WINDOWS = sys.platform == "win32"  # D-040: Windows GPU render node
if WINDOWS:
    import msvcrt
else:
    import fcntl

LOCK = Path(os.environ.get("STUDIO_LOCK", STUDIO_ROOT / ".cache" / "active_production.lock"))
ACTIVE = LOCK.with_suffix(".json")


class LockHeld(RuntimeError):
    pass


def _flock(fd: int) -> None:
    """Exclusive, non-blocking; raises BlockingIOError when another process holds it."""
    if WINDOWS:
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise BlockingIOError(str(e)) from e
    else:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _funlock(fd: int) -> None:
    if WINDOWS:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(fd, fcntl.LOCK_UN)


def _alive_windows(pid: int) -> bool:
    # os.kill(pid, 0) would TERMINATE the process on Windows, so ask the OS instead.
    import ctypes
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(k32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
    finally:
        k32.CloseHandle(h)


def _alive(pid: int) -> bool:
    if WINDOWS:
        return _alive_windows(pid)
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
            _flock(fd)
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
            _funlock(fd)
            os.close(fd)
