# Rust/WASM Spike — Four Worlds

A deterministic browser build of the Lumentera prototype, built to test the
`wasm-fb`-style host/guest boundary against the Pygame game.

- **Guest:** `rust/src/lib.rs`, `std` + fixed arrays/`Vec`, compiled to
  `wasm32-unknown-unknown`.
- **Hypervisor:** `rust/web/host.js` owns asset fetch/decode/staging, world theme
  swaps, the title screen, input, the fixed-step clock, WebAudio, canvas
  presentation, and the dev telemetry strip.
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
- `↓` pound while airborne (Earth) or enter a pipe when standing on one
- `↑` summon rain (Water)
- `Ctrl` launch a fireball (Fire)
- `1`–`4` switch world/hero theme live
- `R` restart, `M` mute
- `Esc` pause
- `G` record a deterministic input trajectory, `P` replay it
- Touch buttons appear on coarse pointers / narrow screens
- Gamepad: left stick / D-pad, A jump, B or D-pad down pound, Y or D-pad up rain, X fire

There is a surface pipe past the first gap. Jump onto it, press `↓`, and the
guest transitions into the underground room. Walk into the right-wall pipe to
return. The surface route is 3,600 px with two gaps and a longer platform chain.

At the far right, the refinery sinks and the Tree of Life emerges when you
restore the level. Completion advances to the next world; after Fire, the next
run moves to Tier 2 (more/faster enemies). Three tiers loop back to Tier 1.

## Guest ABI

| Export | Purpose |
|---|---|
| `app_init(seed)` | allocate framebuffer, sprite slots, reset world |
| `app_reset(seed)` | deterministic restart |
| `app_set_world(world)` / `app_world()` | theme/hero selection |
| `app_set_stage(stage)` / `app_stage()` | 1–3 difficulty tier |
| `app_area()` | surface (`0`) or underground (`1`) |
| `app_tick(input)` | one fixed 60 Hz step; returns sound-cue bitmask |
| `app_render()` | draw the current state into the framebuffer |
| `app_framebuffer()` | RGBA8888 pointer |
| `app_state_hash()` / `app_fb_hash()` | determinism/regression hashes |
| `app_charges()` | packed E/W/A/F ability charges |
| `app_sprite_staging_ptr()` / `app_sprite_commit(slot,w,h)` | host-fed RGBA sprites |
| `app_score()` / `app_lives()` / `app_complete()` / `app_ticks()` | telemetry |
| `app_player_x()` / `app_player_y()` | telemetry |

Input bits: `1` left, `2` right, `4` jump held, `8` jump pressed,
`16` down pressed, `32` up pressed, `64` fire pressed.
Sound bits: `1` jump, `2` spore, `4` enemy, `8` complete, `16` hurt,
`32` fire, `64` rain, `128` pound, `256` pipe.

## What is host-owned

- PNG fetch → `createImageBitmap` → canvas pre-scale → RGBA staging, with a
  decoded-pixel cache shared across world switches.
- Sixteen named world slots; heroes use contain-bottom sizing, environment and
  goal art use cover cropping, enemies/restoration use stretch.
- A host-rendered **TTF glyph bitmap atlas** (slot 17) fed into the guest. The
  guest draws the gameplay HUD and the completion banner from that atlas.
- WebAudio synthesis for all cues, mute, and gesture unlock.
- Fixed 60 Hz accumulator; the guest never reads a wall clock.
- Title screen with direct world start, live theme swaps, pause overlay, and a
  dev telemetry strip (fps/hashes).
- Keyboard, gamepad, and touch input normalization.
- Trajectory recorder/replayer: `G` captures per-tick input masks, `P` resets and
  replays them, then compares the end state hash (`REPLAY MATCH`).
- Guest-owned particle bursts for stomps, pounds, mushroom restoration, and
  level completion.

## Measured on this machine

| Metric | Value |
|---|---|
| `guest.wasm` | **45.7 KiB** |
| Per-world PNG payload | **~2.2 MiB** (17 world sprites + font atlas + refinery) |
| Boot to playable (headless Chromium) | **~170 ms** |
| Frame rate | **60 fps** |
| Determinism | identical state/frame hashes across two 1200-tick replays with abilities |
| Record/replay | captured trajectory replayed to an identical end state hash |
| World switch | re-decodes cached sprites, resets the tick accumulator, keeps game state |
| Pipe transition | 30-tick fade, guest-owned area switch, deterministic |
| Tier progression | 3 tiers; more/faster enemies in tiers 2–3 |

## Deliberately out of scope

- Full story/options/level-select menus (the host has a start screen only).
- Music, split view, autopilot, public deployment.
- Exact Pygame physics parity; the kernel targets the same feel and collision
  rectangles, not bit-identical pixels.
- A general texture registry/atlas; the spike still uses a fixed slot table.

## Next

1. Build a Python↔Rust input-trace comparator for checkpoint-level parity.
2. Replace fixed slots with a per-world texture registry/atlas and streaming.
3. Add the full story/select flow and one more underground beat.
4. Wire a `/rust/` Pages route beside the Pygbag preview once the budget is stable.
