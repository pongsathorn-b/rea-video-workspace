---
name: codefilm
description: Make an animated short film (or explainer / motion-graphics clip) entirely from code, with no image or video generation — SVG characters and scenery drawn by JavaScript, rendered frame by frame in headless Chromium, encoded with ffmpeg, soundtrack synthesised in Python. Use when the user asks to make a cartoon, animated short, "หนังสั้นแอนิเมชัน", a video "โค้ดล้วน / ไม่วาดสักเส้น", to remake the style of a reference animation, or to add a new shot/scene/character to a codefilm film.
---

# codefilm: animated films made only with code

Engine: `codefilm/engine/` (`render.mjs` renderer, `lib.js` helpers). Example film: `codefilm/films/rain-noodle/`.
Setup once: `bash codefilm/setup.sh` (Playwright + Chromium, numpy/scipy, rea-video).

## The contract

A film is a folder with `index.html` that defines `window.FILM = { duration, fps, width, height, seek(t) }` and `window.FILM_READY`.
`seek(t)` must draw the frame for time `t` **from scratch, as a pure function of t**: no state carried between frames, no `Math.random()`
(use `CF.rng(seed)`), no real-time animation. That is what lets 4 workers render any frames in any order and get identical pixels.

## Workflow

1. **Reference (if the user gives a video):** break it down with the `rea-video` skill first
   (`rea-video decompose ref.mp4 -o out/ref --lang en`, then `review` / `apply-review`). Use `video/rhythm.md` for cut times and keyframes,
   the shot keyframe images for layout and palette. Never copy the reference's characters, story or footage — keep the visual language, make the content new.
2. **`timeline.json` first.** Shots (start/end/what), dissolves, rain/weather curve, every sound cue (footsteps, impacts), subtitles, music grid.
   Put cuts on bar lines of the music (`bar = 240 / bpm`), footsteps on eighth notes, impacts on beats. Both `shots.js` and `audio.py` read this file.
3. **Characters as parametric SVG puppets** (`characters.js`): origin at the feet, a pose = a few numbers (hand targets solved with 2-bone IK,
   walk phase, head tilt, eyes `open|closed|happy|wide`, mouth `smile|grin|o|flat` + `talk` 0..1, blush 0..1, bow).
   Check them on a sheet first: `codefilm/films/_character-sheet` → `node engine/render.mjs films/_character-sheet --still 0`.
4. **Props/scenery** (`props.js`): functions returning SVG strings; seeded randomness for windows, rain, puddles.
5. **Shots** (`shots.js`): one function per shot, `S3(t) → svg`. Camera = a transform on a world group (`translate(960 540) scale(z) translate(-x -y)`);
   parallax = layers translated by `camX × factor`. Animate with `CF.key(t, [[t0, v0], [t1, v1]], 'inOutCubic')`.
6. **Look at stills before rendering**: `node engine/render.mjs <film> --stills 4,10.5,19,24.5` → `<film>/out/still_*.png`. Read the PNGs, fix, repeat.
7. **Soundtrack** (`audio.py`): synthesise everything (rain = shaped noise, impacts = decaying partials, piano = additive synthesis, reverb = convolution with
   a synthetic IR). Verify each cue lands: measure transient energy at the cue times.
8. **Render**: `node engine/render.mjs <film> --workers 4 --audio <film>/out/audio.wav --out media/<name>.mp4` (~1560 frames in a couple of minutes).
9. **Verify** with rea-video on the result: shots should split at your cuts and the picture should classify as code render / 2D animation, not AI or live action.

## House style used so far (flat-vector, cozy, rainy)

- Outline `#2d2a33`, 3 px at character scale; flat fills + one shade shape; pink blush `#f19b94` ellipses; dot eyes with a white highlight.
- Palette: blue-grey rain sky `#4f6478 → #a9b6bd`, muted building colours mixed 25 % toward `#3a4a62`, warm accents (bulb `#ffd27a`, red `#c9463b`).
- Warm light = big radial-gradient ellipse with `mix-blend-mode:screen`; evening = a navy rect at ~22 % over the background only.
- Letterbox 2.39:1 (138 px bars at 1080p), vignette, light animated grain (`feTurbulence` seed = frame % 12).
- Depth: blur far layers (`url(#blur3)`), blurred foreground plants at parallax 1.45, bokeh circles for close-ups.

## Pitfalls already hit

- **SVG blur on thin shapes renders as hard bars**: a filter region in object-bounding-box units collapses on near-zero-width paths.
  Use `filterUnits="userSpaceOnUse"` with a huge region (see `#steamBlur`), and blur a group, not each element.
- **Vertical Thai text breaks** (vowels and tone marks separate). Put Thai signs horizontally.
- **Fonts from `file://` are blocked by CORS** — the renderer serves the repo over a local HTTP server; keep fonts under `codefilm/fonts/` (Kanit, OFL).
- ESM `import 'playwright'` ignores a global install; `render.mjs` uses `createRequire`.
- An element in front of a character must be drawn after it (the tarp lip vs. the auntie's head; the table vs. a seated character).
- Keep the camera framing in mind when placing sky objects (moon, title): compute the visible world box `cy ± 402 / z`.
