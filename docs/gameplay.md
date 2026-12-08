# Gameplay & Architecture

## Concept

**Lumentera: Reclaim the Light** is an elemental restoration platformer. Lumentera is the living land of Lume, an ancient light-resource now being extracted by MarrowWorks after Prince Pomelo broke his pledge of stewardship.

The player takes the form native to each elemental world and restores the balance one kingdom at a time:

- **Earth**: Tree Sapling, nature consuming and recycling extraction scars.
- **Water**: Magic Mushroom, rain cleansing and moon-tide restoration.
- **Air**: Winged Turtle, mobility, change, breath, and smoke-clearing wind.
- **Fire**: Golden Wolf Pup, power, lightning, courage, and desert purification.

Progression is tier-based: the player clears Level 1 in each world before the Level 2 tier opens, then does the same for Level 3. Each world grants and later upgrades its own elemental discipline.

## Controls

- Start/story screens: `Enter` / `Space` to continue or start.
- World select: `Left` / `Right` or `A` / `D` to cycle available worlds.
- `I`: toggle Invincible on story/select screens.
- `M`: toggle sound.
- `F9`: debug unlock all current elements.
- `A` / `Left`: move left.
- `D` / `Right`: move right.
- `Space` / `W`: jump.
- `Space` while airborne after Air: double jump, then hold to glide.
- `Down` while airborne after Earth: Earth pound.
- `Up` after Water: rain cloud.
- `Ctrl` after Fire: fire projectile.
- `Down`: enter the surface pipe when standing on top of it.
- `D` / `Right`: return from underground when pressing into the right-wall exit pipe.
- `R`: restart.
- `Esc`: quit.

## Code Layout

`main.py` is only an entrypoint. The implementation is split by responsibility:

- `settings.py`: constants, colors, asset paths, hero, world, level, and element definitions.
- `assets.py`: sprite loading and `PlayerSprites`.
- `sound.py`: procedural sound bank.
- `entities.py`: player, enemies, pipes, restoration objects, spells, particles, banners.
- `level.py`: level/scenery construction, reset helpers, pipe helpers, enemy collision handling.
- `rendering.py`: background, hills, platforms, nature layers, HUD, world start, goals, underground room.
- `game.py`: main game loop, state transitions, input handling, progression, and orchestration.
- `main.py`: calls `game.main()`.
