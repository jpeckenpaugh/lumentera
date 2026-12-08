[![Livive](docs/assets/livive-banner.png)](https://www.livive.net/)

# Lumentera: Reclaim the Light

A Pygame elemental restoration platformer prototype, plus a deterministic Rust/WASM browser spike.

![Lumentera Demo](docs/assets/demos/latest/demo.gif)

## Quick Start

```bash
uv sync --frozen
uv run python main.py
```

Or run the Rust/WASM web spike:

```bash
python3 tools/build_rust.py
python3 tools/serve_rust.py   # http://localhost:9001/rust/web/
```

## Documentation

- [Gameplay, Controls & Code Layout](docs/gameplay.md)
- [Rust/WASM Browser Spike](docs/rust-wasm-spike.md)
- [3D Sprite Pipeline](docs/3d-sprite-pipeline.md)
- [Web Preview](docs/web-preview.md)

## Testing

```bash
uv run pytest -v
cd rust && cargo test
```

-----

[![Mapped by AI-Atlas](https://getaiatlas.com/api/badge/jpeckenpaugh/lumentera)](https://getaiatlas.com/projects/jpeckenpaugh/lumentera)
