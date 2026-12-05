---
name: codefilm
description: Make an animated short film (or explainer / motion-graphics clip) entirely from code, with no image or video generation — SVG characters and scenery drawn by JavaScript, rendered frame by frame in headless Chromium, encoded with ffmpeg, soundtrack synthesised in Python. Use when the user asks to make a cartoon, animated short, "หนังสั้นแอนิเมชัน", a video "โค้ดล้วน / ไม่วาดสักเส้น", to remake the style of a reference animation, or to add a new shot/scene/character to a codefilm film.
---

# codefilm: animated films made only with code

Engine: `codefilm/engine/` (`render.mjs` renderer, `lib.js` helpers). Example films: `codefilm/films/rain-noodle/` (2D SVG, 16:9),
`codefilm/films/carrot-slice/` (3D three.js/WebGL, 9:16 satisfying/ASMR loop with counters).
Setup once: `bash codefilm/setup.sh` (Playwright + Chromium, numpy/scipy, rea-video).

## The contract

A film is a folder with `index.html` that defines `window.FILM = { duration, fps, width, height, seek(t) }` and `window.FILM_READY`.
`seek(t)` must draw the frame for time `t` **from scratch, as a pure function of t**: no state carried between frames, no `Math.random()`
(use `CF.rng(seed)`), no real-time animation. That is what lets 4 workers render any frames in any order and get identical pixels.

## Workflow

1. **Reference (if the user gives a video):** open a case first (`scripts/new-case.sh <slug> <url>`, see `CLAUDE.md`), which downloads it to
   `refs/<id>/` and runs `rea-video decompose` into `out/<id>/`; then `review` / `apply-review` and write `cases/<id>/README.md`. Use `video/rhythm.md` for cut times and keyframes,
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
8. **Render**: `node engine/render.mjs <film> --workers 4 --audio <film>/out/audio.wav --out ../media/<film>.mp4`, then fill `remake` in the case's `case.json` and run `scripts/build-index.py` (~1560 frames in a couple of minutes).
9. **Verify** with rea-video on the result: shots should split at your cuts and the picture should classify as code render / 2D animation, not AI or live action.

## 3D films (three.js), see `films/carrot-slice/`

- Same contract: `seek(t)` sets every transform from `t` and calls `renderer.render()` once. Use `WebGLRenderer({ preserveDrawingBuffer: true })` and `setPixelRatio(1)`.
  three is in `codefilm/node_modules` (served from the codefilm root), imported via an import map: `"three": "../../node_modules/three/build/three.module.js"`.
- No physics engine stepping: give each body a closed-form path (start → target, eased fall + arc + spin). Precompute per-round data once and cache it by round.
- Many small objects = one `InstancedMesh`. Scale an instance to 0 to hide it. Cap the visible count (~40k renders at ~1 fps per worker in SwiftShader).
- Cutting effects without CSG: a moving `clippingPlanes` plane, and a **stencil cap** for a solid cut face (back faces +1 / front faces -1 into the
  stencil, then a plane on the cut drawn where stencil != 0; needs `WebGLRenderer({ stencil: true })`, off by default since r163). Shading only the
  inside of the shell looks hollow. Colour the cap from the point's position inside the object (same function as the cube colours).
- Props scale with the object: the knife blade is longer than the object it cuts and centred on it; garnish (leaves) attaches at the object's axis.
  Line patterns denser than a pixel: blend to their average coverage in the shader (`fwidth`) instead of aliasing.
- Sound cues come from the page: implement `FILM.events()` and run `render.mjs <film> --events` → `out/events.json`, then `audio.py` reads it.
- Textures: draw on a `<canvas>` (wood grain, bricks) → `CanvasTexture`. Lighting: one shadowed key + `HemisphereLight` + `RoomEnvironment` PMREM.

## House style used so far (flat-vector, cozy, rainy)

- Outline `#2d2a33`, 3 px at character scale; flat fills + one shade shape; pink blush `#f19b94` ellipses; dot eyes with a white highlight.
- Palette: blue-grey rain sky `#4f6478 → #a9b6bd`, muted building colours mixed 25 % toward `#3a4a62`, warm accents (bulb `#ffd27a`, red `#c9463b`).
- Warm light = big radial-gradient ellipse with `mix-blend-mode:screen`; evening = a navy rect at ~22 % over the background only.
- Letterbox 2.39:1 (138 px bars at 1080p), vignette, light animated grain (`feTurbulence` seed = frame % 12).
- Depth: blur far layers (`url(#blur3)`), blurred foreground plants at parallax 1.45, bokeh circles for close-ups.

## Reliability (local and CI)

- One command per film: `codefilm/build.sh <film> [out.mp4]` (events → audio.py → render → ffprobe). CI runs the same script
  (`.github/workflows/render-film.yml`: Actions tab → Run workflow → film name; MP4 + contact sheet come back as an artifact).
- The renderer works in chunks: a failed chunk (page error, crash, ffmpeg error, frame over `--frame-timeout`) is retried (`--retries`, default 2);
  rerunning the same command resumes from finished chunks; the joined video's frame count is checked. A JS error in `seek` fails the chunk.

## Pitfalls already hit

- **SVG blur on thin shapes renders as hard bars**: a filter region in object-bounding-box units collapses on near-zero-width paths.
  Use `filterUnits="userSpaceOnUse"` with a huge region (see `#steamBlur`), and blur a group, not each element.
- **Vertical Thai text breaks** (vowels and tone marks separate). Put Thai signs horizontally.
- **Fonts from `file://` are blocked by CORS** — the renderer serves the repo over a local HTTP server; keep fonts under `codefilm/fonts/` (Kanit, OFL).
- ESM `import 'playwright'` ignores a global install; `render.mjs` uses `createRequire`.
- An element in front of a character must be drawn after it (the tarp lip vs. the auntie's head; the table vs. a seated character).
- **WebGL headless**: the renderer launches Chromium with `--use-angle=swiftshader --enable-unsafe-swiftshader`; without it WebGL may be unavailable.
  If the npm Playwright wants a browser build that is not downloaded, it falls back to `CHROMIUM_PATH` or `/opt/pw-browsers/chromium`.
- **Shader colours are linear**: convert sRGB picks with `pow(c, 2.2)` or they look washed out.
- **Piles hide what is behind them**: put heaps in front of the object, camera high enough to see over.
- Keep the camera framing in mind when placing sky objects (moon, title): compute the visible world box `cy ± 402 / z`.
