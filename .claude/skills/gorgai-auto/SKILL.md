---
name: gorgai-auto
description: Fully automated end-to-end DJ Gor Gai Thai tongue-twister Reels factory: plans next episode, generates and checks Suno takes via Composio suno_mcp, judges audio and maps song sections with code (DSP + Suno lyric alignment, no model listening), auto-times beats & script, renders 3D voxel video + 3:4 cover, passes Dual Tech+Vision QA, and auto-publishes to Instagram @itsgorgai.
---

# gorgai-auto: Full-Loop End-to-End DJ Gor Gai Automation

Everything runs end-to-end with **zero manual human input** once a Composio `suno_mcp` connection has credits and Composio `instagram_deer-burgle` (`@itsgorgai`) is active.

## Cloud and phone sessions (Composio key, no CLI)
Sessions started from Claude mobile or the web run in a cloud container with no `composio` CLI and no login. Setup (done once, Dec 2026):
- Environment **`rea-video-workspace`** (personal, saved for this repo). Network is limited to package registries plus `connect.composio.dev`, `api.github.com`, `uploads.github.com`; add a host with `update_environment` only when a request is refused. Its setup script runs `npm install` in `codefilm/` (without `three` the renderer hangs forever with no error).
- The **Composio API key** is a *network secret* of that environment for host `connect.composio.dev` (header `x-consumer-api-key`). The proxy writes it into every request, so **no variable holds it and the repo never contains it**. Never paste it into chat or a file. If a call answers 401/403, ask the user to re-save it (`request_credential`, host `connect.composio.dev`, header `x-consumer-api-key`) or regenerate it at composio.dev and save the new one.
- `scripts/gorgai/bin/composio` is a stand-in for the CLI (`execute` and `link <toolkit> --list` only) that calls Composio's hosted MCP. `common.py` puts it on PATH when no real `composio` exists, so `suno_composio.py`, `publish_ig.py` and the rest run unchanged. Check: `python3 scripts/gorgai/suno_composio.py accounts` lists the Suno accounts with credits.
- Suno accounts seen on the connection are **Free** (50 credits each, `v6-mini`, 0 download credits). Free output is personal, non-commercial only. A batch costs 10 credits (2 takes), so `generate` is cheap, but the MP3 must be downloaded by the user with Suno's own button (`get_song.py`, see step 2). Say so up front instead of promising a finished clip.
- **Phone flow** (user sends a line or "ทำตอน <slug>"): add it to `catalogue.json` (true fact, word glosses, a set that matches the line) -> `plan.py --slug` -> `suno_composio.py generate <slug> --allow-no-download` -> send the take links (best take first) and ask the user to press Download on suno.com and **attach the MP3 to the chat** (a cloud session cannot see their ~/Downloads, so `get_song.py` only works on their own computer) -> copy the upload to `episodes/<slug>/takes/<id8>.mp3` -> `run_episode.py --skip-publish` -> check stills, send the MP4 and cover -> publish only after the user's yes. Never post on your own.
- `codefilm/node_modules` is gitignored: if a render hangs with no output, run `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install` in `codefilm/` (the setup script does this on a fresh session).

## Language of the line (th default, ko)
The series is not Thai only. Set `lang` on the catalogue entry; the look, the DJ and the UK garage style stay the same.
- Language-dependent text lives in one place, `LANGS` in `scripts/gorgai/common.py` (spoken and on-screen "… is easy, innit?", the "no!" line, music-style swaps, hashtags). `plan.py`, the judge question, `auto_script.py` (subtitles, `ig.md`) all read it. A new language = a new entry there plus its letters in `NOT_THAI` (`judge_song.py`) and `auto_script.py`'s text filter.
- `line_th`/`line2_th`/`words[].th` hold the native script whatever the language. Two-part lines set `line2_en` so each hook line gets its own translation. Words with a particle use `tail`/`rtail` (card shows the word, the subtitle shows word + particle).
- Before any publish, check for leftovers of another language in `script.json` and `ig.md`, and look at a still in every subtitle kind (hook, "easy, innit", cards, fail, outro): `giraffe-drawing` went out with "Thai is easy" on a Korean clip.

## Episode Selection & Slapstick Playbook (Read Before Adding New Episodes!)
Always read `gorgai/REPORT.md` (Section 6) before picking or adding new episodes:
- **Never invent fake tongue-twisters**: always web-search real famous Thai tongue-twisters/spoonerisms and check `gorgai/viewer_comments.json` for viewer requests first.
- **3-Gate Viral Filter**: (1) Innocent PG-13 Thai text whose syllables blur/spoonerize into cheeky/naughty sounds at 135 BPM (drives 10–13% DM-Share rate), (2) 1-second Thai nostalgia recognition (`Skip < 35%`), (3) No non-Thai languages or non-challenge songs on `@itsgorgai` (audience is 94%+ Thailand).
- **2-Set Physical Slapstick 3D Choreography**: every episode needs oversized props, a Set 1 -> Set 2 (`x = 40`) neon drop warp, and a multi-prop disaster payoff on `T_FAIL`.
- **Posting window**: publish between `11:30–12:30` or `16:00–18:30` ICT (avoid after `21:00` ICT).

## Full Loop Sequence

### 1. Sync Instagram Metrics & Pick Next Episode
```bash
python3 scripts/gorgai/run_episode.py --sync --plan
```
Reads `gorgai/catalogue.json` + `gorgai/episodes.json`, harvests viewer comments & IG Insights into `gorgai/viewer_comments.json`, picks the next un-published episode `<slug>`, and writes `codefilm/films/gorgai-auto/episodes/<slug>/suno_prompt.json`.

### 2. Generate and Check Suno Takes (Composio `suno_mcp`, no browser)
```bash
python3 scripts/gorgai/suno_composio.py accounts                     # each Suno connection: user, song credits, download credits
python3 scripts/gorgai/suno_composio.py generate <slug> [--batches 1]
python3 scripts/gorgai/suno_composio.py download <slug>              # best take -> episodes/<slug>/takes/<id8>.mp3
```
- `generate` sends `suno_prompt.json` (lyrics, style, exclude styles as `negative_style`, male vocal, weirdness/style influence) to `SUNO_MCP_AUDIO_CREATE`. One batch = 10 credits = 2 takes. It waits for the takes, then checks them.
- **Account first**: it picks a connection with the song credits AND a download credit left, because a song downloads only from the account that made it and the download quota runs out (daily) before song credits do. None has both: it stops. `--allow-no-download` generates anyway on the account with the most credits (the user downloads by hand). Always pass the account to Composio: with several Suno connections an unnamed call lands on any of them and answers `not_found`.
- **Checks** (free, no MP3 needed), written to `episodes/<slug>/suno_takes.json` with a table and `BEST=`: Suno `audio-listen` answers the `judge_song.py` questions (Thai clarity, trap words distinct, groove), lyric alignment measures where the first vocal starts (the intro) and proves the lyrics were sung, analysis gives BPM/key/genre (sometimes `not_found`; ignored). Pass = clarity >= `qa.min_audio_clarity`, lyrics sung; intro > 3 s is a warning. `validate <slug> [--ids … --account …]` re-checks or checks takes made elsewhere.
- **Download**: spends one suno.com download credit, so `download` without `--confirm` only reports `requires_credit` (exit 3) and prints the song link and the path to save it to: ask the user before `--confirm`. Free plans show `download_credits_remaining: 0` most of the time; then the user downloads by hand into `takes/`.
- Not sent: the workspace (no Composio tool lists workspace ids) and the model (Free plans only have `v6-mini`). Suno allows 5 open listen questions per user; the script asks 3 at a time and retries.
- **Getting the take in (one command)**: `python3 scripts/gorgai/get_song.py <slug>` waits for the user to press Download on suno.com, finds the file in `~/Downloads` by the clip id Suno writes into it, copies it to `takes/`, then runs the judge and `auto_script.py`. Run it in the background right after sending the take links. With a plan that has download credits add `--confirm` (ask first) and no hand step is left. It never rewrites an existing `script.json` without `--rebuild`.
- **No third-party downloaders** (sunodown and the like), CDN links or recording: Suno's terms (effective 2026-09-03) forbid getting a copy by any route other than Suno's own download, and Free or Basic output is for personal, non-commercial use only.
- Old browser route (if Composio is down): `.claude/skills/garage-episode/suno.md`.

### 3. Automated Audio Judge -> Auto-Script -> Render -> Dual QA -> Auto-Publish IG
```bash
python3 scripts/gorgai/run_episode.py --slug <slug> --takes codefilm/films/gorgai-auto/episodes/<slug>/takes
```
This single command automatically runs:
1. **`judge_song.py`**: code only, nothing listens to the song. ffmpeg/numpy DSP (`auto_script.dsp_analyse`) measures duration, silence, BPM and drum/vocal activity; Suno's word-level lyric alignment (free, per clip id, from `suno_takes.json`) says which Thai words were sung and when. `thai_clarity_score` = the longest unbroken run of `line_th` that came back, out of 10; `trap_words_distinct` = every trap word sung at comparable rates AND the line sung in the written order at least once. **Hard fail: `hook_exact_hits == 0`** (the line never sung as written), plus duration < 20 s or > 3 s of silence inside. Picks the best take -> `song.mp3`, exits non-zero so the agent can regenerate; `--force` overrides. Without alignment the Thai is not checked and the take fails unless forced.
2. **`auto_script.py`**: Pure-numpy/ffmpeg DSP (2s) measures BPM, bar origin, 30fps `venv`, vocal syllable onsets and drum bars; **`code_song_map` places every section with no model listening** -> writes `script.json`, `ig.md`, and `-14 LUFS` normalized `audio.wav`. The sections come from the `[tags]` in the lyrics `plan.py` sent (`suno_prompt.json`) lined up against Suno's word timings (`alignment.json`, saved by the judge) with one difflib global alignment: each lyric line, and fragments inside it (the English and Thai halves of a gloss, the trap words, `Go`), get their sung span. A line the take skipped maps to nothing and is listed in `song_map.json -> missing` instead of stealing the time of an identical line later in the song. `drop_sec` falls back to the first verse line, then to the DSP drop bars.
3. **Render**: Renders 3:4 Instagram cover (`media/<slug>-cover.jpg`) and 1080x1920 30fps MP4 (`media/<slug>.mp4`, CRF 20) using `codefilm/films/gorgai-auto/index.html?ep=<slug>`.
4. **`qa.py`**: Dual QA Gate — Tech QA (`ffprobe`/loudnorm/blackdetect/freezedetect/<=35MB) + **Gemini Vision QA** inspecting 12-frame `contact.jpg` + `cover.jpg` (`dj_gorgai_visible`, no severe text overlap, cover readable, no visual glitch, `overall_score >= 8`).
5. **`publish_ig.py`**: Uploads assets to GitHub Release `gorgai-<slug>` for clean HTTPS URLs -> creates IG Reel container on `@itsgorgai` (`media_type: REELS`, `cover_url`, `audio_name`, `share_to_feed: true`) -> polls until `FINISHED` -> publishes -> posts pinned-style trap question as first comment -> updates `gorgai/episodes.json`.

Pass `--dry-publish` to run everything through Dual QA and verify IG connection without posting publicly.
The user wants to watch every clip before it goes out: always run with `--skip-publish`, send the MP4, and publish only after their yes. `--force-audio` lets a take through a failed code check (the user's ear decides, e.g. clam-bear scored 6/10 and was approved). Only the Vision QA still uses `gemini-api`, which shares a 5-hour quota: `ask-gemini --usage` before a run, or pass `--skip-vision`.

## The singer never stops (user rule, 2026-12-15)
The user: "there are stretches where the singer doesn't sing; it shouldn't be like that" (samlee-samruay had 14.6 s of instrumental drop, 41.8-56.4 s).
- `scripts/gorgai/close_gaps.py <slug>` cuts every vocal-free stretch longer than 2.5 s down on the song's bar grid (whole bars, less than
  one bar of music left, the medley technique, so no seam is heard; the user also rejected a 4.6 s phin solo at 24-28 s), cuts the tail to 1 bar after the last word, and shifts `alignment.json` to match.
  Originals are kept as `song_full.mp3` / `alignment_full.json`; reruns always cut from them. `run_episode.py` runs it after the judge.
- `qa.py` fails a clip when Suno's word timings show no sung word for more than 3 s inside the clip.
- Do not re-arrange the song (hook pasted x3, sections dropped): the user tried it and called it a mess; keep Suno's order and only close gaps ("cut2").
- In the Suno lyrics prefer vocal tags over the drop ("[Drop, chant the hook over the beat]"), but trust the cut, not the tag.

## Subtitle sync (viewers complain when text is early, late or missing)
`auto_script.py` maps the lyrics we SENT onto the audio, and that drifts: Suno repeats lines, and the onset-based karaoke times were up to 0.43 s off (police-bars). So `run_episode.py` runs `scripts/gorgai/sync_lines.py <slug>` right after it (Korean; Thai episodes are left alone):
- It finds every real occurrence of line 1 and line 2 in Suno's word alignment (`alignment.json`, each Hangul letter = one syllable) and rebuilds the hook (H*) and chant (C*) lines with Suno's own syllable times, so a line Suno sings three times gets three subtitles. English cues (Q1, E1, Q2, END) are retimed to the sung phrase; drop lines show the English verse; cards never overlap.
- **It never writes text for a stretch with no sung words.** It prints those stretches (police-bars: 35–49 s and 59.6–68.7 s). Check them: do not fill them with guessed lines.
- Sanity check (needs no listening): compare the syllable times with the DSP onsets in `song_timing.json`; median offset should be well under 0.1 s (police-bars 0.07 s).
- **Do not trust Suno's `audio-listen` for what is sung or when**: it heard "Sari, sari, sari, da" for a clearly sung Korean line and gave two contradicting answers for the same window. It is fine for clarity/groove scores only. You cannot hear: say which stretches are unverified and let the user listen before anything is posted.
- **No dead air (user, police-bars): a stretch with no sung text makes people swipe away.** `sync_lines.py` fills every gap of 2.2 s or more with cue captions `X*` (the trap question, the trap words, "Say it 3x fast!", "Comment your try!"): true whatever is sung there, never lyrics. The picture must also escalate through the gap (jail-bars: buildings lean in, camera pushes in with a growing shake, sirens sweep, prisoners pop up, then the drop slams the buildings apart).
- **Translation on every sung line (user, police-bars): the English translation sits under the twister every time it is sung, not only in the hook.** `auto_script.py` and `sync_lines.py` put `en` on the hook, chant (C*) and drop lines. `qa.py` fails if a sung line (with `th`, not a cue/CTA/fail line) has no `en`, and fails if any 2.2 s stretch has no line or card on screen.
- **Thai episodes sync the same way** when the catalogue entry has `syllables` (the line split into its sung syllables, joined = `line_th`): `sync_lines.py` matches Suno's per-character times. New Thai entries must have it. Take-quality check for Thai: `audio-listen` clarity is unreliable; judge by alignment (`hook_exact_hits`, which lines/sections Suno placed). **A long stretch with no aligned words (tatee-palm: the 3 build-up chant lines, 29-56 s) means the take skipped it or Suno could not place it: tell the user.** The picture must keep moving there (palm-fall loops the story every 2 bars, escalating, then a 3.6 s tension push-in before the drop).
- Long twisters: keep the subtitle panel small: `line_en` <= ~55 chars (two lines), romanization auto-shrinks to one line.
- If an episode's catalogue words/lines change, re-run `auto_script.py` then `sync_lines.py`; hand edits to `script.json` are lost.

## Post queue: make clips ahead, they post at the agreed slot (user 2026-12-13)
**Read `gorgai/OPERATIONS.md` first: it lists the triggers, the user's rules and the failure playbook.** `schedule.py check` is the pre-flight (a daily 17:00 trigger runs it).
Instagram's API has no "publish later" for Reels (the Composio tool rejects `scheduled_publish_time`), so the schedule is ours:
- `gorgai/schedule.json` (tz Asia/Bangkok, slot 18:00 daily) is the queue. `python3 scripts/gorgai/schedule.py list | add <slug> [--at ISO] [--approve "who/when"] | approve <slug> "who/when" | cancel <slug> | due [--dry]`. `add` without `--at` takes the next free 18:00 slot (one clip per day).
- A recurring scheduled task of this Claude session (trigger `trig_01DvzvbMCZwrkAn5ArY2kD6a`, cron `CRON_TZ=Asia/Bangkok 0 18 * * *`, fires into session `session_01FzwyyXV6eDvg5nGvFefsUX`) runs `git pull`, `schedule.py due`, commits the ledger and tells the user. `due` posts ONE clip per run: the earliest queued one that is **approved**, has `qa.json ok`, and whose `media/<slug>.mp4` and cover are **committed and pushed** (Meta downloads them from raw.githubusercontent.com on the branch; release upload is refused in cloud sessions). Overdue extras are moved to the next free slots, never posted together.
- **Approval is the user's own yes, never mine.** The user may batch-review several finished clips and approve them at once: `add <slug> --approve "user, <date>"`. Unapproved clips stay queued and never post.
- Batch flow for "make clips ahead": for each clip run the normal flow with `--skip-publish`, send the MP4, on the user's yes `schedule.py add`, commit and **push** (schedule.json, media, episode files). Keep >= 2 approved clips queued; the 18:00 run tells the user when the queue is nearly empty.
- Limits: it only fires while the session's scheduled task exists (re-create the trigger if it is deleted); do not delete the branch or force-push over the queued media; if the Composio key is revoked the post fails and the run says so. Check `schedule.py list` and Instagram after a failure before retrying (a half-done publish may have posted).

## What is reused and what is new per episode
- Reused for every clip: the engine, DJ Gor Gai (`codefilm/characters/gorgai.js`), the shot library (`S1_…S14_…` camera moves), text overlay, word cards, and five theme scenes picked by `catalogue.json -> theme` (`market-stage`, `chase-ring`, `egg-stall`, `wok-stall`, `fruit-stall`, each with its `scene` colors and sign).
- Fitted to the song automatically: `auto_script.py` writes `script.json` (shot cuts on the bars, syllable highlight times, card pop times, clip start at the hook, duration) from the MP3, so the picture matches each song without new art.
- New art only when the story needs props no theme has (clam-bear added the `clam-bear` theme: giant clam + bear, about 50 lines in `index.html`). Add the theme block in `index.html`, set `theme` in the catalogue entry, check stills before the full render.
- Caption, cover and `ig.md` are generated per episode.
- **RULE: the set matches who and what the line is about (user 2026-12-12).** Pick the place before building the theme: animals go to their habitat (bear and pig = a forest), a market line to a market, a water line to a canal or sea. Do not leave the default Bangkok soi because it is already there: `bear-pig` shipped on the soi and the user said it should have been a forest. A new place means hiding the soi (`soiGroup.visible` in `index.html`, today only off for `cool-duck`) and building that backdrop in the theme block. State the chosen set in one line when proposing a new episode, and check it in the first test stills.
- **RULE: not just people jumping (user, police-bars v1: "แค่คนกระโดดไปมา").** Tie the action to the joke of the line and to the sung words: `jail-bars` has one prisoner behind single bars and two behind paired bars (swapped at the fail), the cop's baton and the prosecutor's gavel hit on every sung word (`sung(t)` + the line's `syl` times), the camera whips to the building the line is about, an entrance run opens the clip, a build-up escalates, and the drop slams the set apart. Look for the line's own visual pun first.
- **RULE: no single action for the whole clip.** A theme must tell the song's story in 4–5 beats (hook, Q&A reactions, build-up, payoff, party), not loop one action for 70 s (clam-bear v1 was only "clam chases bear" and the user called it boring). Hang the action on the script's own times: Q&A cards (`S.cards`) = the named character reacts, `S.fail[0]` = the payoff (bite + caption line `F1`), `S.drop_t` = party. See the `clam-bear` block in `index.html` (`cbTh`, `cbCam`, `granny`) as the pattern.
- Foreground action hides the DJ in the generic close-up shots (z 4–5). Override them per theme (see `CB_DJ_CLOSE`), and check stills at the payoff and party times before the 20+ min render. The generic shots only cover the ring from the front at z 7–10 in portrait, so keep actors within about ±1.4 m of the booth.
- Change the SET, not just the poses, per section when one action starts to repeat (user on taro-yam v1: "แค่คนดิ้นไปมา"): `taro-yam` v2 moves the cards, the build-up and the party INSIDE a giant mouth set built at `x = 40` (tongue, tooth pillars, string bridges, avalanche, DJ on the tongue), with a pink flash cut in and out (`window.ytFlash`, drawn in `drawUI`) and per-card cameras (`window.ytCam`). Reuse the idea: a second set far from the origin + a flash transition + the DJ moved there for the party.
- Re-rendering after ANY scene change: delete `codefilm/films/gorgai-auto/out/segs_*` first. Chunks are cached by query and chunk size (the folder name changes with workers/length), so stale chunks from the old scene get joined into the new video.
- Lighting: the sky goes day → dusk at the drop (`script.json -> night`, now peak 0.5). Peak 1.0 (full night) made the last third dark with the actors as silhouettes and the user rejected it. Keep the peak ≤ 0.5 and look at a still from the last 20 s.
- `auto_script.py` only writes the fail line `F1` when the song's fail/stutter falls inside the clip; otherwise add it to `script.json` by hand (and it is lost if `auto_script.py` is re-run).

## No Gemini in the audio path at all
`judge_song.py` and the song map are both code now (steps 3.1 and 3.2); only the **Vision** QA in step 3.4 still calls Gemini, and it looks at rendered frames, not the song. Both audio steps need `alignment.json`, which `judge_song.py` writes for the winning take; `auto_script.py` re-fetches it from the winner's `clip_id`/`account` in `audio_judge.json` if the file is gone, and stops with a clear message if neither is available. `--map` still takes a hand-made song map in the same shape. The old faster-whisper route below is only needed when there is no Suno alignment at all (an uploaded or third-party song):
1. Copy the chosen take to `episodes/<slug>/song.mp3` (skip the judge: the user picks the take by ear).
2. Venv outside the repo (system Python is locked by PEP 668): `python3 -m venv <tmp>/fwvenv && <tmp>/fwvenv/bin/python -m pip install faster-whisper`. Then `<venv>/bin/python scripts/beat/words.py episodes/<slug>/song.mp3 --to 95 --lang en` (model download ~1.6 GB, ~4 min; the mix works, no Demucs needed). It hears the English: "Can you say it…", "Thai is easy", the card words, "Say it 3 times fast", "Let's go", the verse lines. Sung Thai comes out as noise.
3. Syllable onsets (`song_timing.json`, run `auto_script.dsp_analyse`) split the Thai lines: line A has N1 syllables, line B N2, so cumulative onset counts give each line's start and end (the intro of taro-yam had 36 = 14 + 22: two hook lines, not four).
4. Write `episodes/<slug>/song_map_manual.json` in the shape `gemini_song_map` returns (hook_lines, can_you_say, thai_is_easy, gloss_cards, trap_card, say_3x_go, chant_lines, drop_sec, fail_stutter, outro_sec) and run `python3 scripts/gorgai/auto_script.py <slug> --map episodes/<slug>/song_map_manual.json`. Say in the reply which timings are inferred; you cannot hear them.
5. `qa.py … --skip-vision` when the vision step is rate-limited, and look at the contact sheet yourself.

## Fixing text or art after the first render (no Gemini needed)
Do NOT re-run `run_episode.py`: it re-judges the audio and rewrites `script.json` (timings can shift). Edit `index.html` / `script.json` / catalogue, render stills at the problem times first (`node engine/render.mjs films/gorgai-auto --query ep=<slug> --prefix chk --stills T1,T2`, run from `codefilm/`), look at them full size, then run only: cover still → `ffmpeg` to `media/<slug>-cover.jpg`, the video render with `--audio episodes/<slug>/audio.wav --out media/<slug>.mp4`, and `scripts/gorgai/qa.py <slug> --video … --cover …` (about 19 min for a 72 s clip).
Text legibility: overlay text lives on a small layer (432×768 units). It is supersampled by `K = 2.5` in `index.html` so Thai vowels and tone marks stay sharp; do not set `K` back to 1. Keep on-screen English to one short line (≥ 18 px); a long translation at 14 px is unreadable. A translation line must translate the line it sits under.

## What the audience rewards (data 2026-12-13, Instagram @claudw.island)

- User's rule: **the animation must be frantic ("ปั่นๆ")**: spinning, tumbling, ghosts, constant motion tied to the sung words. A person only hopping around is not enough.
- Evidence: `tatee-palm` (palm-fall theme: Tatee somersaults off a spinning-hat fall, ghost rises, party) had 31,969 views and 3,351 shares (10.5%) in about 5.5 hours,
  the fastest start of all 10 clips and the same share rate as the two best clips (clam-bear 10.4%, bowl-flip 10.1%, ~72k views each after 6 days).
  Slow or talky clips do worst (police-bars 1.6% shares, giraffe-drawing 2.5%).
- So for every new episode: write the story as a chain of physical events on the sung words (fall, spin, jab, ghost, burst), set matching the line's subject, high intensity in the build-up, never a static stretch.
- Share rate (shares / views) is the number to watch, not likes.
- TikTok/YouTube numbers are not readable through Buffer on our plan (TikTok needs the `insights:read` scope); read them in the apps.
