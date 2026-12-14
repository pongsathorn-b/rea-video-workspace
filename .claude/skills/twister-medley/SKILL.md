---
name: twister-medley
description: Make a seamless medley (รวมเพลง / mashup / megamix) of several of the channel's own tongue-twister songs (Suno, DJ Gor Gai series), joined on one bar grid with no audible seams, then a film for it. Use when the user asks for a medley, "รวมเพลง", "ตัดต่อหลายเพลงเข้าด้วยกัน", a compilation song, or a long YouTube video built from several episodes' songs.
---
# twister-medley: several channel songs, one seamless track

Approved by the user on 2026-12-14 ("แบบนี้ดีเลย… ใช้ technique นี้ได้เลย"). The first one is `codefilm/films/twister-medley/`:
its `medley.config.json` holds the 6 most-viewed IG songs, and the output is `media/twister-medley-audio.mp3`.
The tool is `scripts/gorgai/medley.py`. Its docstring explains the technique.

## Steps
1. **Pick the songs.** Ask which ones, or rank them by views and share rate from `gorgai/episodes.json`. If the user pastes a stats table, use it.
   Only use songs that are the channel's own, and that already have a `song.mp3` and a `script.json`.
2. **Measure each song.** Run `medley.py measure <mp3>...` to get BPM, downbeat and key.
   Never take tempo from old scripts: they were wrong by up to 0.8 BPM and 0.3 beat.
   All Suno songs so far are B♭ at about 135 BPM, so no pitch shift is needed.
   If a song's key is far off from the others, say so and leave it out. Pitch-shifting would only be a last resort.
3. **Write the config.** Create `codefilm/films/<medley>/medley.config.json` (copy the twister-medley one) and run `medley.py bars <config>`.
   It prints each song's lines as bar numbers. Choose segments `[song, a, b, pickup_guess, label]` on whole bars:
   - a hook, a chant or a drop from each song, about 6–8 bars each;
   - the first song's opening hook goes first, and the best song comes back at the end (stumble → party → "Your turn").
   - **Order rule:** a join works only if the incoming pickup fits in the outgoing tail, i.e. the gap between the outgoing song's last sung line and bar `b`.
     Reorder segments until each pickup fits.
   - **Skip stretches with the same shouted phrase over and over** (user, v2: "three time fast เยอะไป" for soldier's drop). Use that song's chant instead.
   - Put a `riser_joins` entry (a code-made noise sweep over the bar before) on a join that goes from a drumless break into a full beat.
4. **Build.** Run `medley.py build <config>`. It writes `medley.wav` (gitignored), `song.mp3` and `medley.json`.
   `medley.json` holds the segment times; the film uses them to cut scenes.
   What `build` does on its own:
   - finds the pickup from the audio (clam-bear's file opens with 0.36 s of silence, which left a hole at 0:11 in v1);
   - joins with a 30 ms equal-power overlap;
   - level-matches the segments;
   - normalizes to -14 LUFS.
5. **Check.** Run `medley.py check <config>`:
   - beat deviation at each join should stay under about 30 ms;
   - a low level at a join can be the song's own staccato (taro-yam), so look at the level curve before changing the cut.
   Optionally run Whisper over the result (`scripts/beat/words.py medley.wav --lang en`) to count repeated phrases.
6. **Send for review.** Copy `song.mp3` to `media/<medley>-audio.mp3`, commit, push and send it.
   List the join times, and say plainly that you cannot hear them, so the user should listen to each one.
   Fix what the user names, by time, then rebuild.
7. **Make the film.** Only once the user approves the audio. For YouTube long-form it is 16:9: `?land=1` in gorgai-auto.
   Each segment shows its own episode's scene and subtitles, cut on the segment times from `medley.json`.

## Tools and limits
- Python needs `numpy`, `soundfile` and `librosa` (soxr resampling).
  In a cloud session, make a venv in the scratchpad and run `pip install librosa soundfile`. Demucs weights are blocked there, and the medley does not need them.
- Whisper in a cloud session needs `HF_HUB_DISABLE_XET=1`, because the xet CDN host is not allowed.
- All the songs are Free Suno output, for personal, non-commercial use only. Say so once if the medley is going to a monetised YouTube channel.
