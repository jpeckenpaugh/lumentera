# 3D Sprite Rendering Pipeline

This note captures the current lessons learned for converting 3D character animation packages into Pygame-ready 2D sprite sequences.

## Goals

- Preserve gameplay collision rectangles unless a gameplay change is explicitly intended.
- Render high-resolution transparent PNG sequences from 3D animation packages.
- Keep generated sprite assets under `assets/sprites/...`.
- Keep source ZIPs, extracted FBX files, render scripts, experiments, and contact sheets under `tmp/...`.
- Keep the loader and draw behavior generic enough for multiple heroes.

## Source Package Shape

The current Meshy-style character packages usually contain:

- `*_Character_output.fbx`: colored/textured visual model.
- `*_Animation_*_withSkin.fbx`: animated model/rig.
- `*_texture_0.png`: base color texture.
- `*_texture_0_metallic.png`
- `*_texture_0_normal.png`
- `*_texture_0_roughness.png`

The animated `withSkin` FBX files may import as gray/silver in Blender even when texture files exist. Use `Character_output.fbx` as the visible render mesh and transfer/copy the animation action from the animated FBX armature onto the colored armature.

Before relying on action transfer, confirm the colored and animated armatures have compatible bone names and hierarchy.

Current source folders:

- Magic Mushroom: `tmp/mush_01`
- Tree Sapling: `tmp/tree_01`

Current generated runtime folders:

- Magic Mushroom: `assets/sprites/mushroom_hero_3d_frames`
- Tree Sapling: `assets/sprites/tree_hero_3d_frames`

## Render Conventions

- Use Blender for headless rendering.
- Render at 30 FPS.
- Output transparent RGBA PNGs.
- Use an orthographic camera.
- Use a side-biased 3/4 camera angle for playable heroes, not a strict side profile.
- Render one source facing direction and mirror horizontally at runtime for the opposite direction.
- Keep lighting stable across all clips.
- Use a consistent square render output, currently `512x512`.
- Generate contact sheets after rendering so scale, silhouette, ground contact, and clipping can be reviewed.
- Gameplay physics should own world translation. Rendered gameplay clips should primarily contain pose changes, not character travel inside the sprite canvas.
- For jump clips, remove or neutralize root/world vertical motion. If render-time baseline locking is not enough, use loader-side bottom alignment with constant scale for the jump clip.

Current render script examples:

- `tmp/mush_01/render_full_sequences.py`
- `tmp/tree_01/render_full_sequences.py`

## Asset Folder Shape

Generated runtime assets should live under hero-specific folders:

```text
assets/sprites/<hero>_3d_frames/
  idle/
  walk/
  run/
  jump/
  cast/
  punch/
  fall_down/   # only when available
```

Each clip folder contains numbered transparent PNG frames:

```text
0000.png
0001.png
0002.png
...
```

Do not reference `tmp/...` assets directly from game code.

## Animation Mapping

The current shared player mapping supports:

- Standing: `idle`, looped.
- Ground movement: `run`, looped.
- Slow movement: `walk`, loaded for future use.
- Jump and airborne rise: `jump`, non-looping.
- Long falling without a dedicated fall clip: hold final `jump` frame.
- Air glide / slow descent: `idle`, looped.
- Spell casting: `cast`, non-looping.
- Ground pound: `punch`, non-looping.
- Death: `fall_down`, non-looping when available; otherwise fallback behavior.
- Victory: `idle`, looped unless a dedicated clip is added.

Current integrated clip notes:

- Magic Mushroom has a dedicated `cast` clip from `magic_mush_cast_spell.zip`.
- Magic Mushroom has a dedicated `fall_down` clip from `magic_mush_fall_down.zip`.
- Tree Sapling currently has no dedicated `fall_down` clip integrated.
- Tree Sapling `jump` uses a filtered source-frame sequence because the full jump clip included compressed/tucked poses that made the sprite appear to shrink in air.

## Timing And Transitions

- Animation frame selection is 30 FPS and based on elapsed milliseconds.
- Current player animation transition crossfade: `PLAYER_ANIMATION_CROSSFADE_FRAMES = 3`.
- Current spell cast hold duration: `CAST_SPELL_FRAMES = 24`.
- Current queued spell effect release delay: `WATER_SPELL_RELEASE_FRAMES = 5`.
- Per-clip playback rates can tune animation speed without deleting or skipping rendered source files.
- Looping clips preserve phase where practical: `idle`, `run`, `walk`.
- One-shot clips restart on entry: `cast`, `jump`, `punch`, `fall_down`.
- Normal state changes crossfade over 3 game frames.
- Death currently may crossfade into `fall_down`; clamp or skip that transition if it reads muddy in play.
- Spell effects should release on the authored cast gesture, not on input press. Start `cast` immediately, queue the effect/projectile for the short release delay, and play the effect sound when the queued effect appears.
- Water/Rain and Fireball both use the queued release rule. Charges are consumed on input, the cast animation starts immediately, and the visible effect appears after the delay.
- Pending spell releases must be cleared anywhere active spell effects are cleared, including death/reset, level transitions, restart, and title/menu returns.
- Fireball projectile origin and facing are sampled at release time so the spawn point and travel direction stay coherent if the player turns during the short delay.

## Scale And Sharpness

Raw 3D renders often contain large transparent margins. If the whole 512px render is scaled into a 128px gameplay canvas, the character can look too small.

Use loader-side alpha normalization for 3D animation frames:

- Compute a stable alpha-union crop per animation clip.
- Crop transparent padding before scaling.
- Use one crop per clip, not per frame, to avoid frame-to-frame jitter.
- Bottom-align the result in the sprite canvas.
- Preserve the player collision rectangle.

Jump clips are a special case. Some 3D jump animations move the character upward inside the render frame, while the game also moves the player through the world. For those clips:

- Keep the scale based on the full clip bounds.
- Crop each frame to its visible alpha bounds for placement.
- Bottom-align each frame in the final sprite canvas.
- Do not let the rendered clip add a second vertical jump arc inside the sprite.
- If the full jump clip contains tucked/compressed midair frames that make the character visibly shrink, filter out the worst compressed frames.
- Prefer a longer filtered pose sequence over a tiny handful of frames; too few frames makes the jump read as static.
- If filtered jump frames still render shorter than idle, allow per-frame scaling for that clip so each jump pose reaches the same target visual height.

Some detailed 3D characters need a larger animation canvas than legacy still sprites. The Tree Sapling currently uses:

```python
"animation_alpha_normalize": True,
"animation_big_sprite_size": 160,
"animation_small_sprite_size": 120,
"animation_bottom_align_clips": ("jump",),
"animation_per_frame_scale_clips": ("jump",),
"animation_playback_rates": {
    "cast": 2.0,
},
"animation_clip_frame_indices": {
    "jump": (
        0, 1, 2, 3, 4,
        13, 14, 15, 16, 17, 18, 19, 20,
        30, 31, 32, 33, 34, 35, 36, 37,
        38, 39, 40, 41, 42, 43, 44, 45, 46, 47,
        48, 49, 50, 51, 52, 53, 54, 55, 56, 57,
    ),
},
"animation_target_height_ratio": 0.92,
```

This gives the detailed model more final screen pixels while preserving physics. Use this sparingly and verify the character does not obscure platforms, enemies, pipes, or HUD elements.

The Magic Mushroom uses the same scale and jump-stabilization options, but does not currently filter jump frames:

```python
"animation_dir": BASE_DIR / "assets/sprites/mushroom_hero_3d_frames",
"animation_alpha_normalize": True,
"animation_big_sprite_size": 160,
"animation_small_sprite_size": 120,
"animation_bottom_align_clips": ("jump",),
"animation_per_frame_scale_clips": ("jump",),
"animation_playback_rates": {
    "cast": 2.0,
},
"animation_target_height_ratio": 0.92,
```

The full Mushroom 58-frame jump sequence is retained. Filter source jump frames only if visual testing shows awkward poses after bottom alignment and per-frame scaling.

The start/select preview can look blurry if it scales a 128px gameplay sprite up to a much larger preview. Larger per-hero animation canvases help, but a dedicated high-resolution preview frame may be better if preview quality becomes important.

## Review Checklist

For each new 3D hero or clip set:

- Confirm source ZIPs and FBX files exist.
- Extract source packages under `tmp/<hero>/extracted`.
- Confirm the colored and animated armatures are compatible.
- Render a small sample before a full batch.
- Confirm colors/materials render from the colored model.
- Confirm side-biased angle reads correctly in-game.
- Render full 30 FPS PNG sequences.
- Generate a contact sheet from raw rendered frames.
- Load frames through `PlayerSprites`.
- Generate a contact sheet from the actual in-game loaded frames.
- Check occupied alpha bounds against existing heroes.
- Check jump frames stay bottom-aligned inside the loaded game sprite; the game world should move the player upward.
- Check left/right mirroring.
- Check big and small player states.
- Check run, idle, jump, cast, ground-pound, and death/fallback states.
- Check Water/Rain and Fireball release timing against the visible cast gesture.
- Check delayed spell effects are cleared on death, reset, area transition, and menu/title returns.
- Run syntax and dummy SDL smoke tests.
- Test in `main.py`.

## Verification Commands

Syntax check:

```bash
./.venv/bin/python -m py_compile main.py settings.py assets.py sound.py entities.py level.py rendering.py game.py
```

Run the demo:

```bash
./.venv/bin/python main.py
```

For headless sprite loading/draw smoke tests, set:

```bash
SDL_VIDEODRIVER=dummy
```

## Current Open Concerns

- Tree has no dedicated death/fall-down animation yet.
- Dedicated victory and landing clips would improve polish.
- Dedicated water-cast/rain animation would improve polish if the shared `cast` clip does not read well for that ability.
- Very detailed or thin 3D models may need silhouette support, stronger lighting, or a larger animation canvas to remain readable at gameplay scale.
