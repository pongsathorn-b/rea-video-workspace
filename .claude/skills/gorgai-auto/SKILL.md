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
2. Fill **`Lyrics`** (`Lyrics editor` textbox) with `suno_prompt.json -> lyrics`.
3. Fill **`Styles`** textbox with `suno_prompt.json -> style`.
4. Open **`More Options`**: select **`Vocal Gender: Male`**, set **`Weirdness`** to `35%`, **`Style Influence`** to `75%`, **`Duration: Auto`**.
5. Fill **`Song Title (Optional)`** with `suno_prompt.json -> title` (joined Thai line).
6. Click **`Select Workspace`** (use `{ force: true }` on Radix buttons) -> choose **`Gor Gai Garage`**.
7. Click **`Create song`** 1–2 times (2 takes per click = 2–4 takes). If `Create song` shows a cooldown timer, stop and schedule/retry after cooldown.
8. Wait until generation completes, then download the MP3s into `codefilm/films/gorgai-auto/episodes/<slug>/takes/`.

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
