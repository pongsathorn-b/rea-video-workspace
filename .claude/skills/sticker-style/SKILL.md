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

## Hybrid: image-generator sheet -> LINE files (`scripts/sticker/`)
The user may generate the characters with an image generator (e.g. ChatGPT: one prompt = a sheet of 40) and send the sheet. Code then does the production work:
`scripts/sticker/setup.sh` once (CPU torch + Real-ESRGAN weights from Hugging Face, venv and weights are gitignored), then
`scripts/sticker/.venv/bin/python scripts/sticker/pack.py refs/<name>/sheet.png -o out/<name> --cols 8 --rows 5`
-> transparent background, split per grid cell (small decorations follow the nearest big shape), Real-ESRGAN x4, white sticker outline,
fit into 370x320 (even sizes), `NN.png`, `main.png` 240x240, `tab.png` 96x74, `contact.png` to check by eye. `--only 7,12` redoes single stickers, `--no-ai` = Lanczos baseline.
- A 1536 px sheet of 8x5 gives ~190 px per sticker: AI upscaling makes lines crisp but cannot invent detail; ask the generator for 4x2 sheets (~380 px per sticker) when quality matters.
- Generators misspell Thai (seen in a 40-sheet: เหย้ for เห้ย, เบื่อไหร่ for เมื่อไหร่, สูข for สุข, a malformed ๆ, a broken ง่): fix with `--retext "24=เห้ย!@classic;38=เมื่อไหร่จะเสร็จ..."` (finds the old words, removes them, typesets Mali in the same place, colour and tilt; modes `@tight`/`@classic` when words touch the head or sit beside decorations). Better: ask the generator for NO text and typeset everything from a phrase list.
- Check each sticker for wrong Thai spelling / odd hands; the upscaler can add small artefacts on tiny mouths. Keep the generator's sheets and prompts in `refs/` (gitignored), not in git.
- CLAUDE.md forbids AI image generation for video remakes; for stickers the user chose to allow it, note which tool made the art in the case README.

## Playbook when the user sends a sheet from Claude mobile (cloud session)
1. The photo/PNG arrives as an upload (path in the message). Run `scripts/sticker/run.sh <that path> <name> [--cols C --rows R]` (first run installs the tool, ~4 min; later sessions on a fresh container install again unless the environment has a setup script).
2. Look at `out/<name>/qa-1.png` ... one by one (full size): spelling, hands, stray marks. List the wrong ones to the user in one short message with the fix you propose.
3. Fix words with `--retext` on the same `<name>` (reuses the stored sheet, redoes only those numbers), regenerate, look again.
4. `SendUserFile` the contact sheet first (`display: render`), then the zip (`display: attach`). Keep messages short, the user reads on a phone.
5. Network: the tool needs PyPI, `download.pytorch.org`, `download-r2.pytorch.org`, `huggingface.co` and its CDN (`us.aws.cdn.hf.co`). The Default environment allows them; the limited `rea-video-workspace` environment needs those hosts added (update_environment, user approves).
6. `run.sh` ends with the LINE spec gate (`scripts/sticker/specs.py`: 8/16/24/32/40 files, 370x320 max, even sides, main 240x240, tab 96x74, >=10 px margin, files at the zip root, <1 MB). Do not hand over a set that FAILs.
7. Publishing to LINE Creators Market is NOT done from the cloud session. The user's Mac has their own pipeline (`line-character-studio/engine/submit_line.py` -> `~/projects/line-sticker/scripts/sticker_daily.py`, Chrome DevTools on a logged-in LINE session, `--draft` stops before Request). Hand over: the zip, `meta.json` (see `scripts/sticker/meta.example.json`; `ai_used` must stay true for generator art), and tell the user to start a session on the Mac from the phone (Claude app -> new session -> their computer -> `projects`) and run `python3 engine/submit_line.py sets/<id> --draft` first.
8. Before submitting anything for sale, confirm whose art the style/character comes from. Sheets the user says are their own work (the pastel pets sheet of case 005 and the sets from their line-character-studio) are fine to extend; for any other creator's sheet, ask for an original character first.
