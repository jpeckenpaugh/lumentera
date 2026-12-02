"""Stage and build the Lumentera browser preview with Pygbag.

The desktop game loads a large library of high-resolution source art. Shipping
all of it to the browser is impractical: the 3D hero animation folders alone
are ~250 MB of 512x512 PNGs. This script builds a web-only asset tree that:

* copies only the files the loaders actually reference (skips legacy backups,
  generated previews/source sheets, and unused alternate hero frame sets);
* downscales the 3D hero animation frames to a web canvas size.

Desktop assets are never modified. The staged tree lives under ``build/webroot``
and Pygbag writes its static bundle to ``build/lumentera/build/web``.

Usage:
    python tools/build_web.py            # stage + build
    python tools/build_web.py --stage    # stage assets only
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
WEBROOT = BUILD / "lumentera"

PY_MODULES = (
    "main.py",
    "settings.py",
    "assets.py",
    "sound.py",
    "entities.py",
    "level.py",
    "rendering.py",
    "game.py",
)

# 3D animation frame folders, downscaled for the web build only.
ANIMATION_DIRS = (
    "assets/sprites/tree_hero_3d_frames",
    "assets/sprites/mushroom_hero_3d_frames",
)

# Non-animation sprite files/folders copied verbatim.
COPIED_PATHS = (
    "assets/sprites/tree_hero_frames",
    "assets/sprites/mushroom_hero_modern_frames",
    "assets/sprites/winged_turtle_modern_frames",
    "assets/sprites/wolf_hero_frames",
    "assets/sprites/extractor_worker",
    "assets/sprites/restoration",
    "assets/sprites/hud",
    "assets/sprites/effects",
    "assets/sprites/ui/lumentera_logo_transparent.png",
)

# Files skipped inside copied environment/nature folders.
SKIP_DIR_NAMES = {"legacy"}
SKIP_NAME_PARTS = ("_preview", "_source", "generated_preview")


def should_skip(path: Path) -> bool:
    if any(part in SKIP_DIR_NAMES for part in path.parts):
        return True
    name = path.name.lower()
    return any(part in name for part in SKIP_NAME_PARTS)


def copy_tree(src: Path, dst: Path) -> int:
    copied = 0
    for path in sorted(src.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(src)
        if should_skip(rel) or path.suffix.lower() != ".png":
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1
    return copied


def downscale_animations(target_size: int) -> tuple[int, int]:
    """Copy every animation clip, downscaling frames to target_size."""
    import pygame

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    written = 0
    source_bytes = 0
    for rel_dir in ANIMATION_DIRS:
        src = ROOT / rel_dir
        dst = WEBROOT / rel_dir
        for frame_path in sorted(src.rglob("*.png")):
            clip_rel = frame_path.relative_to(src)
            target = dst / clip_rel
            target.parent.mkdir(parents=True, exist_ok=True)
            image = pygame.image.load(str(frame_path))
            width, height = image.get_size()
            if width != target_size or height != target_size:
                image = pygame.transform.smoothscale(image, (target_size, target_size))
            pygame.image.save(image, str(target))
            written += 1
            source_bytes += frame_path.stat().st_size
    pygame.quit()
    return written, source_bytes


def stage(target_size: int) -> None:
    if WEBROOT.exists():
        shutil.rmtree(WEBROOT)
    WEBROOT.mkdir(parents=True)

    for name in PY_MODULES:
        shutil.copy2(ROOT / name, WEBROOT / name)

    # Pygbag 0.9.3's stock template points at a CDN path for BrowserFS that
    # returns 404, so the runtime never boots. Ship a patched template and a
    # local BrowserFS instead.
    shutil.copy2(ROOT / "web" / "lumentera.tmpl", WEBROOT / "lumentera.tmpl")
    shutil.copy2(ROOT / "web" / "browserfs.min.js", WEBROOT / "browserfs.min.js")

    for rel in COPIED_PATHS:
        src = ROOT / rel
        dst = WEBROOT / rel
        if src.is_dir():
            copied = copy_tree(src, dst)
            print(f"  copied {copied:4d} files  {rel}")
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"  copied    1 file   {rel}")

    for rel in ("assets/sprites/environment", "assets/sprites/nature"):
        src = ROOT / rel
        copied = 0
        for path in sorted(src.rglob("*.png")):
            rel_path = path.relative_to(src)
            if should_skip(rel_path):
                continue
            target = WEBROOT / rel / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copied += 1
        print(f"  copied {copied:4d} files  {rel}")

    count, source_bytes = downscale_animations(target_size)
    print(f"  scaled {count:4d} frames  {source_bytes / 1e6:.1f} MB source -> {target_size}px")

    (WEBROOT / "pygbag.ini").write_text(
        '[DEPENDENCIES]\nignoreDirs = ["/build", "/__pycache__", "/tools"]\nignoreFiles = []\n'
    )

    total = sum(p.stat().st_size for p in WEBROOT.rglob("*") if p.is_file())
    print(f"staged webroot: {total / 1e6:.1f} MB")


def build(target_size: int) -> Path:
    stage(target_size)
    import subprocess

    cmd = [
        sys.executable,
        "-m",
        "pygbag",
        "--build",
        "--template",
        "lumentera.tmpl",
        "--PYBUILD",
        "3.14",
        "--width",
        "1280",
        "--height",
        "720",
        ".",
    ]
    print("running:", " ".join(cmd))
    subprocess.run(cmd, cwd=WEBROOT, check=True)
    out = WEBROOT / "build" / "web"
    # BrowserFS is referenced by the template from the page root, not the app
    # archive, so copy it next to index.html.
    shutil.copy2(ROOT / "web" / "browserfs.min.js", out / "browserfs.min.js")
    print(f"built: {out}")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", action="store_true", help="stage assets without building")
    parser.add_argument("--frame-size", type=int, default=256, help="web animation canvas size")
    args = parser.parse_args()
    if args.stage:
        stage(args.frame_size)
    else:
        build(args.frame_size)
