# Mythos And Element Roadmap

## Core Mythos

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
  - Note: current runtime uses `CURRENT_LEVEL_ID = "earth-1"` and keeps the existing hardcoded level as that playable slice.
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
- [x] Each world grants and upgrades one elemental discipline across three levels.
  - Note: encoded as placeholder level metadata; only Earth 1 is playable in this pass.
- [ ] Later worlds should require previously earned abilities for traversal or restoration.
- [x] Ability upgrades should stack simply at first:
  - [x] Level 1 of a world grants the element.
  - [x] Level 2 improves range, duration, or utility.
  - [x] Level 3 completes that element's basic mastery.
  - Note: encoded as `element_rank` 1-3 in each placeholder level.
- [ ] Keep ability gating generous in early prototypes so levels remain testable.

## World 1: Earth Kingdom

Creature focus: mushroom citizens and fungal communities.

Theme: death, rebirth, roots, soil memory, extraction scars, nature taking back machinery.

- [x] Build Earth 1 as the first playable prototype level based closely on the current level.
- [x] Grant Earth Pound in Earth 1.
  - Note: Earth 1 now places a surface Earth stone near the start.
- [ ] Make Earth Pound useful for stopping simple extraction objects.
- [ ] Keep dead mushroom restoration as the main emotional verb.
- [ ] Add one simple restored-state goal: a refinery or pump sinks away and a living tree/fungal landmark rises.
- [ ] Earth 2: require Earth Pound to break, settle, or awaken terrain.
- [ ] Earth 2: introduce stronger restoration chaining with mushrooms, roots, and soil plugs.
- [ ] Earth 3: require upgraded Earth mastery to halt a larger MarrowWorks extraction site.
- [ ] Earth 3: end with the Earth kingdom visibly reclaimed enough to open the route to Water.

## World 2: Water Kingdom

Creature focus: flying turtle or water turtle citizens, with moon and tide influences.

Theme: tides, rain, reflection, cleansing, currents, moon-pulled waters, poisoned wetlands.

- [ ] Build Water 1 after Earth 3 and require Earth ability somewhere in the route.
- [ ] Grant Water Rain Cloud in Water 1.
- [ ] Let rain revive growth, cleanse small poison zones, or fill simple basins.
- [ ] Water 2: improve rain duration, rain width, or growth bonus.
- [ ] Water 2: add simple water-gated traversal or restoration puzzles.
- [ ] Water 3: require Earth plus upgraded Water to restore a poisoned moon-well, tide gate, or wetland heart.
- [ ] Decide whether the turtle is a selectable hero, kingdom citizen type, or both.

## World 3: Air Kingdom

Creature focus: bird citizens, likely golden eagle or related sky creature.

Theme: breath, migration, song, wind, spores carried across distance, clearing smoke.

- [ ] Build Air 1 after Water 3 and require Earth plus Water somewhere in the route.
- [ ] Grant Air Double Jump or Air Glide in Air 1.
- [ ] Let Air clear smoke, carry spores, or activate wind chimes.
- [ ] Air 2: improve glide control, vertical lift, or wind interaction.
- [ ] Air 2: add simple moving-air traversal using existing platform patterns.
- [ ] Air 3: require Earth, Water, and upgraded Air to restore a sky shrine or breathway.
- [ ] Decide whether the bird hero is playable in this world or introduced as an ally first.

## World 4: Fire Kingdom

Creature focus: mammalian citizens, likely wolf.

Theme: ember, courage, heat, purification, controlled destruction, volcanic or forge-like restoration.

- [ ] Build Fire 1 after Air 3 and require Earth, Water, and Air somewhere in the route.
- [ ] Grant Fire Projectile or Ember action in Fire 1.
- [ ] Frame Fire as purification and courage, not generic violence.
- [ ] Fire 2: improve fire range, piercing, or ability to burn away corrupted growth.
- [ ] Fire 2: add simple heat-based gates or forge-restoration objects.
- [ ] Fire 3: require all four elements to reclaim a major MarrowWorks facility or corrupted royal engine.
- [ ] End Fire 3 with the first complete four-element balance restoration beat.

## Small First Implementation Pass

- [x] Add world metadata for Earth, Water, Air, and Fire.
- [x] Add 12 placeholder level definitions: 3 per world.
- [x] Mark the current hardcoded level as Earth 1.
- [x] Start the player with no element charges in normal progression mode.
- [x] Grant Earth in Earth 1 through a simple shrine or pickup.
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
- [ ] Replace temporary refinery goal flow with world-specific restoration objectives.
- [ ] Add lore snippets through short, skippable storybook panels.
