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
python3 tools/build_rust.py   # cargo build + pack the per-world atlases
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
- `F3` toggle the telemetry strip
- `G` record a deterministic input trajectory, `P` replay it
- Touch buttons appear on coarse pointers / narrow screens
- Gamepad: left stick / D-pad, A jump, B or D-pad down pound, Y or D-pad up rain, X fire

There is a surface pipe past the first gap. Jump onto it, press `↓`, and the
guest transitions into the underground room. Walk into the right-wall pipe to
return. The underground now has patrol enemies and regenerating mushrooms. The
surface route is 3,600 px with two gaps and a longer platform chain.

At the far right, the refinery sinks and the Tree of Life emerges when you
restore the level. Completion advances to the next world; after Fire, the next
run moves to Tier 2 (more/faster enemies). Finishing Fire Tier 3 shows a
campaign-complete screen; Enter starts Earth Tier 1 again.

Floating spore clusters are collectible pickups; mushrooms release additional
spores when restored. The HUD shows a level timer, and completion reports score
and time.

Effects and animation:
- Rain cloud rises out of the player, expands, and drops a deterministic rain
  field that can bonus-grow mushrooms.
- Air double jump emits a rising whirlwind.
- Fireballs have glow/ember rendering, pierce padding against enemy hitboxes, and
  spawn expanding fire pops on impact.
- Restored mushrooms ease from a sprout to full size with a wobble.
- Defeated enemies squash/shrink with a gold ring instead of vanishing instantly.

## Verify

```bash
cd rust && cargo test          # guest determinism, tiers, pipe transition
python3 tools/build_rust.py    # wasm + atlas build
python3 tools/parity_harness.py  # record browser trace, replay natively
```

`tools/parity_harness.py` drives the browser, exports the recorded per-tick input
mask, replays it through the native Rust crate, and asserts that both ends produce
the same state hash. The last run matched at `335baae6` over 163 ticks.

CI (`.github/workflows/rust-spike.yml`) runs the unit tests, builds the guest and
atlases, and enforces a 200 KB wasm / 6 MB atlas size gate. It does not deploy.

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

- **Per-world atlas pipeline**: `tools/pack_rust_atlas.py` pre-scales and packs
  each world into one PNG + rect manifest. The host fetches one atlas, decodes it
  once, slices the named rects, and feeds RGBA into guest sprite slots.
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
| `guest.wasm` | **57.4 KiB** |
| Per-world atlas | **~0.8–1.1 MiB** (19 sprites, one fetch/decode) |
| All four atlases | **~3.96 MiB** total |
| Boot to playable (headless Chromium) | **~170 ms** |
| Frame rate | **60 fps** |
| Frame timing | sim <0.1 ms · render ~3.1 ms · blit ~0.3 ms (headless Chromium, 720p) |
| Determinism | identical state/frame hashes across two 1200-tick replays with abilities |
| Record/replay | captured trajectory replayed to an identical end state hash |
| Cross-target parity | browser wasm trace replayed natively → identical hash |
| World switch | re-decodes cached sprites, resets the tick accumulator, keeps game state |
| Pipe transition | 30-tick fade, guest-owned area switch, deterministic |
| Tier progression | 3 tiers; more/faster enemies in tiers 2–3 |

## INDEX control API

The host exposes a small, honest control surface for INDEX/compositor demos:

```js
window.lumentera = {
  version: 1,
  control: {
    getState(),   // plain-object snapshot: world/stage/area/score/lives/ticks/player/demo
    startDemo(),  // starts a deterministic scripted run (hold right, jump, abilities)
    stopDemo(),   // stops the demo; returns whether it was running
    restart(),    // resets the current world/stage, leaves the demo stopped
  },
};
```

`startDemo()` waits for the kernel to boot, then resets the current world/stage
and injects a fixed input pattern directly into the fixed-step tick loop. Any
real keyboard, pointer, or touch input stops the demo (`demoStopReason ===
"user-input"`). The loop also stops the demo on stage completion.

Events are dispatched on `window` as `CustomEvent("lumentera:event")` with
`detail = { v: 1, type, ...state }`:

| type | meaning |
|---|---|
| `score` | score changed (`score`, `delta`) |
| `lose` | life lost (`reason: "life-lost"` or `"lives-exhausted"`) |
| `gameover` | all lives exhausted |
| `win` | stage goal reached |
| `state` | world/stage/area change, demo start/stop |

`window.__spike` remains available for low-level tracing/replay work and now
also exposes `control`.

## Deliberately out of scope

- Full story/options/level-select menus (the host has a start screen only).
- Music, split view, autopilot, public deployment.
- Exact Pygame physics parity; the kernel targets the same feel and collision
  rectangles, not bit-identical pixels.
- A fully dynamic texture registry; the spike still uses fixed slot IDs behind a
  per-world atlas.
- Python↔Rust trace parity against the original Pygame game; the browser wasm ↔
  native Rust parity path is covered.

## Next

1. Build a Python↔Rust input-trace comparator for checkpoint-level parity.
2. Replace fixed slots with a per-world texture registry/atlas and streaming.
3. Add the full story/select flow and one more underground beat.
4. Wire a `/rust/` Pages route beside the Pygbag preview once the budget is stable.
