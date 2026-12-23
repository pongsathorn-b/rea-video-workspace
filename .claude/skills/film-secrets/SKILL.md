---
name: film-secrets
description: Make a Thai 9:16 explainer (~80 s) about a hidden detail or "secret" in a movie (ความลับในหนัง / Easter egg) that teaches something real - research and fact-check the detail, write the narration, animate it in code with codefilm, deliver MP4 + caption + sources. Use when the user asks for another clip like doom-g-factor or doom-runes, sends a post about a movie detail and says "make video explain", or says "หาข้อมูลเองเลย" for a film-secrets clip.
---

# film-secrets: one movie detail, one real idea, 80 seconds

Examples: `codefilm/films/doom-g-factor/` (a wrong number → the electron g-factor) and `codefilm/films/doom-runes/` (runes on a jacket → code breaking).
**Copy the newest one as the starting point.** The engine and its rules are in `.claude/skills/codefilm/SKILL.md`; this file is what is specific to the series.

## Principles

1. **The detail is the hook, the knowledge is the point.** Pick a detail that opens onto real science, history or maths. An Easter egg with nothing to learn is not enough.
2. **Check before writing the script.** Every claim needs a source. A claim that turns out wrong or outdated is left out and listed in the README.
3. **Separate three things on screen:** fact, fan work or fan theory, and our own explanation. Fan readings carry a label for the whole clip ("ไม่ใช่ประกาศจาก Marvel").
4. **Look at the real object before drawing it.** Find photos (keep them in `/tmp`, never commit them) and redraw by hand. For doom-runes, the first fan tool found online had the wrong letter shapes; only the photos showed it.
5. **Everything is code:** no AI images or video, no stock. The narration is a synthetic voice. No actor likeness: use a dummy, a figure from behind, or an original character.
6. **Warn before spoilers:** a pill in the first seconds, then a full-screen stop with a countdown just before the spoiler.
7. **Credit** whoever found it, on the end card and in the caption, plus "คลิปแฟนเมด ไม่เกี่ยวข้องกับ …". If the script retells one person's post, tell the user to ask that person first.

## Steps

1. **Topic.** If the user gives a post, that is the topic (X posts cannot be fetched: ask for the text). If they say to find one, search, prefer details with several independent sources, and check what is still unsolved or recently changed.
2. **Script.** 8 scenes, 40-45 short phrases: hook → what it is → how it works (2–3) → pay-off → twist → open question or joke. One idea per scene. Spell names and letters the way a Thai speaker says them ("วิกเตอร์", "ตัว ที").
3. **Voice.** One file per scene, `voice/s1..s8.mp3`. Both films use the same Thai male voice, picked by the user. If that voice is not available in the session, audition again and let the user choose. Keep a couple of speech calls spare for timing (step 4).
4. **Timing.** Put subtitles and syllable counts in `SCRIPT` in `prep_voice.py` (`*gold*`, `|` = new line) and run it. It tightens pauses, speeds up 1.2×, and guesses phrase starts from syllables and pauses.
   Look at the printed syl/s: a phrase far from its neighbours (under 3 or over 6) is probably misplaced. To find the true start, have the same voice read those phrases again with clear gaps, match them to the narration with DTW on MFCCs, and put the result in `FIX`.
   `HOLD` adds silence before a phrase (used before spoilers).
5. **Picture.** `props.js` = things, `shots.js` = one function per scene plus the sound cues (`SFX`), timed with `p(k)` = start of phrase k, never with hard-coded seconds.
   Layout: credit/label line y 168, title y 300, picture y 380–1320, subtitle y 1440, nothing important below 1600 (app buttons).
6. **Stills first.** Render about 10 times per pass, put them on one contact sheet, and look at it. Check overlaps, cut-off text, narrow letters, and that frame 0 already works as a hook.
7. **Sound.** `audio.py`: change key and tempo per film and re-point the scene markers (`end0`, `wrong`, `theory`, `back`). Target −14 to −15 LUFS, peak at or below −1 dBFS, voice about 13 dB over the music.
8. **Render.** `codefilm/build.sh <film>` in the background (about 4 min on 2 CPUs), then check the MP4 itself: full decode, frame count, loudness, and a contact sheet across the whole film.
9. **Deliver.** `media/<film>.mp4`, `media/<film>-cover.jpg`, `ig.md` (caption with credits and spoiler note), `README.md` in Thai (files, build, fact-check table with links and date). Tell the user what could not be checked: the agent cannot hear, so ask them to listen for odd names and late subtitles.
10. **Ship.** PR into `main`; merge when the user says so. Merging does not publish anything.

## Pitfalls already hit

- **SVG-only films must have `<meta name="codefilm-raster" content="cpu">`** in `index.html`: about 13 fps instead of 0.4 fps.
- `lib.js` writes attributes in kebab-case, which breaks `pathLength`; `doom-runes/index.html` fixes it in `seek`.
- Flipping a symbol into a Latin letter needs the letter's width, not the symbol's (`LW` in `doom-runes/props.js`).
- Two-line subtitles reach up to y 1350: end picture frames at 1320.
- A camera zoom can cut a character in half at the frame edge: move them out first.
- Counts and percentages on screen are computed in code from the text itself, not typed.
- Cloud sandbox where Playwright cannot download its browser: `npm i @sparticuz/chromium @ffprobe-installer/linux-x64`, `pip install imageio-ffmpeg numpy scipy pillow`, unpack Chromium and set `CHROMIUM_PATH`, then `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm ci` in `codefilm/`.
- `.github/workflows/post-film.yml` calls `scripts/post-film.py`, which is not in the repo (checked 2026-12-23), and needs `media/<film>.youtube.json`. Post by hand until both exist.
