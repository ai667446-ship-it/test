# Battle VFX SVG Pack

8 reusable transparent SVG effects for a 1920x1080 battle-animation canvas:
- slash.svg
- laser.svg
- shockwave.svg
- particles.svg
- afterimage.svg
- explosion.svg
- magic-circle.svg
- ground-burst.svg

## Use
1. Put the SVG files in your project's `public/effects/` folder (or equivalent).
2. Load them as independent layers above the character/background.
3. Trigger/restart effects by mounting a fresh SVG element or toggling an animation class.
4. For recoloring, change the SVG gradient and stroke colors.
5. Keep character movement and VFX timing separate.

## Important implementation note
These are starter vector effects, not finished character-specific effects. Tune scale, position, color, duration, and blend mode per move. The SVG files include simple CSS entrance/exit animations; for repeatable playback, remount the SVG or clone its element on each trigger.
