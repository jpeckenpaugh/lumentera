# Rust/WASM Spike — Four Worlds

A deterministic browser build of the Lumentera prototype, built to test the
`wasm-fb`-style host/guest boundary against the Pygame game.

- **Guest:** `rust/src/lib.rs`, `std` + fixed arrays/`Vec`, compiled to
  `wasm32-unknown-unknown`.
- **Hypervisor:** `rust/web/host.js` owns asset fetch/decode/staging, world theme
  swaps, input, the fixed-step clock, WebAudio, canvas presentation, and the HUD.
- **Reference architecture:** `submodules/wasm-fb-livive-net` (read-only).

## Run

```bash
python3 tools/build_rust.py
python3 tools/serve_rust.py
# open http://localhost:9001/rust/web/
```

Controls:

- `A`/`D` or `←`/`→` move (run charge ramps speed and jump height)
- `Space`/`W` jump; press again in air for the Air double jump, hold to glide
- `↓` pound while airborne (Earth)
- `↑` summon rain (Water)
- `Ctrl` launch a fireball (Fire)
- `1`–`4` switch world/hero theme live
- `R` restart, `M` mute

## Guest ABI

| Export | Purpose |
|---|---|
| `app_init(seed)` | allocate framebuffer, sprite slots, reset world |
| `app_reset(seed)` | deterministic restart |
| `app_set_world(world)` / `app_world()` | theme/hero selection |
| `app_tick(input)` | one fixed 60 Hz step; returns sound-cue bitmask |
| `app_render()` | draw the current state into the framebuffer |
| `app_framebuffer()` | RGBA8888 pointer |
| `app_state_hash()` / `app_fb_hash()` | determinism/regression hashes |
| `app_charges()` | packed E/W/A/F ability charges |
| `app_sprite_staging_ptr()` / `app_sprite_commit(slot,w,h)` | host-fed RGBA sprites |
| `app_score()` / `app_lives()` / `app_complete()` / `app_ticks()` | HUD |
| `app_player_x()` / `app_player_y()` | telemetry |

Input bits: `1` left, `2` right, `4` jump held, `8` jump pressed,
`16` down pressed, `32` up pressed, `64` fire pressed.
Sound bits: `1` jump, `2` spore, `4` enemy, `8` complete, `16` hurt,
`32` fire, `64` rain, `128` pound.

## What is host-owned

- PNG fetch → `createImageBitmap` → canvas pre-scale → RGBA staging, with a
  decoded-pixel cache shared across world switches.
- Sixteen named slots per world; heroes use contain-bottom sizing, environment
  and goal art use cover cropping, enemies/restoration use stretch.
- WebAudio synthesis for all cues, mute, and gesture unlock.
- Fixed 60 Hz accumulator; the guest never reads a wall clock.
- Canvas blit and the HUD text overlay.
- Live theme swaps on `1`–`4` without resetting guest state.

## Measured on this machine

| Metric | Value |
|---|---|
| `guest.wasm` | **33.6 KiB** |
| Per-world PNG payload | **~2.2 MiB** (16 sprites) |
| Boot to playable (headless Chromium) | **~167 ms** |
| Frame rate | **60 fps** |
| Determinism | identical state/frame hashes across two 1200-tick replays with abilities |
| World switch | re-decodes cached sprites, resets the tick accumulator, keeps game state |

The 75 MB Pygbag archive is not involved. The host fetches only the current
world's sprites.

## Deliberately out of scope

- Pipes/underground, title/story/options, level select/progression.
- TTF text inside the guest (HUD is a host overlay for the spike).
- Touch/gamepad, music, split view, autopilot, deployment.
- Exact Pygame physics parity; the kernel targets the same feel and collision
  rectangles, not bit-identical pixels.

## Next

1. Add pipe/underground transition and the remaining restoration beat.
2. Build a Python↔Rust input-trace comparator for checkpoint-level parity.
3. Replace the fixed sprite slots with a per-world texture registry/atlas and
   streaming so all four worlds can be resident cheaply.
4. Move the HUD text into a guest TTF atlas.
5. Wire a `/rust/` Pages route beside the Pygbag preview once the budget is stable.
