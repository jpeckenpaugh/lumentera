"""Pack the Rust/WASM spike's per-world sprites into one pre-scaled atlas.

The host fetches one atlas PNG + index.json per world, slices the rects, and
feeds the decoded RGBA into guest sprite slots. This mirrors the wasm-fb
"hypervisor feeds images into the state machine" boundary while cutting the
request count and decode work.

Usage:
    python3 tools/pack_rust_atlas.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "sprites"
OUT = ROOT / "rust" / "web" / "atlas"
ATLAS_WIDTH = 1024
PADDING = 2

HEROES = {
    "earth": ("tree_hero_frames", "4_jump.png"),
    "water": ("mushroom_hero_modern_frames", "4_jump.png"),
    "air": ("winged_turtle_modern_frames", "4_jump_flap.png"),
    "fire": ("wolf_hero_frames", "4_jump.png"),
}

WORLDS = [
    {"id": "earth", "name": "EARTH"},
    {"id": "water", "name": "WATER"},
    {"id": "air", "name": "AIR"},
    {"id": "fire", "name": "FIRE"},
]


def env_path(world: str, name: str) -> Path:
    if world == "earth":
        return ASSETS / "environment" / name
    return ASSETS / "environment" / world / name


def nature_path(world: str, name: str) -> Path:
    if world == "earth":
        return ASSETS / "nature" / name
    return ASSETS / "nature" / world / name


def fit(surface: pygame.Surface, width: int, height: int, mode: str) -> pygame.Surface:
    sw, sh = surface.get_size()
    if mode == "stretch":
        return pygame.transform.smoothscale(surface, (width, height))

    canvas = pygame.Surface((width, height), pygame.SRCALPHA)
    if mode == "contain-bottom":
        scale = min(width / sw, height / sh)
    elif mode in ("cover", "cover-top"):
        scale = max(width / sw, height / sh)
    else:
        raise ValueError(f"unknown fit mode: {mode}")

    dw = max(1, round(sw * scale))
    dh = max(1, round(sh * scale))
    scaled = pygame.transform.smoothscale(surface, (dw, dh))
    dx = (width - dw) // 2
    if mode == "contain-bottom":
        dy = height - dh
    elif mode == "cover-top":
        dy = 0
    else:
        dy = (height - dh) // 2
    canvas.blit(scaled, (dx, dy))
    return canvas


def specs(world: str) -> list[tuple[int, Path, int, int, str]]:
    hero_dir, jump = HEROES[world]
    base = ASSETS / hero_dir
    grass = "grass_tile.png" if world == "earth" else "grass_strip.png"
    return [
        (0, base / "1_idle.png", 160, 160, "contain-bottom"),
        (1, base / "2_run_1.png", 160, 160, "contain-bottom"),
        (2, base / "3_run_2.png", 160, 160, "contain-bottom"),
        (3, base / jump, 160, 160, "contain-bottom"),
        (4, ASSETS / "extractor_worker" / "1_walk.png", 72, 72, "stretch"),
        (5, ASSETS / "extractor_worker" / "2_walk.png", 72, 72, "stretch"),
        (6, ASSETS / "extractor_worker" / "3_walk.png", 72, 72, "stretch"),
        (7, ASSETS / "restoration" / "dead_mushroom.png", 58, 34, "stretch"),
        (8, ASSETS / "restoration" / "baby_mushroom.png", 54, 48, "stretch"),
        (9, ASSETS / "restoration" / "spore_cluster.png", 22, 22, "stretch"),
        (10, nature_path(world, "tree_of_life.png"), 270, 360, "cover"),
        (11, env_path(world, grass), 550, 101, "cover-top"),
        (12, env_path(world, "hills/hill_01.png"), 512, 320, "cover"),
        (13, env_path(world, "clouds/cloud_01.png"), 384, 192, "cover"),
        (14, nature_path(world, "tree_bg_01.png"), 84, 180, "cover"),
        (15, nature_path(world, "bush_01.png"), 145, 118, "cover"),
        (16, nature_path(world, "grass_tuft_01.png"), 102, 48, "cover"),
        (18, env_path(world, "oil_refinery_goal.png"), 270, 360, "cover"),
        (19, ASSETS / "effects" / "tornado_whirlwind.png", 120, 120, "stretch"),
    ]


def pack(world: str) -> tuple[pygame.Surface, dict[str, list[int]], list[tuple[int, int, int, int]]]:
    surfaces = []
    for slot, path, width, height, mode in specs(world):
        source = pygame.image.load(str(path))
        surfaces.append((slot, fit(source, width, height, mode)))
    surfaces.sort(key=lambda item: item[1].get_height(), reverse=True)

    x = PADDING
    y = PADDING
    row_height = 0
    positions: list[tuple[int, int, int, int, int]] = []
    for slot, surface in surfaces:
        w, h = surface.get_size()
        if x + w + PADDING > ATLAS_WIDTH:
            x = PADDING
            y += row_height + PADDING
            row_height = 0
        positions.append((slot, x, y, w, h))
        x += w + PADDING
        row_height = max(row_height, h)

    atlas_height = 1
    for _, _, _, _, h in positions:
        atlas_height = max(atlas_height, y + h + PADDING)
    # Recompute per-row: the last row's y is the current y.
    atlas_height = y + row_height + PADDING
    atlas = pygame.Surface((ATLAS_WIDTH, max(1, atlas_height)), pygame.SRCALPHA)
    atlas.fill((0, 0, 0, 0))
    slots: dict[str, list[int]] = {}
    for slot, px, py, w, h in positions:
        source = next(surface for s, surface in surfaces if s == slot)
        atlas.blit(source, (px, py))
        slots[str(slot)] = [px, py, w, h]
    return atlas, slots, positions


def main() -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for world in WORLDS:
        atlas, slots, positions = pack(world["id"])
        image = f"{world['id']}.png"
        pygame.image.save(atlas, str(OUT / image))
        index.append(
            {
                "name": world["name"],
                "image": image,
                "width": atlas.get_width(),
                "height": atlas.get_height(),
                "slots": slots,
            }
        )
        print(
            f"  {world['name']}: {len(positions)} sprites -> {image} "
            f"({atlas.get_width()}x{atlas.get_height()})"
        )
    (OUT / "index.json").write_text(json.dumps({"worlds": index}, indent=2) + "\n")
    pygame.quit()
    total = sum((OUT / world["image"]).stat().st_size for world in index)
    print(f"atlas payload: {total / 1024:.1f} KiB")


if __name__ == "__main__":
    main()
