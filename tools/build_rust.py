"""Build the Lumentera Rust/WASM spike and copy the guest next to the host.

Usage:
    python3 tools/build_rust.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUST = ROOT / "rust"
WASM = RUST / "target" / "wasm32-unknown-unknown" / "release" / "lumentera_guest.wasm"
OUT = RUST / "web" / "guest.wasm"


def main() -> None:
    subprocess.run(
        ["cargo", "build", "--release", "--target", "wasm32-unknown-unknown"],
        cwd=RUST,
        check=True,
    )
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "pack_rust_atlas.py")],
        cwd=ROOT,
        check=True,
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WASM, OUT)
    print(f"guest: {OUT} ({OUT.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
