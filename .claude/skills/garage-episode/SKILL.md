---
name: garage-episode
description: Make one episode of the channel's Thai tongue-twister series: a Thai line sung over a Suno "Thai garage" song, a voxel three.js film timed to that song, DJ Gor Gai (the channel's rooster DJ) in every clip, plus an Instagram cover and caption. Use when the user gives a new Thai phrase or tongue-twister, asks for Suno prompts/lyrics for the series, sends a Suno song (MP3/WAV/stems) to make a video from, or asks for a cover, title or caption for an episode.
---

# garage-episode: one Thai tongue-twister episode, Suno song + code-only voxel film

The reference format is case 003 (`cases/003-sayitbruv-thai-garage/README.md`, read sections 2 and 3b). The finished example is
`codefilm/films/soldier-cement-suno/` (ทหารถือปืนแบกปูนไปโบกตึก, `media/soldier-cement-suno.mp4`). Copy it for a new episode.
Film basics (engine, `FILM`/`seek(t)` contract, stills, render) are in `.claude/skills/codefilm/SKILL.md`.

**Rules.**
- The music is AI: the user makes it on Suno. The picture is 100 % code, with no AI image or video and no stock assets.
- The Thai line is always written joined, with no spaces, everywhere.
- DJ Gor Gai appears in every clip (see `codefilm/characters/README.md`).
- Captions and metadata lead in English, with a Thai line too. The user writes in Thai or English: reply in their language.

## 1. The line and the Suno prompt (before any song exists)
- Pick or confirm the line. A good line has about 7–12 syllables, is a real Thai tongue-twister or a natural sentence, and has one
  **trap**: two words a learner mixes up, like ปืน/ปูน (one vowel) or ร/ย/ล. The trap is the joke, the fail and the comment bait.
- Write the gloss: one English word per Thai word, with the romanisation (*Tha-haan thue puen…*).
- Give the user the copy-paste Suno fields from `suno.md`: the same Style every time, plus Lyrics filled from the template.
  The user generates the song and sends WAV/MP3 (+ stems if possible). Never ask for or handle their Suno login.

## 2. Measure the song (trust measurements, not the prompt)
```bash
mkdir -p codefilm/films/<film> && cp <upload> codefilm/films/<film>/song.mp3
python3 scripts/beat/analyse.py codefilm/films/<film>/song.mp3 -o out/<film>/beat      # BPM, bar grid origin, key, bar map per stem
python3 scripts/beat/words.py out/<film>/beat/stems/htdemucs/mix/vocals.wav --to 70   # English word stamps
python3 codefilm/films/<film>/analyse_song.py out/<film>/beat/stems/htdemucs/mix/vocals.wav   # -> song_timing.json (commit it)
```
- From the bar map (`beat.md`), write down the **song map**: when the drums enter and stop, where the full drop is (drums + bass),
  and where the beat stops after the drop. The clip runs from 0 s (the hook) to a bar line where the beat stops, usually 45–65 s.
- **English words** come from `words.py` (large-v3-turbo, no prompt). **Thai syllables** come from the onsets in `song_timing.json`.
  Each sung line is the first N onsets after the line starts (N = its syllable count). If a window holds exactly N onsets that
  match one melody, that is a sung line, even where Whisper hears nothing.
- The user listens; you cannot. Say which timings are inferred (e.g. "the drop seems to sing the line twice") so they can check.

## 3. The film: copy soldier-cement-suno, retime it
- `make_script.py` holds the song constants (BPM, ORIGIN = first downbeat, `B(bar, step)`), the subtitle lines (`thai(t0, t1, id, window)`
  gives the 9 measured syllable times for karaoke), the gloss cards (question time and answer time from word stamps), `sing`
  (who mouths when), `STROKES` (gag beats), and the SHOTS, which cut on song bar lines. It writes `script.json`, which carries the
  vocal loudness `venv` used for the mouths.
- `index.html`: the set, the hosts, the props and gag for the new line, cameras per shot, and the pixel-font overlay (Kanit drawn at 1/2.5
  scale, alpha thresholded at 85 for Thai, scaled up nearest-neighbour). Keep the character and their props **below the subtitle band**
  (look at y ≈ 1.5–1.75), or heads hide behind the text.
- **DJ Gor Gai**, in at least these places:
  - the hook: at the decks;
  - the drop: `pose: 'scratch'` with the head-bob;
  - the fail: `pose: 'fail', face: 'fail'`;
  - the end: `pose: 'point'` with "Your turn!".

  No neon "ก.ไก่" sign above the booth (the user's call after bowl-flip): the deck front already carries his name. `bowl-flip` still
  has one; don't copy it.
  Import from `../../characters/gorgai.js` and drive it with `beat = (t - ORIGIN) / BEAT` and `mouth` from `venv` while he sings.
- `audio.py` cuts `song.mp3` from `clip0` to the clip end with a 0.25 s fade (copy `bowl-flip/audio.py`). `build.sh` runs it.
  If Suno put an instrumental intro before the hook, start the clip on the hook's bar (`CLIP0`) and store clip times in `script.json`, as `bowl-flip/make_script.py` does.
- Check stills across every shot (`render.mjs --stills ... --scale 0.5`, tiled on a contact sheet) before the full render.
- **Rule (user, clam-bear): never one action for the whole clip.** A film that loops a single gag (a chase, a dance) for 70 s is boring and is rejected. Plan 4–5 beats from the song map before coding: the hook, the call-and-response (each named character reacts to its word), the build-up (rising tension), the payoff at the fail/stutter (a visible gag plus its caption), the drop/party. Every beat changes what the actors do and where the camera is. Check one still per beat.
  Full render: `codefilm/build.sh <film>` takes about 5 min for 60 s. Run it in the background with a long timeout; it resumes from finished chunks.

## 4. Cover, title, caption
- Add a `?cover=1` mode to the page: the hero characters with the DJ, no overlay, and a title drawn in the pixel font inside the 3:4
  profile-grid crop (low-res y 96–672). Render it with `--query cover=1 --prefix cover --stills <t>` and save it as `media/<film>-cover.jpg`.
- Write `codefilm/films/<film>/ig.md`, following `soldier-cement-suno/ig.md`. It holds:
  - the title line `Say it 3x fast: LINE + emoji`;
  - the romanisation and meaning;
  - the trap explained in one line;
  - the word glosses;
  - the CTA "Your turn…" plus one Thai line;
  - hashtags;
  - a pinned first comment that asks about the trap.
- Remind the user once that commercial use needs a song made on a paid Suno plan.

## 5. Finish
- Put the film in `media/<film>.mp4`.
- If the episode came from a case, update `case.json` (`remake`) and the case README, then run `python3 scripts/build-index.py`.
- Commit, push, and send the MP4 and the cover to the user, with the caption in the reply.

## Lessons so far
- Suno ignores arrangement tags. In case 003 it put no drums under a hook tagged "full beat", improvised a stutter, and moved the drop to 50 s.
  Re-plan the shots to the song; don't force the song to the plan.
- Use rea-video's BPM never for swung garage. `analyse.py` gives the true tempo and the first downbeat.
- Every timing helper must use the song's grid origin (`t - ORIGIN`), not `t`, or the bounce drifts off the beat.
- `name.startsWith('S1')` also matches S10–S14. Match shot names with `/^S1_/`.
- A material array (`[mat(c)]`) on a geometry without groups, such as LatheGeometry, draws nothing. Use one material.
- Keep signs above the hosts out of the subtitle band in close-ups (raise them, or hide them in that shot).
- Episode 2 (`bowl-flip`, ชามเขียวคว่ำเช้าชามขาวคว่ำค่ำ): Suno added a 7 s intro and sang the line 3x in the hook, 6x after the stutter and 2x at half speed.
- Episode `clam-bear`: v1 was only "clam chases bear" around the booth for 72 s and the user called it boring; v2 added two grannies, reactions on the Q&A cards, a speed-up build, a toe-bite payoff with a close-up and caption, and a hobbling party (pattern in `index.html`, see `gorgai-auto/SKILL.md`).
- Episode 3 (`giant-chase`, ยักษ์ใหญ่ไล่ยักษ์เล็กยักษ์เล็กไล่ยักษ์ใหญ่): with the no-intro template the take opened on the hook (clip0 = 0).
  Check what an upload really is (Whisper the vocal): this one was named after the soldier song. When onsets double on hard consonants,
  time the karaoke from a 16th-step rhythm template snapped to onsets (`tpl_syl`/`fast_syl` in its `make_script.py`).
