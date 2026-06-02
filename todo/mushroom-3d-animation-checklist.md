# Mushroom 3D Animation Replacement Checklist

Goal: replace the simplified Magic Mushroom player sprites with prerendered 30 FPS animation frames generated from the FBX animation packages in `tmp/mush_01`, while preserving the current Pygame collision and gameplay behavior.

## Recommended Decisions

- [x] Render view: use a strict side profile for the side-scroller. Render one right-facing source direction and mirror it in Pygame for left-facing movement.
- [ ] Sprite size: keep the collision rectangle unchanged, but allow the rendered mushroom to feel slightly larger and more detailed than the current simplified sprite as long as it does not obscure gameplay.
- [x] Punch clip: do not wire `punch` into normal movement in the first pass; reserve it for a later water-cast/rain or action animation unless it is needed as a temporary ground-pound pose.
- [x] Jump clip: play the jump animation once, then hold the final frame during long airtime instead of looping the clip.
- [x] Transition policy: use restart rules plus a very short 3-frame crossfade to soften animation changes without requiring new transition clips yet.
- [ ] Fallback policy: keep the existing simplified mushroom sprites available as legacy/fallback art until the animated path is fully verified.
- [ ] Tooling: use Blender as the render tool and keep the render script checked into the project so the PNG sequence output can be regenerated.
- [x] Material source: use `Character_output.fbx` for the colored render mesh; the animated `*_withSkin.fbx` files currently render as gray/silver and should be treated as animation sources.

## Next Items Up

- [x] Implement animation transition smoothing.
  - [x] Add restart rules: restart one-shot clips such as `cast`, `jump`, `punch`, and `fall_down` when they begin.
  - [x] Preserve phase for looping clips such as `idle`, `run`, and future `walk` so repeated state changes do not visibly pop.
  - [x] Add a 3-frame crossfade when switching between compatible visible clips.
  - [x] Let death crossfade into `fall_down` for the first pass; review in play and clamp/skip it if the blend reads muddy.
  - [x] Verify crossfade does not break dummy draw paths for cast, glide-idle, death, or double-jump restart.
- [x] Add new mushroom animation packages.
  - [x] `magic_mush_cast_spell.zip`: render as `cast` clip and use for water spell casting.
  - [x] `magic_mush_fall_down.zip`: render as `fall_down` clip and use for death animation.
- [x] Update airborne animation behavior.
  - [x] During Air glide / slow descent, use the `idle` loop instead of holding a static jump frame.
  - [x] Death uses the non-looping `fall_down` clip when available.
  - [x] Water spell activation starts the non-looping `cast` clip.
- [x] Tune mushroom render camera from strict side profile to a side-biased 3/4 angle so it matches the other heroes' left-ish/right-ish presentation.
  - Current strict side profile reads too flat in-game.
  - Rendered comparison targets before rerendering full sequences: strict side, mild 3/4 side, stronger 3/4 side.
  - Comparison sheet: `tmp/mush_01/sample_render/angle_comparison/angle_comparison_contact_sheet.png`.
  - User preference after review: use `strong_threeq` for full rerender.
  - Full sequence assets rerendered with mild 3/4 camera, then rerendered again with the stronger 3/4 camera.
  - Updated final contact sheet: `tmp/mush_01/sample_render/full_asset_sequences_contact_sheet.png`.
- [x] Fix animated run/walk playback so movement uses one continuous `run` clip instead of bouncing through the legacy still-frame run blend sequence.
  - Observed in manual test: idle is smooth, but movement appears to use only a few select frames.
  - Cause: legacy run sequence includes intermittent `idle` entries and restarts the animated `run` clip.
  - Fix: animated sprite sets now return `run` directly during grounded movement; still-frame heroes keep the legacy blend sequence.
- [x] Inspect bone names and hierarchy for `Character_output.fbx` and each animated `*_withSkin.fbx`.
  - Colored and animated armatures both have 24 bones.
  - No missing bone names in either direction for idle, walk, run, jump, or punch.
- [x] Confirm whether animation actions can be copied directly from animated FBX armatures onto the colored character armature.
  - Direct action copy works for the sample render.
- [x] Render a side-profile colored animation sample for each clip after action transfer.
  - Sample contact sheet: `tmp/mush_01/sample_render/transferred_side/transferred_side_contact_sheet.png`.
- [x] Review side-profile animation sample for silhouette, ground contact, scale, and pose readability.
  - Approved for full-sequence rendering.
- [x] Only after approval, render full 30 FPS PNG sequences.
  - Output: `assets/sprites/mushroom_hero_3d_frames`.
  - Counts: idle 300, walk 32, run 20, jump 58, punch 130.
  - Final contact sheet: `tmp/mush_01/sample_render/full_asset_sequences_contact_sheet.png`.

## Asset Inventory

- [x] Confirm all source animation packages exist in `tmp/mush_01`.
  - [x] `magic_mush_idle.zip`
  - [x] `magic_mush_walking.zip`
  - [x] `magic_mush_running.zip`
  - [x] `magic_mush_jump.zip`
  - [x] `magic_mush_punch.zip`
  - [x] `magic_mush_cast_spell.zip`
  - [x] `magic_mush_fall_down.zip`
- [x] Extract packages into a temporary working folder.
- [ ] Confirm each animation FBX includes the skinned mesh, rig, and animation data.
- [ ] Confirm texture maps load correctly.
  - [ ] Base color texture.
  - [ ] Metallic map.
  - [ ] Normal map.
  - [ ] Roughness map.
- [x] Decide whether `Character_output.fbx` is needed or whether each `*_withSkin.fbx` can render standalone.
  - Use `Character_output.fbx` as the colored visual mesh.
  - Use `*_Animation_*_withSkin.fbx` files as animation/action sources.

## Render Pipeline

- [x] Install or locate Blender for headless batch rendering.
- [x] Create a Blender sample render script for the mushroom animation FBX files.
- [x] Add action-transfer support to the Blender sample render script.
  - [x] Import colored `Character_output.fbx`.
  - [x] Import animated `*_withSkin.fbx`.
  - [x] Copy animation action onto the colored armature.
  - [x] Hide/delete the gray animated mesh before rendering.
- [x] Promote the sample script into a reusable full-sequence batch render script after visual approval.
  - Script: `tmp/mush_01/render_full_sequences.py`.
- [x] Configure render settings.
  - [x] 30 FPS animation output.
  - [x] Transparent PNG output.
  - [x] Orthographic camera.
  - [x] Side-biased 3/4 view appropriate for the platformer.
  - [x] Render one source facing direction only, then mirror at runtime for the opposite direction.
  - [x] Stable lighting across all clips.
  - [x] Consistent square output canvas.
  - [x] Consistent character scale across all clips.
  - [x] Ground contact aligned closely enough for first playable pass.
  - [x] Recenter `fall_down` using animated bounds so horizontal death poses do not clip.
- [ ] Render test frames for each animation before rendering full sequences.
- [ ] Review test frames for pose readability at in-game size.
- [x] Render full PNG sequences.

## Target Asset Structure

- [x] Create a new generated sprite folder under `assets/sprites`, for example:

```text
assets/sprites/mushroom_hero_3d_frames/
  idle/
  walk/
  run/
  jump/
  cast/
  fall_down/
  punch/
```

- [x] Copy rendered transparent PNG sequences into the target folder.
- [ ] Keep source renders and experiments under `tmp`, not referenced directly by game code.
- [ ] Keep the existing simplified mushroom sprites available as fallback or legacy art.
- [x] Add preview contact sheets or representative stills if useful for future review.

## Gameplay Animation Mapping

- [x] Map current player states to 3D animation sequences.
  - [x] Standing: `idle` loop.
  - [x] Ground movement: `run` loop.
  - [x] Optional slow movement: `walk` loop loaded for future use.
  - [x] Jump rising: `jump` sequence.
  - [x] Falling: non-looping `jump` sequence holds its final frame.
  - [x] Air glide / slow descent: `idle` loop.
  - [x] Water spell: non-looping `cast` sequence.
  - [x] Death: non-looping `fall_down` sequence.
  - [x] Ground pound: `punch` sequence when available.
  - [x] Victory: fallback idle loop.
- [x] Decide whether jump should loop, play once and hold, or choose frames based on vertical velocity.
- [x] Decide whether punch is part of this first pass or reserved for a later ability animation.

## Sprite Loader Changes

- [x] Extend `PlayerSprites` in `assets.py` to support sequence folders.
- [x] Preserve support for the existing six-frame PNG hero folders.
- [x] Normalize every rendered frame into the existing big and small sprite canvases.
  - [x] Big canvas: `PLAYER_BIG_SPRITE_SIZE`.
  - [x] Small canvas: `PLAYER_SMALL_SPRITE_SIZE`.
- [x] Preserve left-facing support by flipping frames at draw time.
- [x] Add fallback behavior when a sequence or frame is missing.
- [x] Avoid changing asset-loading behavior for Tree Sapling, Winged Turtle, or Golden Wolf Pup.

## Player Animation Timing

- [x] Add 30 FPS animation frame selection.
- [x] Confirm timing works correctly in the 60 FPS game loop.
- [x] Loop idle, walk, and run animations.
- [x] Handle non-looping clips such as jump or punch cleanly.
- [x] Ensure animation frame selection does not depend on variable frame rate in a way that causes jitter.
- [x] Keep existing invincibility blink, shrink/grow scaling, death rotation, and run-charge alpha effects working.
- [x] Add transition timing rules.
  - [x] One-shot clips restart on entry: `cast`, `jump`, `punch`, `fall_down`.
  - [x] Looping clips preserve phase where practical: `idle`, `run`, `walk`.
  - [x] Crossfade old sprite to new sprite over 3 game frames for normal state changes.
  - [x] Re-test rapid input changes in dummy SDL: run to idle, cast to idle, fall to glide-idle, death, and double-jump restart.
  - Notes: loop clips use a shared zero-based animation phase; one-shot clips store the entry tick so they restart cleanly. The 3-frame blend starts on the first draw after a state change and drains over the next two draws.

## Rendering Integration

- [x] Update `Player.draw()` in `entities.py` to draw sequence frames when available.
- [x] Preserve the current collision rectangle.
- [x] Preserve current sprite bottom alignment.
- [ ] Check that large 3D frames do not obscure platforms, pipes, enemies, or HUD elements too aggressively.
- [ ] Verify left/right facing animation looks correct after horizontal flipping.
- [ ] Verify small and big mushroom states both render cleanly.

## Verification

- [x] Run a syntax check:

```powershell
.\.venv\Scripts\python.exe -m py_compile main.py settings.py assets.py sound.py entities.py level.py rendering.py game.py
```

- [ ] Run the game:

```powershell
.\.venv\Scripts\python.exe main.py
```

- [ ] Test idle, run, jump, fall, hurt, reset, and level-complete states.
- [x] Run dummy SDL sprite-loading smoke test for the animated mushroom.
  - Loaded animations: cast 69, fall_down 69, idle 300, jump 58, punch 130, run 20, walk 32.
- [x] Run dummy SDL draw smoke test for animated run, cast, glide-idle, and death states.
- [x] Run dummy SDL draw smoke test for transition timing.
  - Loop phases: run and idle started at tick 0.
  - One-shot starts: cast at entry tick 164, fall_down at entry tick 196, double-jump restart at entry tick 220.
  - Crossfade duration: configured to 3 game frames and drained to 0 after three draw calls.
- [ ] Test Water Kingdom / Magic Mushroom level selection.
- [ ] Test left/right facing transitions.
- [ ] Test frame stability at ground contact.
- [ ] Test sprite scale against mushrooms, enemies, pipes, platforms, and the goal refinery.
- [ ] Capture before/after screenshots for review.

## Follow-Up Improvements

- [x] Add Tree Sapling 3D animation set, skipping death/fall-down.
  - Source packages: `tmp/tree_01/tree_idle.zip`, `tree_walking.zip`, `tree_running.zip`, `tree_jump.zip`, `tree_cast_spell.zip`, `tree_punch.zip`.
  - Render script: `tmp/tree_01/render_full_sequences.py`.
  - Output: `assets/sprites/tree_hero_3d_frames`.
  - Counts: idle 57, walk 32, run 20, jump 58, cast 69, punch 130.
  - Preview contact sheet: `tmp/tree_01/sample_render/full_asset_sequences_contact_sheet.png`.
  - Integration: `HEROES["tree"]["animation_dir"]` points to the generated tree sequence folder.
  - Verification: syntax check passed; dummy SDL loaded all six clips and drew run, cast, jump, and ground-pound/punch paths.
- [x] Normalize Tree Sapling 3D sprite scale against alpha bounds.
  - Issue: raw 3D renders had too much transparent padding and only occupied about 70-77% of the in-game 128px sprite height, versus about 87-93% for the legacy heroes.
  - Fix: `HEROES["tree"]` opts into `animation_alpha_normalize` with `animation_target_height_ratio: 0.92`.
  - Loader behavior: compute a stable alpha-union crop per animation clip, then scale that cropped clip into the existing big/small sprite canvases.
  - Result: upright Tree 3D clips now occupy about 86-90% of the 128px sprite height while preserving collision rectangles.
  - Normalized in-game preview sheet: `tmp/tree_01/sample_render/normalized_ingame_contact_sheet.png`.
- [x] Increase Tree Sapling animated sprite canvas to reduce fuzziness.
  - Issue: the detailed Tree model became soft after downsampling from 512px renders into 128px/96px gameplay canvases, then sometimes being upscaled in the start/selection preview.
  - Fix: Tree animated clips now use hero-specific canvases: big 160px, small 120px.
  - Collision rectangles are unchanged; only the rendered animation surface is larger and bottom-aligned.
  - Result: upright big Tree clips now have about 136-142 visible pixels of height instead of about 110-115.
  - Larger in-game preview sheet: `tmp/tree_01/sample_render/larger_canvas_ingame_contact_sheet.png`.
  - Verification: syntax check passed; dummy SDL drew run, idle transition, cast, jump, and punch with 160px animation surfaces.
- [x] Bottom-align Tree Sapling jump frames so game physics owns vertical motion.
  - Issue: the 3D jump animation moved the model upward inside the sprite canvas while Pygame also moved the player upward, making the character appear to shrink/float within the frame.
  - Render script note: `tmp/tree_01/render_full_sequences.py` now records `jump` as a baseline-lock candidate.
  - Loader fix: `HEROES["tree"]` uses `animation_bottom_align_clips: ("jump",)` so jump uses constant clip scale but per-frame alpha bounds for bottom-aligned placement.
  - Result: sampled loaded Tree jump frames now keep a consistent 1px bottom margin.
  - Preview sheet: `tmp/tree_01/sample_render/bottom_aligned_jump_ingame_contact_sheet.png`.
  - Verification: syntax check passed; dummy SDL drew jump and confirmed sampled bottom margins `[1, 1, 1, 1, 1, 1]`.
- [x] Replace full Tree Sapling jump clip with a filtered pose sequence.
  - Issue: even after bottom alignment, the full 58-frame source jump clip included tucked midair poses that reduced visible height from 123px to 91px, so the character still appeared to shrink.
  - First attempt: a 5-frame pose sequence fixed shrink but read too static.
  - Fix: `HEROES["tree"]["animation_clip_frame_indices"]["jump"]` now keeps 41 frames, removing only the worst compressed source frames.
  - Additional fix: `HEROES["tree"]["animation_per_frame_scale_clips"]` includes `jump`, so selected jump frames scale to the same target visual height as idle.
  - Result: visible jump height now ranges from 143px to 145px, matching idle at 142px to 145px.
  - Preview sheet: `tmp/tree_01/sample_render/tree_jump_rescaled_sequence_contact_sheet.png`.
  - Verification: syntax check passed; dummy SDL drew jump and Air descend, confirming jump height parity with idle.
- [x] Delay Water/Rain effect release to sync with cast gesture.
  - Issue: rain cloud spawned immediately on input while the visible Tree hand gesture happened later in the `cast` animation.
  - Fix: water charge is consumed and `cast` starts immediately, but `RainCloud` creation waits `WATER_SPELL_RELEASE_FRAMES` game frames.
  - Current delay: 5 game frames after speeding the cast clip up.
  - Verification: syntax check passed; pending water casts are cleared wherever active rain clouds are cleared.
- [x] Speed up Tree and Mushroom spell cast animations.
  - Fix: `animation_playback_rates` supports per-clip speed multipliers without modifying rendered source frames.
  - Tree and Mushroom now play `cast` at `2.0x`.
  - `CAST_SPELL_FRAMES` changed from 42 to 24.
  - `WATER_SPELL_RELEASE_FRAMES` changed from 10 to 5.
  - Verification: syntax check passed; dummy SDL confirmed 69-frame cast clips advance at 2x for Tree and Mushroom.
- [x] Delay Fireball effect release to sync with cast gesture.
  - Fix: fire charge is consumed and `cast` starts immediately, but `Fireball` creation waits the same short release delay used by Water/Rain.
  - Current delay: 5 game frames after speeding the cast clip up.
  - Direction and projectile origin are sampled at release time, keeping the visual spawn point and travel direction consistent if the player turns during the delay.
  - Verification: syntax check passed; pending fire casts are cleared wherever active fireballs are cleared.
- [x] Apply Tree-style scale and jump stabilization to Magic Mushroom 3D sprites.
  - Issue: current Mushroom 3D clips used a 128px animation canvas; jump loaded at 85-102px visible height while idle loaded at 100-101px, so jump could still appear to shrink.
  - Fix: Mushroom now opts into `animation_alpha_normalize`, 160px/120px animation canvases, `animation_target_height_ratio: 0.92`, and jump bottom-alignment/per-frame scaling.
  - No Mushroom jump frame filtering was added; the full 58-frame sequence is retained unless visual testing shows awkward poses.
  - Verification: syntax check passed; dummy SDL loaded frames now show Mushroom idle at 143-145px visible height and jump at 143-145px visible height.
  - Preview sheet: `tmp/mush_01/sample_render/mushroom_tree_style_ingame_contact_sheet.png`.
- [ ] Add a dedicated hurt/fall animation if the current clips do not read well.
- [ ] Add a dedicated victory animation.
- [ ] Add a dedicated water-cast/rain animation if `punch` is not a good fit.
- [ ] Consider a shared animated sprite API if future heroes also move to 3D prerendered sequences.
