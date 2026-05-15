# Mythos And Element Roadmap

Working title: **Lumentera: Reclaim the Light**

## Core Mythos

- [x] Adopt `Lumentera: Reclaim the Light` as the current working name.
  - Note: Lumentera frames the setting as the living land of Lume/light, while Reclaim the Light names the restoration arc against MarrowWorks extraction.
- [x] Establish Prince Pomelo as the royal steward who betrayed the old covenant to protect the mystic kingdom.
  - Note: first implementation pass will name him in a short opening story card.
- [x] Establish MarrowWorks as the extraction company invited into the kingdom to strip mine oil, metals, and Lume.
  - Note: first implementation pass will name MarrowWorks in the same opening card.
- [ ] Define Lume as the kingdom's magical life-resource: useful, sacred, and dangerous when extracted greedily.
- [ ] Reframe the player journey around restoring elemental balance rather than simply clearing levels.
- [ ] Keep the tone playful and readable while letting the lore carry mythic weight.
- [ ] Keep names, silhouettes, signs, UI, and level layouts legally distinct from famous platformer source material.

## File Injection Plan

- [x] Add world, level, and story constants to `settings.py`.
  - Note: added Prince Pomelo/MarrowWorks story card copy, four world definitions, and 12 placeholder level definitions.
- [ ] Move hardcoded level placement in `level.py` toward structured level definitions.
- [x] Add a minimal level-selection/progression data model before building full menus.
  - Note: current runtime presents the unfinished levels in the active tier. The player clears every world's Level 1 before Level 2 choices appear.
- [x] Add themed world scenery asset loading.
  - Note: Earth uses the original green nature/environment sprites. Water, Air, and Fire load generated themed variants from world-specific subfolders with Earth originals as fallback.
- [ ] Rename prototype-facing concepts where appropriate:
  - [x] `coins` -> spores or Lume spores.
    - Note: visible HUD already says Spores; internal `player.coins` remains for now to keep the pass small.
  - [x] `level complete` -> balance restored, grove restored, or world-specific restoration text.
    - Note: completion banner now says "BALANCE RESTORED"; select return message says "EARTH 1 RESTORED".
  - [ ] generic `goal` -> restoration objective or extraction core.
- [ ] Keep current prototype visuals and collision rectangles stable while the mythos layer is introduced.
- [ ] Use placeholder objects first; add new NPCs, shrines, and themed props after the level structure exists.

## Progression Rules

- [x] The player starts without all abilities unlocked.
  - Note: normal play now starts at zero element charges unless debug unlock is used.
- [x] Native hero forms are assigned by world instead of selected freely at level start.
  - Decision: hero ids are `tree`, `mushroom`, `turtle`, and `wolf`.
  - Note: Earth 1 now starts as the Tree Sapling native form automatically.
- [x] Each world grants and upgrades one elemental discipline across three levels.
  - Note: encoded as placeholder level metadata. The same prototype layout is reused while tier/world selection and native heroes are tested.
- [x] Progression advances horizontally across worlds before vertically inside a single world.
  - Decision: the player chooses from the remaining Level 1 worlds first. After Earth 1, Water 1, Air 1, and Fire 1 are all restored, the menu advances to remaining Level 2 choices, then Level 3.
- [ ] Later worlds should require previously earned abilities for traversal or restoration.
- [x] Ability upgrades should stack simply at first:
  - [x] Level 1 of a world grants the element.
  - [x] Level 2 improves range, duration, or utility.
  - [x] Level 3 completes that element's basic mastery.
  - Note: encoded as `element_rank` 1-3 in each placeholder level.
- [ ] Keep ability gating generous in early prototypes so levels remain testable.

## World 1: Earth Kingdom

Native hero: Tree Sapling.

Theme: nature consuming and recycling, roots, soil memory, extraction scars, nature taking back machinery.

- [x] Build Earth 1 as the first playable prototype level based closely on the current level.
- [x] Grant Earth Pound in Earth 1.
  - Note: Earth 1 now places a surface Earth stone near the start.
- [x] Generate first-pass Tree Sapling hero sprite frames.
  - Note: feminine high-resolution tree frames live under `assets/sprites/tree_hero_frames`; raw and alpha sheets are preserved under `tmp/imagegen`.
- [ ] Make Earth Pound useful for stopping simple extraction objects.
- [ ] Keep dead mushroom restoration as the main emotional verb.
- [ ] Add one simple restored-state goal: a refinery or pump sinks away and a living tree/fungal landmark rises.
- [ ] Earth 2: require Earth Pound plus Level 1 cross-world learnings to break, settle, or awaken terrain.
- [ ] Earth 2: introduce stronger restoration chaining with roots, soil plugs, and recycled machinery.
- [ ] Earth 3: require upgraded Earth mastery to halt a larger MarrowWorks extraction site.
- [ ] Earth 3: show the Earth kingdom visibly reclaimed as one part of the larger four-world balance.

## World 2: Water Kingdom

Native hero: Magic Mushroom.

Theme: rain cleansing, tides, reflection, currents, moon-pulled waters, poisoned wetlands.

- [x] Build Water 1 as a selectable first-tier target using the current prototype layout.
  - Note: Water 1 currently reuses the hardcoded level while swapping native hero, element stone, HUD context, and progression state.
- [ ] Grant Water Rain Cloud in Water 1.
- [ ] Let rain revive growth, cleanse small poison zones, or fill simple basins.
- [ ] Water 2: improve rain duration, rain width, or growth bonus.
- [ ] Water 2: add simple water-gated traversal or restoration puzzles.
- [ ] Water 3: require accumulated cross-world powers plus upgraded Water to restore a poisoned moon-well, tide gate, or wetland heart.
- [x] Decide whether the turtle is a selectable hero, kingdom citizen type, or both.
  - Decision: Turtle moves to Air as the native hero; Water uses Magic Mushroom.

## World 3: Air Kingdom

Native hero: Winged Turtle, possibly evolving toward a bird-turtle design.

Theme: mobility, change, breath, migration, song, wind, spores carried across distance, clearing smoke.

- [x] Build Air 1 as a selectable first-tier target using the current prototype layout.
  - Note: Air 1 currently reuses the hardcoded level while swapping native hero, element stone, HUD context, and progression state.
- [ ] Grant Air Double Jump or Air Glide in Air 1.
- [ ] Let Air clear smoke, carry spores, or activate wind chimes.
- [ ] Air 2: improve glide control, vertical lift, or wind interaction.
- [ ] Air 2: add simple moving-air traversal using existing platform patterns.
- [ ] Air 3: require accumulated cross-world powers plus upgraded Air to restore a sky shrine or breathway.
- [x] Decide whether the bird hero is playable in this world or introduced as an ally first.
  - Decision: Air's playable native is Winged Turtle for now, with bird-turtle exploration later.

## World 4: Fire Kingdom

Native hero: Golden Wolf Pup.

Theme: power, lightning, ember, courage, purification, controlled destruction, volcanic or forge-like restoration.

- [x] Build Fire 1 as a selectable first-tier target using the current prototype layout.
  - Note: Fire 1 currently reuses the hardcoded level while swapping native hero, element stone, HUD context, and progression state.
- [ ] Grant Fire Projectile or Ember action in Fire 1.
- [ ] Frame Fire as purification and courage, not generic violence.
- [ ] Fire 2: improve fire range, piercing, or ability to burn away corrupted growth.
- [ ] Fire 2: add simple heat-based gates or forge-restoration objects.
- [ ] Fire 3: require accumulated cross-world powers and upgraded Fire to reclaim a major MarrowWorks facility or corrupted royal engine.
- [ ] End Fire 3 with the first complete four-element balance restoration beat.
- [x] Generate first-pass Golden Wolf Pup hero sprite frames.
  - Note: feminine high-resolution wolf frames live under `assets/sprites/wolf_hero_frames`; raw and alpha sheets are preserved under `tmp/imagegen`.

## Small First Implementation Pass

- [x] Add world metadata for Earth, Water, Air, and Fire.
- [x] Add 12 placeholder level definitions: 3 per world.
- [x] Reuse the current hardcoded level as the prototype layout for first-tier world selection.
- [x] Start the player with no element charges in normal progression mode.
- [x] Grant the selected world's element through a simple shrine or pickup.
- [x] Replace fixed world start with tier-based level selection.
  - Note: Left/Right cycles through unfinished worlds at the current level tier; Enter starts the highlighted world. Clearing all Level 1 worlds unlocks Level 2 choices.
- [x] Generate world-specific scenery variants for Water, Air, and Fire.
  - Note: generated 35 sprites per non-Earth world: 5 bushes, 5 grass tufts, 5 background trees, Tree of Life, 6 clouds, 6 hills, grass/dirt tiles and strips, refinery, structure block, and cave gap wall.
  - Paths: `assets/sprites/nature/water`, `assets/sprites/nature/air`, `assets/sprites/nature/fire`, and matching themed folders under `assets/sprites/environment`.
- [x] Replace Water's palette-remapped scenery with fresh aquatic image-generated sprites.
  - Note: Water now uses distinct aquatic silhouettes rather than recolored Earth plants: seagrass, reeds, coral clumps, sponge/tube forms, kelp/coral trees, reef mounds, bubble/mist clouds, sandy seabed terrain, coral stone blocks, underwater cave walls, and a submerged MarrowWorks pump.
  - Source/alpha sheets: `tmp/imagegen/water_nature_generated_*`, `tmp/imagegen/water_trees_generated_*`, `tmp/imagegen/water_background_generated_*`, `tmp/imagegen/water_terrain_generated_*`.
  - Destination paths: `assets/sprites/nature/water` and `assets/sprites/environment/water`.
  - Design note: future Water levels can include underwater variants because the Water world now has reef, seabed, bubble, and submerged-industrial visual language.
- [x] Refine first-pass Water scenery readability.
  - Note: Water ground now uses the shorter `grass_strip.png` and `dirt_strip.png` terrain assets instead of full block tiles for repeated platform surfaces.
  - Note: Water's continuous ground-tuft layer is scaled down to a subtle seabed accent so it no longer forms a tall seaweed wall over background art.
  - Note: Water terrain strips overlap slightly when tiled to hide transparent side seams in the generated art.
- [x] Refine second-pass Water platform and block readability.
  - Note: Water pyramid blocks now use a generated coral-brick sprite at `assets/sprites/environment/water/blocks/coral_brick.png`.
  - Note: Water no longer draws the repeated ground-tuft layer; the current Water foreground relies on placed coral/bush clusters instead.
  - Note: Water platform surface art is raised behind the player so the algae reads as growth emerging around the walkable line instead of a separate lower ground layer.
- [x] Replace Air's palette-remapped scenery with fresh treetop/above-the-clouds sprites.
  - Note: Air now uses distinct treetop silhouettes: cloud canopies, leafy nest bushes, floating sky-islands, woven branch/cloud platform strips, branch-root blocks, vine/cloud gap walls, and a sky-mining MarrowWorks machine.
  - Source/alpha sheets: `tmp/imagegen/air_nature_generated_*` and `tmp/imagegen/air_environment_generated_*`.
  - Destination paths: `assets/sprites/nature/air` and `assets/sprites/environment/air`; older generated Air art is backed up under each folder's `legacy/before_regen_*` path.
  - Rendering note: Air hides the repeated ground-tuft layer, scales placed foreground nature down, overlaps terrain strips, and raises the treetop surface slightly around the player.
- [x] Replace Fire's palette-remapped scenery with fresh Sahara/desert sprites.
  - Note: Fire now uses pale desert silhouettes: cactus/succulent tufts, flowering desert shrubs, acacia/palm background trees, dunes/mesas/oasis hills, sand-crust platform strips, sandstone block/gap textures, a desert MarrowWorks extractor, and a sun/fire Tree of Life shrine.
  - Source/alpha sheets: `tmp/imagegen/fire_nature_generated_*` and `tmp/imagegen/fire_environment_generated_*`.
  - Destination paths: `assets/sprites/nature/fire` and `assets/sprites/environment/fire`; older generated Fire art is backed up under each folder's `legacy/before_regen_*` path.
  - Rendering note: Fire hides the repeated ground-tuft layer, scales placed desert shrubs down, overlaps terrain strips, raises the sandy platform surface slightly, and received an extra alpha cleanup pass to remove chroma-key fringe.
- [x] Keep a debug/demo option that can still unlock all current abilities quickly.
  - Decision: use a keyboard shortcut during play/select/story instead of starting with all abilities.
- [x] Add an Invincible start-screen option for frictionless testing.
  - Note: `I` toggles Invincible on the story/select screens. Invincible players ignore enemy damage and wrap from holes back to the top of the screen.
- [x] Change visible text from generic platformer terms toward restoration language.
- [x] Add a short story note or opening card naming Prince Pomelo and MarrowWorks.
- [x] Run `.\.venv\Scripts\python.exe -m py_compile main.py settings.py assets.py sound.py entities.py level.py rendering.py game.py` after code changes.
  - Note: passed after the first implementation pass and again after the Invincible option.

## Later Content Passes

- [ ] Add Prince Pomelo's royal decrees as environmental signs or banners.
- [ ] Add MarrowWorks logos, permits, pipes, drones, and extraction machines.
- [ ] Add world-specific citizens as background NPCs before making every creature playable.
- [ ] Add element shrines with distinct visual language.
- [ ] Add local color-restoration effects as objectives are completed.
  - Note: base themed scenery exists now; future pass should add in-level before/after restoration state changes rather than only world-level palette/theme swaps.
- [ ] Replace temporary refinery goal flow with world-specific restoration objectives.
- [ ] Add lore snippets through short, skippable storybook panels.
