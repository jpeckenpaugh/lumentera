# Rust/WASM Spike — Earth-1

A small, deterministic browser build of Earth-1 built to test the
`wasm-fb`-style host/guest boundary against the existing Pygame game.

- **Guest:** `rust/src/lib.rs`, `#![no_std]`-style fixed arrays plus `std::vec`
  for sprite slots, compiled to `wasm32-unknown-unknown`.
- **Hypervisor:** `rust/web/host.js` owns asset fetch/decode/staging, input, the
  fixed-step clock, WebAudio, canvas presentation, and the HUD overlay.
- **Reference architecture:** `submodules/wasm-fb-livive-net` (read-only).

## Run

```bash
# build the guest
python3 tools/build_rust.py

# serve the project root (the host references the existing assets/)
python3 tools/serve_rust.py
# open http://localhost:9001/rust/web/
```

Controls: `A`/`D` or arrows move, `Space`/`W` jump, `R` restart, `M` mute.

## Guest ABI

| Export | Purpose |
|---|---|
| `app_init(seed)` | allocate framebuffer, sprite slots, reset world |
| `app_reset(seed)` | deterministic restart |
| `app_tick(input)` | one fixed 60 Hz step; returns sound-cue bitmask |
| `app_render()` | draw the current state into the framebuffer |
| `app_framebuffer()` | RGBA8888 pointer |
| `app_state_hash()` / `app_fb_hash()` | determinism/regression hashes |
| `app_sprite_staging_ptr()` / `app_sprite_commit(slot,w,h)` | host-fed RGBA sprites |
| `app_score()` / `app_lives()` / `app_complete()` / `app_ticks()` | HUD |
| `app_player_x()` / `app_player_y()` | telemetry |

Input bits: `1` left, `2` right, `4` jump held, `8` jump pressed.
Sound bits: `1` jump, `2` spore, `4` enemy, `8` complete, `16` hurt.

## What is host-owned

- PNG fetch → `createImageBitmap` → canvas pre-scale → RGBA staging.
- Sixteen named sprite slots, including contain-bottom sizing for the hero.
- WebAudio synthesis for all cues, mute, and gesture unlock.
- Fixed 60 Hz accumulator; the guest never reads a wall clock.
- Canvas blit and the HUD text overlay.

## Measured on this machine

| Metric | Value |
|---|---|
| `guest.wasm` | **23.6 KiB** |
| Spike PNG payload | **~2.2 MiB** (16 sprites) |
| Boot to playable (headless Chromium) | **~64 ms** |
| Frame rate | **60 fps** |
| Determinism | identical state/frame hashes across two 900-tick replays |

The 75 MB archive from the Pygbag build is not involved. The host fetches only
the sprites the slice uses.

## Deliberately out of scope

- Other worlds/heroes, title/story/options, level select/progression.
- Pipes/underground, rain/fire/air abilities, run-charge/double jump/glide.
- TTF text inside the guest (HUD is a host overlay for the spike).
- Touch/gamepad, music, split view, autopilot, deployment.

## Next

1. Add a guest-side TTF-atlas glyph path if the HUD must stay inside the
   framebuffer.
2. Add a texture registry with per-world streaming instead of the fixed 16 slots.
3. Port run-charge, pipes, and one ability; replay Python traces against the
   Rust checkpoint hashes.
4. Wire the spike into a Pages workflow only after the payload/render budget is
   stable.
