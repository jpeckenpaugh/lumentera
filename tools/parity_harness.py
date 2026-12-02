"""Cross-target parity: record a browser input trace, replay it natively in Rust.

Requires the spike server:
    python3 tools/serve_rust.py
Then:
    python3 tools/parity_harness.py
"""

from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
TRACE = ROOT / "build" / "parity_trace.txt"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:9001/rust/web/")
    parser.add_argument("--headful", action="store_true")
    args = parser.parse_args()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not args.headful)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(args.url, wait_until="domcontentloaded", timeout=120000)
        page.locator("canvas").first.wait_for(state="attached", timeout=120000)
        time.sleep(2)
        page.keyboard.press("Enter")
        time.sleep(0.8)

        page.evaluate("window.__spike.startRecording()")
        time.sleep(0.3)
        page.keyboard.down("d")
        time.sleep(0.8)
        page.keyboard.press("Space")
        time.sleep(0.35)
        page.keyboard.press("Space")
        time.sleep(0.35)
        page.keyboard.press("ArrowUp")
        time.sleep(0.25)
        page.keyboard.press("Control")
        time.sleep(0.4)
        page.keyboard.up("d")
        time.sleep(0.2)
        page.evaluate("window.__spike.stopRecording()")
        trace = page.evaluate("window.__spike.exportTrace()")
        browser.close()

    inputs = trace["inputs"]
    TRACE.parent.mkdir(parents=True, exist_ok=True)
    with TRACE.open("w") as handle:
        handle.write(f"{trace['seed']} {trace['world']} {trace['stage']}\n")
        for mask in inputs:
            handle.write(f"{mask}\n")

    print(f"browser: {len(inputs)} ticks, end hash {trace['endHash']:08x}")
    print(f"trace:   {TRACE}")

    result = subprocess.run(
        [
            "cargo",
            "run",
            "--quiet",
            "--release",
            "--example",
            "replay",
            "--manifest-path",
            str(ROOT / "rust" / "Cargo.toml"),
            "--",
            str(TRACE),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    native_hash = int(result.stdout.strip().splitlines()[-1], 10)
    print(f"native:  {len(inputs)} ticks, end hash {native_hash:08x}")

    if native_hash == trace["endHash"]:
        print("PARITY MATCH")
    else:
        raise SystemExit("PARITY MISMATCH")


if __name__ == "__main__":
    main()
