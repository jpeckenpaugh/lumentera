<p align="center">
  <a href="https://www.livive.net/">
    <img src="docs/assets/livive-banner.png" alt="Livive — interactive portfolio of games, AI/ML, vision, language, and dev tools" width="100%">
  </a>
</p>

# lumentera

A painterly elemental restoration platformer prototype: guide a Tree Sapling, Magic Mushroom, Winged Turtle, and Golden Wolf Pup through four damaged kingdoms. The same game also runs as a deterministic Rust/WASM browser build with a fixed-step guest kernel and JavaScript host.

[![CI](https://github.com/jpeckenpaugh/lumentera/actions/workflows/ci.yml/badge.svg)](https://github.com/jpeckenpaugh/lumentera/actions/workflows/ci.yml)
[![Pages](https://github.com/jpeckenpaugh/lumentera/actions/workflows/deploy.yml/badge.svg)](https://lum.livive.net/)

**▶ [Play the Rust/WASM build in the browser](https://lum.livive.net/)** — switch among four worlds, use each hero's ability, record a deterministic input trace, and replay it.

<p align="center">
  <a href="https://lum.livive.net/">
    <img src="docs/assets/demos/latest/demo.gif" alt="Lumentera Rust/WASM browser build: water-world platforming with live tick, render, state-hash, and frame-hash telemetry" width="100%">
  </a>
</p>
<p align="center"><sub>Browser build · <a href="https://lum.livive.net/">Play live</a> · <a href="https://www.livive.net/p/lumentera/">Livive project page</a></sub></p>

## What it is

- **Four elemental hero forms.** Earth's sapling pounds and digs, Water's mushroom summons rain, Air's turtle double-jumps and glides, and Fire's wolf pup launches fireballs. Each world has its own sprites, theme, and restoration goal.
- **A restoration quest, not an extraction one.** Prince Pomelo sold mining rights to MarrowWorks; the player revives creatures, mushrooms, and the Tree of Life while clearing pipes, enemies, spores, and an underground room across three difficulty tiers.
- **Deterministic Rust/WASM port.** The guest owns simulation, rendering, and particles at a fixed 60 Hz; the host owns asset decode, input, WebAudio, canvas presentation, and telemetry. State/frame hashes, record/replay, and native↔wasm trace parity keep both ends honest.
- **Painterly sprite pipeline.** High-resolution 3D-derived and generated sprite sets feed per-world texture atlases; procedural sound covers jumps, spells, hits, and level completion.
- **Tested and deployed.** Pytest smoke tests, Rust determinism/tier/pipe tests, CI on every push, and a GitHub Pages build at `lum.livive.net`.

## Quick start

Desktop (Pygame):

```sh
uv sync --frozen
uv run python main.py
```

Rust/WASM browser build:

```sh
python3 tools/build_rust.py
python3 tools/serve_rust.py   # http://localhost:9001/rust/web/
```

Run the test suites:

```sh
uv run pytest -v
cd rust && cargo test
```

## Documentation

| Doc | Contents |
| --- | --- |
| [Gameplay & architecture](docs/gameplay.md) | concept, four worlds, controls, and module responsibilities |
| [Rust/WASM spike](docs/rust-wasm-spike.md) | guest ABI, host boundary, browser controls, budgets, and parity checks |
| [3D sprite pipeline](docs/3d-sprite-pipeline.md) | Blender-to-Pygame render conventions, folder shape, and runtime scaling |
| [Web preview](docs/web-preview.md) | Pygbag packaging, local serving, audio notes, and headless verification |

## Project layout

```
main.py        desktop entrypoint
game.py        main loop, input, state transitions, progression
settings.py    constants, colors, asset paths, hero/world definitions
entities.py    player, enemies, pipes, spells, particles, banners
level.py       level construction, resets, pipe and collision helpers
rendering.py   backgrounds, platforms, HUD, menus, and goals
assets.py      sprite loading and player animation sets
sound.py       procedural sound bank
assets/        sprites, effects, environment art, and HUD assets
rust/          deterministic wasm guest, browser host, examples, tests
tools/         build, serve, atlas packing, and parity harness scripts
docs/          gameplay, web preview, 3D pipeline, and wasm spike notes
tests/         pytest smoke tests
docker/        container build and serve configuration
web/           Pygbag template and local browserfs shim
submodules/    read-only wasm-fb reference architecture
```

## License

No `LICENSE` file is currently included in this repository, so no reuse license is granted by default.

-----

[![Mapped by AI-Atlas](https://getaiatlas.com/api/badge/jpeckenpaugh/lumentera)](https://getaiatlas.com/projects/jpeckenpaugh/lumentera)
