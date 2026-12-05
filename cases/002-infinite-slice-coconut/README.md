# "Infinite slice" coconut TikTok: breakdown and a carrot remake made only from code

Reference: <https://vt.tiktok.com/ZSsnRJFVR/> by @infiniteslice2, "(Post 1) #coconutasmr" (62 s, 720×1280, 30 fps). The object is a **coconut**: a brown shell drawn with fine lines and white flesh inside.
Remake: [`media/carrot-slice.mp4`](../../media/carrot-slice.mp4) (62 s, 1080×1920, 30 fps). Every pixel and every sound in it comes from code: three.js geometry, canvas-drawn textures, numpy-synthesised audio. No image, video, or music generation and no stock assets.

## 1. What rea-video says about the reference

```bash
rea-video decompose refs/002-infinite-slice-coconut/ref.mp4 -o out/002-infinite-slice-coconut --lang en   # tools only, no VLM
rea-video review out/002-infinite-slice-coconut                  # Claude looks at every shot (in place of a VLM)
rea-video apply-review out/002-infinite-slice-coconut --by claude
```

| | Result |
|---|---|
| Picture | **3D render, 100%** of the runtime (all 6 shots; confidence 0.87 after review, 0.57 from tools alone). Runner-up: code render. Clean, stable geometry, PBR lighting with contact shadows, thousands of identical rigid cubes. |
| Structure | 6 **rounds**, each ending in a hard reset. The tool reads each reset as a "shot". CUTS at the end of each round: 10 → ~49 → ~99 → ~250 → ~491 → 1,000. Round lengths: 4.6, 9.0, 9.9, 11.1, 12.0, 15.5 s, so each round is longer and denser than the one before. |
| One round | ① The knife slices across the coconut, faster and faster, and thin lines appear on the skin. ② The knife turns and cuts the other way, and the coconut falls apart from the front face into cubes. ③ The cubes pile into a cone where the coconut stood. |
| Speed cues | Once strokes are faster than about 6 per second, the knife is drawn as a fan of semi-transparent ghost blades (motion blur). Once the cut lines are denser than a pixel, the skin turns darker. |
| Overlays | Big white number plus a small orange "CUTS" label at the top, and the same with "CUBES" at the bottom. Above 100k, CUBES switches to `≈ 1,295,000` (rounded to thousands). |
| Camera | One locked-off virtual camera, three-quarter top-down view. A long wooden board runs diagonally from lower left to upper right, with a dark brick wall behind it and a dark counter below. |
| Audio | No voice. A music bed at about **148 BPM in A minor** (tool guess: stock library), plus whooshes and chops lined up with the counter changes. |
| Hook | Action and a moving counter from frame 0. Viewers keep watching to see how far the numbers go: the payoff is ≈64.5 million cubes in a sugar-like cone. |

Claude's shot-by-shot review: [`rea-video/review_answers.json`](rea-video/review_answers.json) · summary: [`rea-video/summary.txt`](rea-video/summary.txt). The full report (`out/002-infinite-slice-coconut/report.html`) stays local and is not committed, because it is full of the creator's frames.

## 2. The remake: `codefilm/films/carrot-slice/`

Same format, with a carrot instead of a coconut. The engine is the same as for the 2D film (`codefilm/engine/render.mjs`). The page is three.js/WebGL instead of SVG, and headless Chromium draws it with SwiftShader (software GL), so it needs no GPU.

| File | What it does |
|---|---|
| `rounds.json` | The whole script: 6 rounds of `slice` + `dice` cuts with a duration and hold for each. CUTS totals are 10, 50, 100, 250, 500, 1000, and round lengths match the reference. |
| `index.html` | The scene, all procedural. The carrot is a `LatheGeometry` with a radius profile. A shader draws the slice lines and averages them into a darker tone when they get denser than ~2 px. Lengthwise cuts are a **clipping plane** that moves backwards, and the inside of the clipped shell is shaded as the cut face (pale core, deep orange rim). Cubes are a single `InstancedMesh` (up to 42k). Each cube falls from its own place in the carrot to a slot in a cone-shaped heap. The front slabs go first, and the bottom of the heap fills first. The knife is an extruded blade with rivets, plus 7 ghost copies for motion blur. Wood and brick are drawn on `<canvas>` by code. |
| `audio.py` | A knife crunch (band-passed noise plus a board knock) on every cut, deeper chops for the lengthwise cuts, a wooden "tok" for each cube that lands (pitched by cube size), a sugar-pour noise bed shaped by the landing rate, whooshes on round resets, a bell when the last heap settles, and an A-minor 148 BPM bed (pad, pluck arpeggio, kick, hats). |

**One source of truth for picture and sound.** `node engine/render.mjs films/carrot-slice --events` asks the page for `FILM.events()`, which gives the time of every knife impact and every cube landing from the same formulas that draw the frames. `audio.py` builds the soundtrack from that file. In the measured result, each chop rises 9–19 dB above the moment before it.

**The numbers are honest.** The cube edge is `length / (slice + 1)`. CUBES is the true count of cells while it fits on screen (rounds 1–3). Beyond that, the page draws 42k stand-in cubes, and the counter shows `≈ volume / edge³` rounded to thousands (≈14.6 million at 1,000 cuts), scaled by how many cubes have fallen so far. The reference does the same, for the same reason.

```bash
cd codefilm
node engine/render.mjs films/carrot-slice --stills 3.4,11,43.5,61      # check frames
node engine/render.mjs films/carrot-slice --events                     # sound cues
python3 films/carrot-slice/audio.py
node engine/render.mjs films/carrot-slice --workers 4 --audio films/carrot-slice/out/audio.wav --out ../media/carrot-slice.mp4
```

## 3. Lessons (also in the codefilm skill)

- **WebGL in headless Chromium** needs `--use-angle=swiftshader --enable-unsafe-swiftshader`, and `preserveDrawingBuffer: true` so screenshots are not blank. The renderer now passes these flags itself.
- **Keep the page deterministic.** Use seeded RNG only. Draw no physics step by step: every cube's path is a closed-form function of `t`, so 4 workers can render separate blocks of frames.
- **A big heap hides what is behind it.** Put the heap in front of the object, and set the camera high enough to see the rest of the object over it.
- **Colours you set in a shader are linear.** Convert sRGB picks with `pow(c, 2.2)`, or they come out washed out.
- If `npm install` pulls a newer Playwright than the browser on the machine, the renderer falls back to the preinstalled Chromium (`CHROMIUM_PATH` or `/opt/pw-browsers/chromium`).
