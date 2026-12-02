"""Serve the Lumentera project root so the Rust/WASM spike can load assets.

The host page lives at /rust/web/ and references the existing art under
/assets/, so serving the project root keeps the spike self-contained without
copying 300 MB of PNGs.

Usage:
    python3 tools/serve_rust.py [--port 9001]
"""

from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9001)
    args = parser.parse_args()

    handler = functools.partial(QuietHandler, directory=str(ROOT))
    with socketserver.TCPServer(("127.0.0.1", args.port), handler) as server:
        print(f"Serving {ROOT}")
        print(f"Open http://localhost:{args.port}/rust/web/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
