# Minecraft build timelapse (ItsMeMx): a wizard-school castle remade from code

Reference: <https://www.youtube.com/shorts/_Kwq7eGAQd0> by ItsMeMx (@itsmemx), "Minas Tirith in Minecraft Timelapse!" (YouTube Short, 9:16).
The user sent the channel (<https://youtube.com/@itsmemx>). We picked this Short because it is the channel's biggest hit (≈6.9 M views) and the closest match to "a fantasy castle".
Remake: [`media/wizard-castle.mp4`](../../media/wizard-castle.mp4) (37.5 s, 1080×1920, 30 fps). It is made only from code (`codefilm/films/wizard-castle/`): a castle inspired by Harry Potter, in the same build-timelapse style.

## 1. What we know about the reference

**rea-video was not run.** YouTube blocked the download ("Sign in to confirm you're not a bot"), and CLAUDE.md says not to work around that.
What we have comes only from the channel's video list and the public thumbnails (including YouTube's automatic frames at 25/50/75 % of the clip). Details: [`rea-video/observations.md`](rea-video/observations.md).

| | Result |
|---|---|
| Picture | Real Minecraft footage with a shader pack (soft shadows, haze, clouds, blue water). Not AI. |
| Structure | One build in stages: empty land → floor plan laid out in stone → walls and districts → finished city, seen from high up among the clouds |
| Overlays | A white quoted caption as the hook in the first shot: an understatement ("We need a small castle…"); a faint channel watermark |
| Camera | Free-flying drone, high three-quarter view that fits 9:16, slow orbits or pushes, a cut between stages |
| Audio | Not heard yet (no file) |
| Hook | The joke in the caption against a mega-build, plus wanting to see the finished result |

## 2. The remake: `codefilm/films/wizard-castle/`

New content (an original castle inspired by a wizard school, not a copy of any specific build) in the same visual language: 9:16, blocks that rise layer by layer, a plan drawn first, drone camera, a quote hook caption, and a final reveal from high up with clouds.
No Minecraft textures or assets are used: all 20 block textures are drawn by code as 16 px pixel art.

| File | What it does |
|---|---|
| `world.js` | The block world as pure data: a terrain heightmap (a cliff plateau in a lake, forest on the shore, rugged stepped cliffs), ≈20k castle blocks built from helpers (`hall`, `tower`, `cone`, `gable`) and a build time for every block: plan (first layer) 1.2–6 s → walls 6–12.4 → towers 12–18.4 → roofs/spires 18–24.4 → details (bridge, flags, lanterns, keeper's hut) 23.6–28.6 |
| `index.html` | three.js. Terrain/trees/clouds are merged meshes of visible faces only. The castle is one mesh where every face carries `aTime = (time placed, time covered by a neighbour)` and its block centre; the vertex shader grows the block in (outCubic, never bigger than the block) and hides faces that get covered. The shadow pass uses the same shader. Sky dome shader (day → sunset → night, stars, moon), Fresnel water shader, a sun moving through one whole day during the build (shadows sweep like a timelapse), and windows/lanterns lighting up one by one at dusk. 6 drone shots cut on the bar |
| `audio.py` | An original waltz in D minor, 120 BPM in 3/4 (1.5 s bars = shot lengths): music box → strings + bass (walls) → flute + timpani (towers) → D major + choir pad at sunset. A stone "tock" for each batch of placed blocks (wood during the detail stage), a whoosh before each cut, and a glassy chime as windows light up |

```bash
cd codefilm && ./build.sh wizard-castle        # events -> audio.py -> 1125 frames -> media/wizard-castle.mp4
node engine/render.mjs films/wizard-castle --stills 3,15,31,37    # check stills
```

## 3. Lessons

- **A voxel build timelapse = 2 numbers per face.** No need to keep 20k objects: put "time placed / time covered" into a vertex attribute, and `seek(t)` only sets `uT`. Interior faces of the finished build are hidden automatically, and nothing is missing mid-build (a face is drawn until its neighbour arrives).
- **9:16 is narrow sideways.** A wide castle has to be shot from a high three-quarter angle or along its long axis so the long side runs into depth (the reference does the same).
- **Steep cliffs need bare-rock tops**: grass on top of every step makes regular staircase stripes. Make columns that drop ≥3 blocks rock.
- **Sand under water makes the lake look pale.** Use dark gravel below the water line.
- **Do not use `pow()` on a negative number in GLSL** (undefined): the outBack `pow(s - 1.0, 3.0)` on SwiftShader returned a positive value, so new blocks started about 5× too large and shrank (they looked like mushrooms). Use `q*q*q` and grow without overshoot (outCubic).
- **The world must be built once** (≈0.1 s); the first frame is slow because of shader compilation and the 4096 px shadow map in SwiftShader (~0.6 s/frame).
- The setup script skips `npm install` if Playwright is already installed globally, so three.js is missing (404 → FILM never appears). Run `npm install` in `codefilm/` first.
