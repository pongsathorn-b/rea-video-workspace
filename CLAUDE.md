# rea-video-workspace: reverse-engineer reference videos, remake them in code

The user sends reference videos (YouTube, TikTok, …) and asks to "rea" them (break them down with the `rea-video` skill),
then to make a new video in the same style. There will be many cases, of many kinds: keep every case in the same layout.

## Layout

- `cases/NNN-<slug>/` is one reference video: `case.json` (metadata, drives the README table), `README.md` (breakdown + remake recipe + lessons),
  `rea-video/` (`review_answers.json` = Claude's shot-by-shot review, `summary.txt`). Start a case from `cases/_template/`.
- `codefilm/` is the engine (`engine/render.mjs`, `engine/lib.js`) and `codefilm/films/<film>/` the code of each remake (one folder per film).
  How to make films: `.claude/skills/codefilm/SKILL.md`.
- `media/<film>.mp4` holds finished renders (committed).
- Daily channel: `codefilm/films/infinite-slice/` (production film, `?obj=&preset=&seed=`), `codefilm/objects/` (shared objects + sounds),
  `daily/` (catalogue, config, `episodes.json` ledger, REPORT.md), `scripts/daily/` (pick, score, build-episode, qa, metadata, thumb),
  `.github/workflows/daily.yml` (weekly plan -> render -> Releases -> approval). Episode metadata (title, description, first comment,
  thumbnail text) is English. A new object goes in `objects.js` (try it in `slice-lab`) and `daily/catalogue.json` with a true fact.
- Tongue-twister series (Suno song + voxel film + DJ Gor Gai in every clip): `.claude/skills/garage-episode/SKILL.md` (Suno setup and
  lyrics template in `suno.md` next to it), example `codefilm/films/soldier-cement-suno/`, the DJ in `codefilm/characters/` (`README.md` = bible).
- Cloud / phone sessions: environment `rea-video-workspace` holds the Composio key as a network secret (never in the repo, never pasted in chat);
  `scripts/gorgai/bin/composio` stands in for the CLI. Flow and limits: `.claude/skills/gorgai-auto/SKILL.md` -> "Cloud and phone sessions".
- Medley (รวมเพลง, several channel songs joined seamlessly on one bar grid): `.claude/skills/twister-medley/SKILL.md`, tool `scripts/gorgai/medley.py`, example `codefilm/films/twister-medley/`.
- Post queue: clips made ahead are queued in `gorgai/schedule.json` (`scripts/gorgai/schedule.py`) and posted by a recurring scheduled task at 18:00 Bangkok, one per day, only if the user approved them and the media is pushed. Handbook for any session (rules, triggers, failure playbook): `gorgai/OPERATIONS.md`. TikTok and YouTube Shorts go through Buffer (`scripts/gorgai/buffer_post.py`, same handbook). Details: `.claude/skills/gorgai-auto/SKILL.md` -> "Post queue".
- `refs/<case-id>/` (downloaded reference) and `out/<case-id>/` (raw rea-video output) are gitignored. Never commit the creator's
  video or frames; keep text-only artifacts (review answers, summary) in the case folder.
- `scripts/new-case.sh <slug> <url>` creates the next numbered case, downloads the video and runs `rea-video decompose`.
  `scripts/build-index.py` rebuilds the case table in `README.md` from every `case.json`; run it whenever a case changes.

## Workflow for a new reference (for a new tongue-twister episode use the garage-episode skill)

1. `scripts/new-case.sh <slug> <url>`. If downloading is blocked (bot checks), say so; do not work around the site's protections.
2. `rea-video review out/<id>`: look at every shot sheet and strip, fill `out/<id>/review_answers.json`, then `rea-video apply-review out/<id> --by claude`.
   Check what the object really is (the video title and hashtags help), the structure, the overlays, the audio (BPM, key, what the SFX land on), and the hook.
   When the music matters (a beat, a song), run `scripts/beat/analyse.py refs/<id>/ref.mp4 -o out/<id>/beat --breakdown out/<id>/breakdown.json`
   (Demucs stems, beat_this bars, drum grid, swing, bass, key, vocal timing; setup: `scripts/beat/setup.sh`) and copy `beat.md` to `cases/<id>/beat/`.
   Trust it over rea-video's BPM (rea-video halves/thirds swung tempos).
3. Copy `review_answers.json` and `rea-video summary` into `cases/<id>/rea-video/`, then write `cases/<id>/README.md` from the template.
4. Make the remake in `codefilm/films/<film>/` with the codefilm skill: new content, same visual language. No AI image/video generation, no stock assets. A song the user made with AI music (e.g. Suno) may be the soundtrack: measure it and time the picture to it (see `codefilm/films/soldier-cement-suno/`).
   Check stills before the full render. Render to `media/<film>.mp4`, fill `remake` in `case.json`, set `"status": "done"`.
5. `python3 scripts/build-index.py`, then commit, push, and send the MP4 to the user.

The user writes in Thai or English; reply in the language of their message. Docs for the user (README) are in Thai, case breakdowns can be English.
