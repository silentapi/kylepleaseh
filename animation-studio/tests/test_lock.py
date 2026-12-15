import json
import os
import signal
import subprocess
import sys
import time

import pytest

CHILD = r"""
import os, sys, time
os.environ["STUDIO_LOCK"] = sys.argv[1]
from studio.lock import production_lock
with production_lock(sys.argv[2]):
    print("LOCKED", flush=True)
    time.sleep(60)
"""


@pytest.fixture()
def lockpath(tmp_path, monkeypatch):
    p = tmp_path / "active.lock"
    monkeypatch.setenv("STUDIO_LOCK", str(p))
    import importlib

    import studio.lock as L
    importlib.reload(L)
    return p, L


def _child(p, prod):
    proc = subprocess.Popen([sys.executable, "-c", CHILD, str(p), prod], stdout=subprocess.PIPE, text=True)
    assert proc.stdout.readline().strip() == "LOCKED"
    return proc


def test_second_holder_refused_while_alive(lockpath):
    p, L = lockpath
    proc = _child(p, "prod_a")
    try:
        with pytest.raises(L.LockHeld):
            with L.production_lock("prod_b"):
                pass
    finally:
        proc.kill()
        proc.wait()


def test_recovers_after_holder_killed(lockpath):
    p, L = lockpath
    proc = _child(p, "prod_a")
    os.kill(proc.pid, signal.SIGKILL)
    proc.wait()
    assert json.loads(p.with_suffix(".json").read_text())["pid"] == proc.pid  # stale record left behind
    with L.production_lock("prod_b") as rec:
        assert rec["recovered_from"]["pid"] == proc.pid
    assert not p.with_suffix(".json").exists()
