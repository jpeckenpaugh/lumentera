# Agent Notes

## Project Shape

This is a Pygame prototype. `main.py` is only the entrypoint; most edits belong in the split modules:

- `settings.py`: constants, colors, asset paths, hero and element definitions.
- `assets.py`: sprite loading and `PlayerSprites`.
- `sound.py`: procedural sound effects.
- `entities.py`: gameplay objects, spells, particles, banners.
- `level.py`: scenery/level construction, reset helpers, pipe helpers, collision helpers.
- `rendering.py`: drawing helpers, background layers, platforms, HUD, character select, goals.
- `game.py`: main loop, input handling, game state, transitions.

## Run And Verify

Use the project virtual environment:

```powershell
.\.venv\Scripts\python.exe main.py
```

Quick syntax check:

```powershell
.\.venv\Scripts\python.exe -m py_compile main.py settings.py assets.py sound.py entities.py level.py rendering.py game.py
```

For headless render/import smoke tests, set:

```powershell
$env:SDL_VIDEODRIVER='dummy'
```

## Editing Rules

- Keep gameplay constants in `settings.py`.
- Keep asset path and load behavior in `assets.py`.
- Keep render-only helpers in `rendering.py`.
- Avoid importing entity classes into `rendering.py`; pass objects/data in from `game.py` or `level.py`.
- Avoid circular imports. `settings.py` should be dependency-light and safe to import everywhere.
- Prefer preserving collision rectangles when changing visuals unless the user explicitly asks for gameplay changes.
- Generated project assets should be copied into `assets/sprites/...`; do not leave referenced assets only under `.codex/generated_images`.
- Keep legacy art in a `legacy` subfolder when replacing sprites unless the user asks to delete it.

## Current Visual Conventions

- Hero sprites use modern high-resolution frame folders.
- Restoration sprites are high-resolution source images and are scaled at draw time.
- Hills and clouds use generated transparent PNG assets under `assets/sprites/environment`.
- Ground grass tufts render as a continuous layer behind larger foreground bushes.
- Foreground bushes intentionally exclude `bush_05.png` because it is too wide.
