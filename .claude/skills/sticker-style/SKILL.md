---
name: sticker-style
description: Draw LINE-sticker / cute hand-drawn line art (chubby pastel characters, blush, flowers, handwritten Thai text) entirely from code, with no image generation. Use when the user sends a sticker sheet or illustration style to "rea" and remake, or asks for stickers, a sticker pack, cute mascot art, covers or animated line-boil loops without an image generator.
---

# sticker-style: hand-drawn sticker art from code

Kit: `codefilm/sticker/kit.js` (browser global `SK`) + `codefilm/sticker/chars.js` (`SK.critter`), example `codefilm/films/sticker-lab/` (18 stickers), case `cases/005-line-sticker-pastel-pets/`.
Everything returns SVG strings, seeded, pure: renders with the codefilm engine (`node engine/render.mjs films/<film> --query view=... --still 0 --scale 2`).

## Workflow for a new sticker reference
1. `rea` the image like a video case (`cases/NNN-<slug>/`, no rea-video for stills): zoom the sheet to 2x crops per row and write down, per character: line colour/width/taper, closed or open outline,
   fill and shading, patch/blush style, face parts, accent vocabulary (flowers, hearts, sparkles, clouds), text style and where it sits.
2. Map each look to a **pen** in `SK.PEN` (colour, `w`, `press`, `wob`, `taper`, fill, shade, patch, text colour). Add a pen instead of tweaking the existing three.
3. New character = a body (`SK.mochiPts` superellipse + `bottom` squash), ears/limbs via `SK.body`, face via `eyes()/mouth()` in `chars.js`. New **original** characters and wording; never trace the reference.
4. Write stickers as pure functions in `films/<film>/stickers.js`: one character + one big word + 2-4 accents. Cell 370x320 (LINE size), text position by style: brush beside, pen above.
5. Check stills at `--scale 2`, one row at a time, against the reference crop. Fix proportions first (head = body, face low), then props, then colour.
6. Animated: `SK.boil = frame % 3` re-seeds every stroke (line boil), render at 8 fps. Bigger motion = transform the `<g>` of the character (bounce/tilt) per frame.

## What gives the look (all in `kit.js`)
- `inkPath`: ribbon with pressure (slow noise) and tapered ends, wobble = low-frequency noise on the normal + a little tremor, closed shapes overshoot their start.
- `body`: fill offset ~1 px and shrunk 1.5 % from the line (out of register), optional rim shading (`inner`).
- `soft`: blurred patch + firmer core (grey ears, blush, clouds); `blush(..., {ticks})` adds the `///` marks.
- `flower / cloud / plaque / heart / sparkle / burst`, `text(str, x, y, size, {style:'brush'|'pen'|'hand'})` (fonts Mali, Itim in `codefilm/fonts/`, OFL).

## Pitfalls
- SVG blur on thin shapes: give each `soft()` its own filter (the kit does) and keep the region large.
- Keep Thai text horizontal; one `text()` call per line (`lh` sets the line gap, `dx` shifts lines for a staggered look).
- Characters overflow their cell at the bottom if `y` is above ~314 (feet): neighbouring rows show the feet.
- Hands (OK sign, pointing) and props (bowl, clock) look wrong first: draw them in isolation on a test view before putting them in a sticker.
