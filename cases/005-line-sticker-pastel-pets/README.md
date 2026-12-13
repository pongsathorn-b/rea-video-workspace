# LINE sticker sheet: pastel pets, hand-drawn line

Reference: a screenshot of a LINE sticker set (3 rows x 6, Thai text), sent by the user. **Not a video**, so `rea-video` was not used;
the breakdown below is Claude's review of the image. The picture itself is not committed (`refs/` is gitignored, creator's artwork).
Question asked: can this hand-drawn line style be made **from code**, so no image generator is needed?  Answer: **yes** for the line, the flat pastel colour, the
blush/flower/sparkle vocabulary and the text; what code does not give you for free is a *character design* (see Lessons).

Remake: [`media/sticker-lab-sheet.png`](../../media/sticker-lab-sheet.png) (4440x1920, 18 stickers) and a [line-boil loop](../../media/sticker-lab-boil.mp4).
Code: `codefilm/sticker/kit.js` (pens, ink, soft patches, flowers, text), `codefilm/sticker/chars.js` (three original critters),
`codefilm/films/sticker-lab/stickers.js` (the 18 stickers). Skill: `.claude/skills/sticker-style/SKILL.md`.

## 1. Breakdown of the reference

The sheet is three sub-styles. Each row = one character + one pen.

| | Row 1: round hamster | Row 2: bunny with flowers | Row 3: minimal bunny |
|---|---|---|---|
| Line | thin warm grey-brown `#6b5f5a`, ~2 px at 250 px wide, pressure varies, ends taper | thin, even **black**, ~2.5 px, almost no taper | thick soft **grey** `#9b9b9b`, ~4.5 px, round caps |
| Body | white, closed outline | white, closed outline | outline **open at the bottom**; limbs are separate arcs and short vertical strokes |
| Fill | white, tiny light-grey **rim shading** at the lower edge, slightly out of register with the line | flat white | flat white |
| Colour accents | grey ears + grey patch round one eye, edges **blurred** (watercolour) | flat pink blush discs, pastel **periwinkle / pink flowers**, light-blue clouds, 4-point sparkles, gingham plaque | mint "OK" letters, tiny pink hearts, pale-grey inner ears |
| Face | tiny dot eyes with a white highlight, closed `^ ^`, red-outlined mouth with pink tongue | dot eyes, a small outlined pink mouth | dots, `> <` chevrons, tiny pink oval mouth |
| Blush | soft pink ellipse with 3 tick marks `///` | big flat pink disc, no marks | pink disc with 2 tick marks |
| Text | heavy rounded brown brush, big, beside the character | thin dark-brown pen, wide letter-spacing, **above** the character | medium rounded dark-brown handwriting, beside/above |

What makes it read as "hand-drawn LINE sticker": (1) lines are ribbons, not constant-width strokes (pressure + tapered ends); (2) closed outlines overshoot the
start point a little; (3) the colour layer is a bit out of register with the line; (4) edges of colour patches are soft, the line is crisp; (5) every sticker has
the same 3-4 pastel accents and one big readable word; (6) lots of white, chunky proportions (body = head, no neck), blush always present.

## 2. The remake (all code, no image generation)

| File | What it does |
|---|---|
| `codefilm/sticker/kit.js` | `spline` (Catmull-Rom) -> `inkPath` (ribbon with pressure, wobble, tapered ends, overshoot on closed shapes) -> `body` (white fill out of register + outline + rim shading), `soft` (blurred patch), `blush`, `flower`, `cloud`, `plaque`, `heart`, `sparkle`, `text`. Pens `PEN.brown / black / grey` = the three rows. |
| `codefilm/sticker/chars.js` | `critter({kind:'cat'|'bear'|'pup', eyes, mouth, arms, ...})`: original chubby characters (not the reference's), parametric faces, limbs, open-bottom body for the grey pen. |
| `codefilm/films/sticker-lab/stickers.js` | the 18 stickers; `?view=sheet`, `?view=s1..s18`, `?anim=1` (8 fps loop, `SK.boil` re-seeds every stroke = line boil). |
| fonts | `codefilm/fonts/` Mali (thin pen + brush weight), Itim (handwriting), Sriracha: all OFL, from `@fontsource`. |

```bash
cd codefilm
node engine/render.mjs films/sticker-lab --query view=sheet --prefix sheet --scale 2 --still 0   # -> films/sticker-lab/out/sheet_0.00.png
node engine/render.mjs films/sticker-lab --query view=s5 --prefix s5 --still 0                  # one 370x320 sticker (LINE size)
node engine/render.mjs films/sticker-lab --query "view=sheet&anim=1" --out ../media/sticker-lab-boil.mp4
```

## 3. Lessons

- The *line* is the easy part: a pressure-tapered ribbon over a low-frequency wobble already looks hand-inked. A constant `stroke-width` with `stroke-linecap:round` does not.
- Soft colour needs a blurred shape **plus a firmer core** (`soft()`), a single blur looks smudged.
- Misregistration (fill moved ~1 px and shrunk 1.5 %) is what removes the "vector" feel; do not skip it.
- Thai text must be a real handwriting font (Mali/Itim), kept horizontal; the heavy brush look = the same font + a stroke of ~9 % of the size.
- Code is weaker at **character appeal**: proportions and face placement decide cuteness and need to be tuned by eye on stills (the head is the body; face low; blush wide).
  Work per sticker at 2x, compare side by side with the reference, and keep each character's silhouette simple (a superellipse + 1-2 ear shapes).
- Hands/props with complex shape (the OK sign, a bowl, a clock) are the first things to look off: build them from 3-5 `body()` pieces and check them in isolation.
- Not copied from the reference: characters, poses and wording are new; only the visual language (pens, colours, accents, layout) is matched.
