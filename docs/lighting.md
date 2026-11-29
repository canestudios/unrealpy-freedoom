# Lighting: the lit look in detail

How to turn the lit look on is in the [README](../README.md#lighting). This page covers what it lights, the
switch in the menu and the tuning controls.

## What is lit

With Lumen on, the game uses lit materials, point lights on torches, lamps and barrels, flickering sectors, a
sun and a sky light, and muzzle and projectile flashes. Switches, computer screens and lamp textures emit their
bright, coloured pixels (so they light their surroundings, with a small coloured point light in front of
switches and big screens), lava, fire and nukage glow, and water is a glossy Lumen mirror; `GLOW_CLASSES` and
`LIQUIDS` in `lighting.py` list them (`DOOM_GLOW=0` turns it off).

Hardware ray tracing is needed because the procedural meshes have no distance fields, so Lumen's software
tracing cannot see them.

## Switching and tuning at runtime

In the Escape menu, the `LIGHTING: LIT / CLASSIC` row (Enter, or Left/Right) switches the look at runtime without
restarting the level; it appears only when the project settings the README lists are on. Classic swaps every world and
sprite material back to the flat ones, destroys the point lights, sun and sky light, spawns no flashes, and sets
`r.DynamicGlobalIlluminationMethod 0` and `r.ReflectionMethod 0` so the frame does not pay for Lumen; Lit
restores the values read at startup. The choice lasts for the session, across level changes, restarts and loads.

While the look is lit, the menu shows three test sliders below it, drawn as Doom's options-menu thermometer
(`M_THERML/M_THERMM/M_THERMR` with the `M_THERMO` knob, a plain bar if the WAD lacks them) and adjusted with
Left/Right. They are live (no material rebuild, no re-import), neutral by default, and keep their values for the
session across level changes and lit/classic switches. They are hidden in the classic look and when it is
unsupported, and have no effect there.

- `WORLD BRIGHTNESS` (x0.25 to x3.00, 10 steps, neutral x1.00): scales the emission the lit materials give from the
  texture and sector light (`DoomEmissiveMin`, `DoomEmissiveScale` and `DoomEmissive`, set on every material
  instance), so it brightens or darkens the world and what Lumen bounces.
- `LIGHT INTENSITY` (x0.25 to x3.00, 10 steps, neutral x1.00): multiplies the point lights, the sector lights, the
  muzzle and projectile flashes and the sun (not the sky light).
- `EXPOSURE` (-2.0 to +2.0 EV, 0.5 steps, neutral 0): an exposure bias on an unbound post process volume that
  lives with the lit rig. Doom's fixed exposure (`r.EyeAdaptationQuality 0`) ignores a bias, so while lit the
  volume turns eye adaptation on and pins its brightness range to 1, which looks like the fixed exposure.
- Enter on a slider resets it; the `RESET LIGHTING` row resets all three.

## Environment variables

`DOOM_LIGHTING=unlit` forces the classic look at start (the menu can still switch it on when supported);
`DOOM_LIGHTING=lit` logs one warning naming the missing settings and falls back to unlit when they are not all on.
Tuning: `DOOM_LIGHT_UNIT`, `DOOM_SUN_LUX`, `DOOM_EMISSIVE_MIN/SCALE`, `DOOM_INDIRECT`.
