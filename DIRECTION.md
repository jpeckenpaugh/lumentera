# Direction Notes

## Working Title

**Lumentera: Reclaim the Light**

Lumentera is the living land of Lume: light held in soil, water, breath, flame, and creature communities. The title frames the game as a restoration quest rather than only a parody inversion.

## Working Premise

Build a recognizable but legally distinct restoration platformer rooted in the mythos of Lumentera. The player sees the world from the other side of the old platformer myth: creatures and elemental communities are not disposable enemies, but native people harmed by invading extractors.

Prince Pomelo broke his pledge to steward the land and sold extraction rights to MarrowWorks. Oil, metals, and sacred Lume are being mined from the four kingdoms, throwing nature out of balance. The tone can be funny, strange, and playful, but the world should feel original and mythic enough to stand on its own.

## Level 1 Idea

The first level can resemble the emotional rhythm of a classic opening grassland level while looking spent or damaged:

- Dead or wilted creatures that can be revived.
- Broken seed pods, fungal nodes, or living blocks that can be repaired.
- Oil pipes, pump shafts, or mine vents that need to be plugged.
- Background hills and cheerful shapes faded by smoke, dust, or drained color.
- A path that feels like retracing damage from the creatures' perspective.

One possible twist is right-to-left traversal for the opening level, as if the player is walking backward through the invaders' path and restoring the legend from the other side.

## Current Direction

The prototype now emphasizes a softer painted look rather than NES-style pixel art:

- Native hero forms are assigned by world: Tree Sapling for Earth, Magic Mushroom for Water, Winged Turtle for Air, and Golden Wolf Pup for Fire.
- The first target is Level 1 in each world before the Level 2 tier opens.
- Water, Air, and Fire now use generated painterly world-specific sprite sets rather than palette-only variants.
- Earth uses rooted/recycling nature, Water uses aquatic reef/moon imagery, Air uses treetop/above-cloud imagery, and Fire uses pale Sahara/desert imagery.
- Restoration sprites have been upgraded from pixel art to cleaner high-resolution source art.
- The Water spell is now a more expressive restoration action: the cloud emerges from the player, grows upward, rains over a wider area, and can grow baby mushrooms further.

## IP Guardrails

Use genre language, not protected expression.

Avoid:

- Famous character names, silhouettes, costumes, logos, or direct likenesses.
- Exact map layouts.
- Exact musical melodies, sound effects, jingles, or recordings.
- Distinctive UI, power-up designs, or item behavior copied one-for-one.

Prefer:

- Original creature cultures and mythology.
- Original extractor/miner enemy designs.
- Original chiptune music that suggests the era without quoting famous themes.
- Mechanics that make the inversion visible through play.

## Next Refactor Targets

The first major split out of `main.py` has been completed. Useful next steps:

- Move hardcoded level geometry and object placement out of `level.py` into structured level data.
- Continue separating entity update logic from drawing where it reduces coupling.
- Rename prototype concepts toward the new fiction, especially coin/spore/resource naming.
- Replace the current refinery/goal flow with a clearer restoration objective.
- Add repair/revive/plug interactions as first-class mechanics.
- Add a short asset pipeline note for generated sprites, legacy backups, and chroma-key cleanup.
