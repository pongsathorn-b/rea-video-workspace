---
name: gorgai-auto
description: Fully automated end-to-end DJ Gor Gai Thai tongue-twister Reels factory: plans next episode, generates Suno takes via browser, judges audio with Gemini Audio, auto-times DSP beats & script, renders 3D voxel video + 3:4 cover, passes Dual Tech+Vision QA, and auto-publishes to Instagram @claudw.island.
---

# gorgai-auto: Full-Loop End-to-End DJ Gor Gai Automation

Everything runs end-to-end with **zero manual human input** once Suno is signed in on the browser and Composio `instagram_deer-burgle` (`@claudw.island`) is active.

## Full Loop Sequence

### 1. Sync Instagram Metrics & Pick Next Episode
```bash
python3 scripts/gorgai/run_episode.py --sync --plan
```
Reads `gorgai/catalogue.json` + `gorgai/episodes.json`, harvests viewer comments & IG Insights into `gorgai/viewer_comments.json`, picks the next un-published episode `<slug>`, and writes `codefilm/films/gorgai-auto/episodes/<slug>/suno_prompt.json`.

### 2. Generate Suno Takes Automatically (Browser Subagent)
Open `https://suno.com/create` (signed-in session), read `suno_prompt.json`, and execute:
1. Switch `Create form mode` to **`Advanced`** (under `Songs` tab).
2. Fill **`Lyrics`** with `suno_prompt.json -> lyrics`. It is a Lexical rich-text editor: `form_input` and `.value` do NOT register (the song then generates with empty lyrics, ~3 min instrumental, and burns credits). Click `Clear lyrics`, then `el.focus()` and dispatch a `paste` `ClipboardEvent` with a `DataTransfer` carrying the text. Check `innerText.length` before Create.
3. Fill **`Styles`** and **`Song Title`** with the native value setter plus an `input` event (`form_input` also works for these). The form resets on every reload or navigation: fill everything in one go, with no `resize_window` in between.
4. Open **`More Options`**: select **`Vocal Gender: Male`**, set **`Weirdness`** to `35%`, **`Style Influence`** to `75%`, **`Duration: Auto`**.
5. Fill **`Song Title (Optional)`** with `suno_prompt.json -> title` (joined Thai line).
6. Click **`Select Workspace`** (use `{ force: true }` on Radix buttons) -> choose **`Gor Gai Garage`**.
7. Click **`Create song`** 1–2 times (2 takes per click = 2–4 takes). If `Create song` shows a cooldown timer, stop and schedule/retry after cooldown.
8. Wait until generation completes (poll `studio-api.prod.suno.com/api/clip/<id>` from the page: `status`, `metadata.duration`, `metadata.prompt` length must equal the lyrics). Then get the MP3 into `codefilm/films/gorgai-auto/episodes/<slug>/takes/`: see "Getting the MP3 to disk" in `.claude/skills/garage-episode/suno.md`. The browser pane cannot save downloads itself.
9. Cloudflare Turnstile may appear on Create: never solve it, the user ticks it. It did not appear on a signed-in session in Dec 2026. Free accounts have no `Gor Gai Garage` workspace/persona and no Exclude-styles field: say so, do not fake it.

### 3. Automated Audio Judge -> Auto-Script -> Render -> Dual QA -> Auto-Publish IG
```bash
python3 scripts/gorgai/run_episode.py --slug <slug> --takes codefilm/films/gorgai-auto/episodes/<slug>/takes
```
This single command automatically runs:
1. **`judge_song.py`**: `gemini-api analyze` listens to every take, scores `thai_clarity >= 7`, `trap_words_distinct == true`, picks the best take -> `song.mp3`. (Exits non-zero if all takes fail so the agent can regenerate.)
2. **`auto_script.py`**: Pure-numpy/ffmpeg DSP (2s) measures BPM, bar origin, 30fps `venv`, vocal syllable onsets, and drum bars + Gemini Audio maps exact semantic timestamps -> writes `script.json`, `ig.md`, and `-14 LUFS` normalized `audio.wav`.
3. **Render**: Renders 3:4 Instagram cover (`media/<slug>-cover.jpg`) and 1080x1920 30fps MP4 (`media/<slug>.mp4`, CRF 20) using `codefilm/films/gorgai-auto/index.html?ep=<slug>`.
4. **`qa.py`**: Dual QA Gate — Tech QA (`ffprobe`/loudnorm/blackdetect/freezedetect/<=35MB) + **Gemini Vision QA** inspecting 12-frame `contact.jpg` + `cover.jpg` (`dj_gorgai_visible`, no severe text overlap, cover readable, no visual glitch, `overall_score >= 8`).
5. **`publish_ig.py`**: Uploads assets to GitHub Release `gorgai-<slug>` for clean HTTPS URLs -> creates IG Reel container on `@claudw.island` (`media_type: REELS`, `cover_url`, `audio_name`, `share_to_feed: true`) -> polls until `FINISHED` -> publishes -> posts pinned-style trap question as first comment -> updates `gorgai/episodes.json`.

Pass `--dry-publish` to run everything through Dual QA and verify IG connection without posting publicly.
The user wants to watch every clip before it goes out: always run with `--skip-publish`, send the MP4, and publish only after their yes. `--force-audio` lets a take through a low Gemini clarity score (the user's ear decides, e.g. clam-bear scored 6/10 and was approved). `gemini-api` shares a 5-hour quota: `ask-gemini --usage` before a run.

## What is reused and what is new per episode
- Reused for every clip: the engine, DJ Gor Gai (`codefilm/characters/gorgai.js`), the shot library (`S1_…S14_…` camera moves), text overlay, word cards, and five theme scenes picked by `catalogue.json -> theme` (`market-stage`, `chase-ring`, `egg-stall`, `wok-stall`, `fruit-stall`, each with its `scene` colors and sign).
- Fitted to the song automatically: `auto_script.py` writes `script.json` (shot cuts on the bars, syllable highlight times, card pop times, clip start at the hook, duration) from the MP3, so the picture matches each song without new art.
- New art only when the story needs props no theme has (clam-bear added the `clam-bear` theme: giant clam + bear, about 50 lines in `index.html`). Add the theme block in `index.html`, set `theme` in the catalogue entry, check stills before the full render.
- Caption, cover and `ig.md` are generated per episode.
- **RULE: no single action for the whole clip.** A theme must tell the song's story in 4–5 beats (hook, Q&A reactions, build-up, payoff, party), not loop one action for 70 s (clam-bear v1 was only "clam chases bear" and the user called it boring). Hang the action on the script's own times: Q&A cards (`S.cards`) = the named character reacts, `S.fail[0]` = the payoff (bite + caption line `F1`), `S.drop_t` = party. See the `clam-bear` block in `index.html` (`cbTh`, `cbCam`, `granny`) as the pattern.
- Foreground action hides the DJ in the generic close-up shots (z 4–5). Override them per theme (see `CB_DJ_CLOSE`), and check stills at the payoff and party times before the 20+ min render. The generic shots only cover the ring from the front at z 7–10 in portrait, so keep actors within about ±1.4 m of the booth.
- `auto_script.py` only writes the fail line `F1` when the song's fail/stutter falls inside the clip; otherwise add it to `script.json` by hand (and it is lost if `auto_script.py` is re-run).

## Fixing text or art after the first render (no Gemini needed)
Do NOT re-run `run_episode.py`: it re-judges the audio and rewrites `script.json` (Gemini calls, timings can shift). Edit `index.html` / `script.json` / catalogue, render stills at the problem times first (`node engine/render.mjs films/gorgai-auto --query ep=<slug> --prefix chk --stills T1,T2`, run from `codefilm/`), look at them full size, then run only: cover still → `ffmpeg` to `media/<slug>-cover.jpg`, the video render with `--audio episodes/<slug>/audio.wav --out media/<slug>.mp4`, and `scripts/gorgai/qa.py <slug> --video … --cover …` (about 19 min for a 72 s clip).
Text legibility: overlay text lives on a small layer (432×768 units). It is supersampled by `K = 2.5` in `index.html` so Thai vowels and tone marks stay sharp; do not set `K` back to 1. Keep on-screen English to one short line (≥ 18 px); a long translation at 14 px is unreadable. A translation line must translate the line it sits under.
