"""Serve the Lumentera web build under the /lumentera/ subpath.

GitHub Pages serves the project from a subpath, so testing from a subpath here
catches absolute-URL mistakes that would only appear after deployment.

Note: Pygbag 0.9.3 rewrites its package CDN to ``http://localhost:8000/cdn/``
when the page is served from ``http://localhost:8*`` (it assumes that is its own
dev server). We deliberately default to port 9000 so the built bundle uses the
public pygame-web CDN instead.

Usage:
    python tools/serve_web.py [--port 9000]
"""

from __future__ import annotations

import argparse
import functools
import http.server
import socket
import socketserver
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_BUILD = ROOT / "build" / "lumentera" / "build" / "web"
SITE = ROOT / "build" / "site"
MOUNT = SITE / "lumentera"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()

    if not (WEB_BUILD / "index.html").is_file():
        raise SystemExit(f"missing build: {WEB_BUILD}\nrun: python tools/build_web.py")

    SITE.mkdir(parents=True, exist_ok=True)
    if MOUNT.is_symlink() or MOUNT.exists():
        MOUNT.unlink()
    MOUNT.symlink_to(WEB_BUILD, target_is_directory=True)

    handler = functools.partial(QuietHandler, directory=str(SITE))
    with socketserver.TCPServer(("127.0.0.1", args.port), handler) as server:
        url = f"http://localhost:{args.port}/lumentera/"
        print(f"Serving {WEB_BUILD}")
        print(f"Open {url}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
