import os
import threading
import urllib.request
from urllib.error import HTTPError

import pytest

from studio.serve import resolve_request, serve


@pytest.fixture()
def root(tmp_path):
    r = tmp_path / "productions"
    (r / "p1" / "previews").mkdir(parents=True)
    (r / "p1" / "previews" / "v.mp4").write_bytes(bytes(range(256)) * 4)
    (r / "p1" / "secrets.txt").write_text("no")
    (r / "p1" / "audio").mkdir()
    (r / "p1" / "audio" / "x.txt").write_text("no")
    os.symlink(r / "p1" / "secrets.txt", r / "p1" / "previews" / "link.txt")
    return r


def test_resolution_rules(root):
    assert resolve_request(root, "/p1/previews/v.mp4")
    for bad in ["/p1/secrets.txt", "/p1/audio/x.txt", "/p1/previews/../secrets.txt", "/p1/previews/%2e%2e/secrets.txt",
                "/p1/previews/link.txt", "/p1/previews/", "/../etc/passwd", "/P1/previews/v.mp4", "/p1/previews/v.mp4%00.png"]:
        assert resolve_request(root, bad) is None, bad


def test_http_range_and_denials(root):
    srv = serve(root, port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        assert len(urllib.request.urlopen(base + "/p1/previews/v.mp4").read()) == 1024
        req = urllib.request.Request(base + "/p1/previews/v.mp4", headers={"Range": "bytes=10-19"})
        r = urllib.request.urlopen(req)
        assert r.status == 206 and r.read() == bytes(range(10, 20)) and r.headers["Content-Range"] == "bytes 10-19/1024"
        for path, code in [("/p1/secrets.txt", 404), ("/p1/previews/", 404)]:
            with pytest.raises(HTTPError) as e:
                urllib.request.urlopen(base + path)
            assert e.value.code == code
        with pytest.raises(HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(base + "/p1/previews/v.mp4", data=b"x", method="POST"))
        assert e.value.code == 405
    finally:
        srv.shutdown()


def test_refuses_public_bind(root):
    with pytest.raises(ValueError):
        serve(root, host="0.0.0.0")
