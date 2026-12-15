"""Minimal private preview server: read-only, bound to 127.0.0.1, authorized artifact paths only.

- Only files under productions/<id>/{previews,output,reports}/ and with allowed extensions.
- Path traversal and symlink escape rejected (resolved path must stay inside an allowed root).
- No directory listing, no writes, no approvals over HTTP (approval is an operator CLI action).
- HTTP Range support for video seeking.
Remote viewing: SSH tunnel (ssh -L 8765:127.0.0.1:8765 host). In this cloud session, previews are
delivered to the owner as files instead (DECISIONS D-001).
"""
from __future__ import annotations

import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ALLOWED_DIRS = ("previews", "output", "reports")
ALLOWED_EXT = {".mp4", ".png", ".jpg", ".json", ".srt", ".ass", ".html", ".txt"}


def resolve_request(prod_root: Path, url_path: str) -> Path | None:
    """/<production>/<previews|output|reports>/<file...> -> safe absolute path, or None."""
    p = unquote(urlparse(url_path).path)
    if "\x00" in p or "\\" in p:
        return None
    parts = [x for x in p.split("/") if x]
    if len(parts) < 3 or parts[1] not in ALLOWED_DIRS or any(x in (".", "..") for x in parts):
        return None
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,47}", parts[0]):
        return None
    allowed_root = (prod_root / parts[0] / parts[1]).resolve()
    target = (prod_root.joinpath(*parts)).resolve()  # resolves symlinks
    if allowed_root not in target.parents:
        return None
    if target.suffix.lower() not in ALLOWED_EXT or not target.is_file():
        return None
    return target


def make_handler(prod_root: Path):
    class H(BaseHTTPRequestHandler):
        server_version = "studio-preview"

        def log_message(self, fmt, *args):  # no request logging of query strings / secrets
            pass

        def _deny(self, code=404):
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            target = resolve_request(prod_root, self.path)
            if target is None:
                return self._deny(404)
            size = target.stat().st_size
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            rng = self.headers.get("Range")
            start, end = 0, size - 1
            status = 200
            if rng:
                m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
                if not m or (m[1] == "" and m[2] == ""):
                    return self._deny(416)
                if m[1] == "":
                    start = max(0, size - int(m[2]))
                else:
                    start = int(m[1])
                    end = min(size - 1, int(m[2])) if m[2] else size - 1
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                status = 206
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            with open(target, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 16, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)

        def do_HEAD(self):
            target = resolve_request(prod_root, self.path)
            if target is None:
                return self._deny(404)
            self.send_response(200)
            self.send_header("Content-Length", str(target.stat().st_size))
            self.end_headers()

        def _no(self):
            self._deny(405)

        do_POST = do_PUT = do_DELETE = do_PATCH = _no

    return H


def serve(prod_root: Path, port: int = 8765, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise ValueError("preview server binds to localhost only; use an SSH tunnel or an authenticated proxy")
    return ThreadingHTTPServer((host, port), make_handler(prod_root))
