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

`main.py` is a self-contained Pygame side-scroller with:

- Character select for Mushroom and Turtle heroes.
- Mushroom ground-pound ability.
- Turtle glide/flap ability.
- Health, lives, invincibility, shrinking, death, and restart flow.
- Coins, enemies, goal flag, banners, particles, camera follow, and screen shake.
- Procedural sound effects generated in code.
- A single hardcoded horizontal test level.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

## Controls

- Character select: `Left` / `Right` or `1` / `2`, then `Enter` / `Space`
- `A` / `Left`: move left
- `D` / `Right`: move right
- `Space` / `W` / `Up`: jump
- `R`: restart
- `Esc`: quit

## Included Assets

This folder currently includes only the sprite frames required by `main.py`:

- `assets/sprites/mushroom_hero_frames`
- `assets/sprites/winged_turtle_frames`

