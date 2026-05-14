# BMS

A standalone Pygame prototype for a reverse-classic platformer idea.

This project was split out from `New project/main.py` so its code and assets can evolve separately from the `game_v2.py` and `game_v3.py` experiments.

## Concept

The game is aimed at a broad parody/inversion of early side-scrolling platformer myths:

- The heroic characters are forest creatures such as mushrooms and turtles.
- The invaders are extractive workers who damage the land, break homes, and drain resources.
- Levels should feel familiar in rhythm and readability, but not copy protected characters, maps, music, names, or exact visual designs.
- The player loop should reverse classic platformer behavior: revive instead of stomp, repair instead of break, plug leaks instead of using pipes, restore the land instead of clearing it.

## Current Prototype

The prototype is a Pygame side-scroller with:

- Character select for Mushroom and Turtle heroes.
- Modern high-resolution hero art for the Mushroom and Winged Turtle, with legacy pixel-style frames kept as references.
- Element-gated abilities: Earth ground pound, Air double jump, Water rain cloud, and Fire projectile.
- A Water spell cloud that emerges from the player, grows upward, rains over a wider area, and can trigger a second baby-mushroom growth spurt.
- Health, lives, invincibility, shrinking, death, and restart flow.
- Dead mushrooms that rejuvenate into baby mushrooms, collectible spores, enemies, banners, particles, camera follow, and screen shake.
- An underground room entered through the second oil pipe, with its own enemies and return pipe.
- A four-slot elemental HUD and a collectible underground element stone.
- Generated/painted background cloud and hill sprites, parallax motion, foreground bushes, and a continuous ground grass tuft layer.
- Procedural sound effects generated in code.
- A single hardcoded horizontal test level.

## Code Layout

`main.py` is now only an entrypoint. The implementation is split by responsibility:

- `settings.py`: constants, colors, asset paths, hero definitions, element definitions.
- `assets.py`: sprite loading and `PlayerSprites`.
- `sound.py`: procedural sound bank.
- `entities.py`: player, enemies, pipes, restoration objects, spells, particles, banners.
- `level.py`: level/scenery construction, reset helpers, pipe helpers, enemy collision handling.
- `rendering.py`: background, hills, platforms, nature layers, HUD, character select, goals, underground room.
- `game.py`: main game loop, state transitions, input handling, and orchestration.
- `main.py`: calls `game.main()`.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

Or use:

```powershell
.\run.bat
```

## Controls

- Character select: `Left` / `Right` or `1` / `2`, then `Enter` / `Space`
- `A` / `Left`: move left
- `D` / `Right`: move right
- `Space` / `W`: jump, or Air double jump once airborne after collecting Air
- `Down` while airborne: Earth ground pound after collecting Earth
- `Up`: Water rain cloud after collecting Water
- `Ctrl`: Fire projectile after collecting Fire
- Element abilities refill on a five-second HUD cooldown after use.
- `Down`: enter surface pipe #2 when standing on top of it
- `D` / `Right`: return from underground when pressing into the right-wall exit pipe
- `R`: restart
- `Esc`: quit

## Included Assets

This folder currently includes only the sprite frames required by the prototype:

- `assets/sprites/mushroom_hero_frames`
- `assets/sprites/mushroom_hero_modern_frames`
- `assets/sprites/winged_turtle_frames`
- `assets/sprites/winged_turtle_modern_frames`
- `assets/sprites/extractor_worker`
- `assets/sprites/restoration`
- `assets/sprites/restoration/legacy`
- `assets/sprites/environment`
- `assets/sprites/environment/clouds`
- `assets/sprites/environment/hills`
- `assets/sprites/nature`
- `assets/sprites/hud`

## Verify

For a quick syntax check:

```powershell
.\.venv\Scripts\python.exe -m py_compile main.py settings.py assets.py sound.py entities.py level.py rendering.py game.py
```
