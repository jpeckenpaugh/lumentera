# Direction Notes

## Working Premise

Build a recognizable but legally distinct parody of early platformer storytelling. The player sees the world from the other side of the old myth: mushrooms, turtles, and other forest creatures are not disposable enemies, but communities that were harmed by invading extractors.

The tone can be funny, strange, and playful without becoming a direct clone. The target is not a one-to-one replacement for a famous game, but a transformed world that players understand as a genre joke.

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

- Modern Mushroom and Winged Turtle hero sprites are active.
- Sky clouds and background hills use generated painterly sprites.
- The ground has a continuous grass tuft layer, with bushes placed as larger foreground accents.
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
