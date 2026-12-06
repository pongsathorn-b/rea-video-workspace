# Say it bruv: "Thai is easy, innit?" (ยายกินลำไย น้ำลายยายไหลย้อย on UK garage)

Reference: <https://www.instagram.com/reel/DgFFrKfiKd7/> by Say it bruv, series "Languages on garage" (46.4 s, 720×1280, 30 fps).
Caption: *"Thai is easy, innit? 🇹🇭👵 … Dex said 'nam-yai-lai' 💀 Can you say it 3x fast?"* #ThaiIsEasy #LearnThai #LanguageChallenge #ukgarage
Remake: [`media/soldier-cement.mp4`](../../media/soldier-cement.mp4), **ทหารถือปืนแบกปูนไปโบกตึก** (46.7 s, 1080×1920, 30 fps), made only from code (`codefilm/films/soldier-cement/`): voxel 3D in three.js, a pixel-font overlay, and a soundtrack synthesised in Python, voice included. No AI generation, no samples, no stock assets.

## 1. What rea-video says about the reference

```bash
rea-video decompose refs/003-sayitbruv-thai-garage/ref.mp4 -o out/003-sayitbruv-thai-garage --lang en   # tools only, no VLM
rea-video review out/003-sayitbruv-thai-garage                    # Claude looks at every shot (in place of a VLM)
rea-video apply-review out/003-sayitbruv-thai-garage --by claude
```

| | Result |
|---|---|
| Picture | **3D render, 100 %** (all 7 shots; 0.85 after review, 0.52 from tools alone). Voxel / blocky low-poly characters (Crossy-Road-like): box heads and limbs that rotate rigidly at the joints, a flat pink rectangle for a mouth that switches between fixed shapes (lip-flap), flat colours, soft night light. Frame by frame at 0.1 s (orbit 23.0–24.1 s, close-up 39.6–40.7 s) the shirt patterns stay glued to the boxes, nothing bends, and the Thai stall signs (ก๋วยเตี๋ยว, ลำไย) stay crisp, so the **frames are rendered by a 3D engine, not generated as AI video**. **AI was used to make it** (per the user): AI-generated 3D models and/or AI-written scene code, then rendered (the same kind of pipeline as case 001). |
| Cast | **Dex** (brown skin, pink beret, yellow shades, plaid shirt + gold chain, striped trousers) tries and fails; **friend** (pink shades, purple shirt with gold crosses, orange striped trousers) corrects him; tiny **grandma** (white bun, cane) next to a **longan stall** = the "yai" of the sentence. |
| Scene | One set: a Thai night street market, purple gradient sky, pixel clouds, blocky shophouses and towers with lit windows, grey plaza. |
| Structure | 7 shots. ① 0–14 s wide dolly-in, the line, "Thai is easy, innit?", then a **word-by-word gloss** (Grandma? *Yai* ยาย / Longan? *Lam-yai* ลำไย / Saliva? Flow? *Lai* ไหล / Drip? *Yoi* ย้อย / Innit?). ② 14–22 s beat drops on "Say it three times fast. Go!", line ×3. ③ 22–31 s low orbit, English rap verse ("Grandma on the step with a bag of fruit … tried it in Thai and my tongue said bye … Nah, I've got this. One more go!"). ④ 31–35 s line + translation, "Ngai mak, chai mai? (so easy, right?)". ⑤ 35–39 s close-up **fail**: "Yai… lam… nam-yai-lai?" + pink pixel skull. ⑥ 39–42 s friend: "Mai chai! (no!)" + clean line. ⑦ 42–46 s "Thai is easy, chai mai?" (loops to the start). |
| Overlays | Pixel font (Press-Start-2P-like) in dark translucent boxes, top third. Three layers: romanised line (gold), English meaning (gold, in brackets), Thai script (white). Gloss cards: small white English question + big gold romanised word + white Thai word. One sticker: pink pixel skull on the fail. |
| Camera | Virtual camera: wide establishing dolly-in, medium two-shot, low orbit around legs, push-in close-ups for the fail and the correction. Cuts follow the lines, not the beat. |
| Audio | A **UK garage (2-step) song at 134 BPM in B♭ minor**, with sung / rapped vocals, laid across cuts as one track. The caption says full tracks are on Spotify/SoundCloud, so the song is made first and the animation is cut to it. Human singer vs AI-generated song: to confirm. Full beat analysis in section 2 and [`beat/beat.md`](beat/beat.md). rea-video's own reading (89 BPM, F major, "music from 14 s") was wrong on all three: it read the swing as 2/3 tempo, the key from the melody's 5th, and missed the pads under the intro. |
| Hook | The tongue-twister itself in big subtitles in the first second, before any context, then sarcasm ("Thai is easy, innit?"). The fail + skull is the joke and the comment bait ("Can you say it 3x fast?"); Thai viewers comment to correct, learners comment to try. |

Claude's shot-by-shot review: [`rea-video/review_answers.json`](rea-video/review_answers.json) · summary: [`rea-video/summary.txt`](rea-video/summary.txt). The full report (`out/003-sayitbruv-thai-garage/report.html`) stays local (creator's frames).


## 2. Why the beat works (scripts/beat/analyse.py)

```bash
scripts/beat/setup.sh     # once: torch (CPU), Demucs, librosa, beat_this, faster-whisper
python3 scripts/beat/analyse.py refs/003-sayitbruv-thai-garage/ref.mp4 -o out/003-sayitbruv-thai-garage/beat \
        --breakdown out/003-sayitbruv-thai-garage/breakdown.json      # -> beat/beat.md
```

Stems from Demucs (drums / bass / vocals / other), bar lines from beat_this, everything else measured on the stems. Grid: **134.0 BPM, 4/4, bar 1.792 s, bar 1 at 0.91 s.** The whole video sits on this grid, the spoken intro included.

**Arrangement: it holds the drums back for 12 bars.**

| bars | time | what plays | picture |
|---|---|---|---|
| 1–8 | 0–14.0 s | pads/keys (B♭m chords) + voice only, no drums, no bass | wide dolly-in, word gloss cards |
| 9–12 | 15.2–22.3 s | same, the line chanted 3× fast; drum pickup in bar 12 | "Say it three times fast. Go!" |
| **13** | **22.40 s** | **DROP: kick + clap + hats + sub bass all enter on bar 13 beat 1 (−2 ms)** | cut to the low orbit 0.5 s before, on the pickup beat |
| 13–16 | 22.4–29.6 s | full 2-step groove, English rap verse | orbit around the pair |
| **17** | **29.6–31.4 s** | **STOP: drums, bass and pads cut, only the voice: "Nah, I've got this. One more go!"** | |
| **18–25** | **31.4–45.7 s** | **re-drop**, hook + translation, the fail, the correction, outro | two-shot, then close-ups |
| 26 | 45.7 s | out | |

So the 46 s are: 22 s of tension (no drums), a drop, a 1-bar stop, a re-drop. The drop is held back until the viewer has learned the line, then the beat rewards them for it.

**The drum pattern is textbook 2-step garage** (average of the 12 full drum bars):

```
kick        █ · · · ░ · · · · · ▓ · ░ · · ·    kick on 1 and the "and" of 3 (faint low hits on 2 and 4 are probably the clap's body)
snare/clap  ▓ · ▓ · █ · ▓ ▓ · ░ ▓ · █ · ▓ ·    clap on 2 and 4
hats        ▓ ▓ █ · █ · █ ▓ · ▓ ▓ · █ · █ ·    8ths + swung 16ths
            1 e + a 2 e + a 3 e + a 4 e + a
```

- **Beat 3 is empty on every drum.** Skipping the kick on 3 and landing it on the "and" of 3 is what makes it 2-step: the groove limps forward instead of marching (4-on-the-floor house would hit all four beats).
- **Swing ≈ 64 %**: each off-16th hat is played late, close to a triplet (66 %). This shuffle is the garage "bounce"; it is also what fooled rea-video into 89 BPM (2/3 of 134).

**Bass and chords: a 2-bar rising loop, bVI – bVII – i in B♭ minor.** Sub bass G♭1 on beat 1 (held ~2 beats) → A♭1 pushed onto the "and" of 3 (syncopated, same spot as the kick) → B♭1 on the next downbeat, held a full bar. Chords on top: G♭maj7 → A♭7 → B♭m7. Climbing up to the home note every 2 bars gives a "lift" that resolves over and over, which loops well on a 46 s reel. Key fit: B♭ minor 0.85 (Krumhansl), runner-up G♭ major 0.70.

**The vocal: the Thai tones become the melody.**
- Intro (bars 1–4): the line "Yai kin lam-yai, nam-lai yai lai yoi" is spoken, but its pitches walk up the **B♭ minor pentatonic** (A♭3 B♭3 D♭4 E♭4 F4). Thai tones become a tune that sits in the song's key.
- The 3× chant (bars 9–12): 82 % of syllables on 8th notes, median 16 ms off the grid (random would be 28 ms), ending on a repeated F4 (the 5th) that hangs on the top of the build into the drop.
- Rap verse (bars 13–16): 5.2 syllables/s (8th-note flow) on a near-monotone F3: the rhythm carries it, not the melody.
- The fail is acted as a rhythm fail: "Yai… lam… nam-yai-lai?" breaks the flow, then the correction lands back on the grid.

**Picture and sound effects vs the beat.** Cuts follow the lines, not the beat (100–200 ms off, except 42.40 s on beat). The one cut that matters is placed **one beat before the drop** (21.87 s), so the new camera angle and the drums arrive together. The ~10 pops/whooshes come from rea-video's SFX finder and land on subtitle pops, not on beats.

**Why it's viral (sound side):** (1) the tongue-twister is the hook melody, so hearing it once makes you try it; (2) 22 s of build with no drums, then a hard drop after you've learned the line; (3) 2-step swing at 134 BPM is a familiar UK sound that clashes funnily with a Thai granny sentence; (4) the 1-bar stop and the "One more go!" re-drop restart the energy halfway; (5) the bVI–bVII–i loop and the outro line loop cleanly back to the start.

## 3. The remake: `codefilm/films/soldier-cement/`

**New line, same format.** ทหารถือปืนแบกปูนไปโบกตึก (*Tha-haan thue puen, baek puun pai bok tuek*, "a soldier holds a gun, carries cement to plaster a building"). Like the reference it has 9 syllables, and its trap is one vowel: ปืน *puen* (gun) vs ปูน *puun* (cement). New cast and set: two voxel hosts of our own (Nok: green bucket hat, orange shades, mint flower shirt; Bam: backwards cap, yellow hoodie, mic) and a voxel soldier at a Bangkok building site at sunset (bamboo scaffold, brick wall, tangled power lines, Thai shop signs, a หมูปิ้ง cart).

| bars | time | picture | sound |
|---|---|---|---|
| 1–3 | 0–5.4 s | wide dolly-in over the soi; hook line, then "Thai is easy, innit?" | pads only; the line sung slowly by Nok |
| 4–8 | 5.4–14.3 s | 8 gloss cards (Soldier? *Tha-haan* ทหาร … Building? *Tuek* ตึก), then the trap card *Puen ≠ Puun* | Nok asks in English, Bam answers the Thai word; a blip on every card |
| 9–12 | 14.3–21.5 s | two-shot, "Say it three times fast. Go!", chant ×3 with a 1x/2x/3x badge | riser + snare pickup; **cut one beat before the drop** |
| 13–16 | 21.5–28.7 s | **DROP**: low orbit following the soldier plastering the wall; one patch of plaster per trowel stroke | 2-step drums + sub bass enter on bar 13 beat 1; English rap verse; trowel scrapes on beats 2 and 4 |
| 17 | 28.7–30.4 s | **STOP**: push-in on the hosts, "Nah, I've got this. One more go!" | tape stop, then voice only |
| 18–19 | 30.4–34.0 s | re-drop: the line with its meaning, then "Ngai mak, chai mai? (so easy, right?)" | full groove back |
| 20–21 | 34.0–37.6 s | **fail**: close-up Nok scratching his head, "Tha-haan thue PUUN… baek PUEN…?"; behind him the soldier now holds the sack like a gun and carries the gun on his shoulder; pixel skull | flat tones, off the grid; chiptune "wah-wah" |
| 22–23 | 37.6–41.2 s | Bam: "Mai chai! (no!)" + the clean line; the soldier swaps back | |
| 24–26 | 41.2–46.7 s | "Thai is easy, chai mai?", "555" (Thai for hahaha), pull back to the plastered building, the soldier salutes | drums out, pads ring, fade |

| File | What it does |
|---|---|
| `make_script.py` → `script.json` | **The single timeline.** Bar grid (134 BPM), every syllable (time, length, who, onset consonant, vowel, final, start/end pitch from its Thai tone), subtitle lines, gloss cards, SFX, shots, the music arrangement. Both the page and `audio.py` read it, so mouths, highlights and the voice cannot drift apart. |
| `index.html` | three.js voxel scene: characters from `BoxGeometry` with pivots (legs, hips, arms, neck), canvas-drawn shirt patterns (pixel-filtered), sunglasses or eyes, a mouth box that snaps between 3 shapes from the syllable envelope, beat bounce/nod/arm pumps that follow whether the drums are playing. The wall's 32 plaster patches appear one per trowel stroke in a snake order, and the soldier slides to the next patch after each stroke. The overlay is drawn at 1/2.5 scale with Kanit, alpha-thresholded so every pixel is solid, then scaled up with nearest-neighbour: a pixel font that also does Thai. The active word lights up in both the romanised and the Thai line. |
| `audio.py` | Everything synthesised. **Voice:** additive formant synthesis (harmonics of f0 weighted by F1–F3 of the vowel, diphthongs glide, nasal finals close to /n/, dead syllables end in a glottal stop), consonants as shaped noise bursts, Thai tones as pitch contours on the B♭ minor pentatonic (high = A♭4, mid = F4, low = D♭4, rising glides up, the last word falls to B♭3). Nok sings the notes, Bam a fifth lower. **Music:** the section 2 recipe (2-step kick on 1 and the "and" of 3, claps on 2/4, hats with 64 % swing and beat 3 empty, G♭–A♭–B♭ sub bass, G♭maj7–A♭7–B♭m7 pads and organ stabs, sidechain pump), drums held to bar 13, tape stop into the bar-17 break. The music ducks ~4 dB under the voice. |

```bash
cd codefilm
python3 films/soldier-cement/make_script.py                       # timeline
node engine/render.mjs films/soldier-cement --stills 0.3,11,23.5,36.6   # check frames
WORKERS=4 ./build.sh soldier-cement                                 # audio + frames -> media/soldier-cement.mp4
```

**rea-video on the finished film** (`rea-video decompose media/soldier-cement.mp4`): 3D render 100 %, 134.2 BPM, shot boundaries at the planned cuts (14.33, 21.07, 28.67, 34.03, 37.63, 41.20 s) plus two subtitle-driven splits in bars 18–19. Its "AI-generated music" label is only its default guess for a bed it cannot trace; the track is synthesised in `audio.py`.

**Checked with the same tools as the reference.** `scripts/beat/analyse.py` on the soundtrack gives 133.9 BPM, B♭ minor (0.84), bass G♭1–A♭1–B♭1, drums entering at 21.48 s. The voice's pitch track follows the planned tone contours (high *Tha*, rising *haan*/*thue*, flat *puen*/*puun* on F4, low *baek*/*bok*, *tuek* down to B♭3).

### 3b. Version 2 with an AI song: `codefilm/films/soldier-cement-suno/` → `media/soldier-cement-suno.mp4`

The synthesised voice in v1 did not sound like singing, so the user made the song on **Suno** from lyrics and a style prompt we wrote together. The hook comes first, and the line is always written joined, ทหารถือปืนแบกปูนไปโบกตึก. The picture is still 100 % code; only the soundtrack is AI. The clip is the first 62.94 s of the song, cut at bar 36 where its beat stops.

**Measuring the song** (`scripts/beat/analyse.py song.mp3`): 135.2 BPM, bar 1.775 s, first downbeat 0.82 s, B♭ minor. Suno did not follow the arrangement it was asked for: no drums under the hook, light drums from 11.5 s, a stop at bar 17, a single bar of drums and bass at bar 21, and the full drop (drums + sub bass) at **50.52 s, bar 29**. Word times come from Whisper (`large-v3-turbo`) word stamps on the Demucs vocal stem. English words come out clean. Thai comes out unusable, with or without a lyrics prompt. A prompt made English worse, so run without one. The Thai syllables come instead from vocal-envelope onsets. Every sung line has exactly 9 onsets, one per syllable, which also shows that the drop sings the line twice (51.0–53.7 s and 58.1–60.8 s).

| song bars | time | picture | song |
|---|---|---|---|
| 0–3 | 0–6.2 s | the soldier walks in with his gun and the ปูน sack (tracking), then a crane down onto the hosts | hook ×2, karaoke on the measured syllables |
| 4–6 | 6.2–11.5 s | Bam close-up, pointing at the viewer | "Can you say it three times fast?" |
| 7–15 | 11.5–27.4 s | two-shot, then a low angle; 8 gloss cards + *Puen ≠ Puun* → "Easy?" | light drums in on the cut; Soldier? ทหาร … Building? ตึก |
| 16–17 | 27.4–31.0 s | Nok close-up scratching his head, the skull pops on bar 17, the soldier behind swaps gun and sack | Suno's own stutter "E-e-e… B-b-b…", drums stop |
| 18–20 | 31.0–36.3 s | Bam close-up, snap push-in on "Go!" | "Say it three times fast… Go!" |
| 21–26 | 36.3–47.0 s | 1x march, 2x hosts, 3x the soldier starts plastering (one cut per chant) | the line ×3 |
| 27–28 | 47.0–50.5 s | crane up the scaffold, accelerating | "Three times fast!" build |
| 29–35 | 50.5–62.9 s | **DROP**: fast orbit, one plaster patch per beat, hosts dancing hands-up, wall done → salute, pull back; CTA "Your turn! Say it 3x fast" | the line, "Three times fast!", the line |

- `analyse_song.py vocals.wav` → `song_timing.json` (committed): vocal loudness per video frame + syllable onsets, so a rebuild needs no ML.
- `make_script.py` → `script.json`: the song's bar grid, subtitles with 9 measured syllable times each, cards from the word stamps, who sings when, 32 plaster strokes (beats 2/4 in bars 25–28, every beat in the drop), shots cut on bar lines.
- `index.html`: v1's scene; the mouths now follow the song's vocal loudness (3 snapped shapes) while that character's part is on, and the hosts' groove follows the song's drum bars.
- `audio.py`: cuts `song.mp3` (the user's Suno file) at 62.94 s with a 0.25 s fade.

```bash
python3 scripts/beat/analyse.py codefilm/films/soldier-cement-suno/song.mp3 -o out/suno/beat     # BPM, bars, stems
python3 codefilm/films/soldier-cement-suno/analyse_song.py out/suno/beat/stems/htdemucs/mix/vocals.wav
python3 codefilm/films/soldier-cement-suno/make_script.py && codefilm/build.sh soldier-cement-suno
```

## 4. Lessons

- **Check BPM by genre.** rea-video read 89 BPM; the drum stem gives 134.0 (89 × 1.5). Swung 2-step garage fools onset-based trackers into 2/3 tempo. `scripts/beat/analyse.py` now does this check with Demucs + beat_this.
- **beat_this beat times are quantised to 20 ms frames**: alternating 0.44/0.46 s intervals. Fit tempo from the mean interval (or a line fit), never the median, or 50 beats drift a whole bar. One stray half-bar downbeat also wrecks a naive downbeat line fit: take the bar phase as a circular mean.
- **Stems change the story.** rea-video said "music from 14 s"; on the stems, pads play from 0 s and the drums only from 22.4 s. Where the drums enter is the real structure of a beat-driven reel.
- **A voice from code is possible.** Formant synthesis plus tone contours gives a game-character "singing" voice that follows Thai tones and sits in the song's key. Thai speakers will hear the melody and rhythm more than the words; for real words, record a person and drop the WAV into the mix in place of `voice_bus()`.
- **Pixel font for Thai:** draw at low resolution with a normal Thai font, then threshold the alpha (lower threshold for Thai, about 85/255, or the vowel and tone marks break up) and upscale with nearest-neighbour.
- **Keep the orbit clear:** a camera orbiting one character passed through the hosts' bodies. Hide characters that are not in the shot, and move props out of the orbit path.
- `codefilm/setup.sh` skips `npm install` when Playwright is installed globally, so `node_modules/three` was missing and the page hung without an error. Run `npm install` in `codefilm/` (with `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1`).
- Frame-by-frame zoom (`rea-video tiles … --every 0.1`) is how to settle "AI or 3D": here textures stayed glued to rigid boxes. "Made with AI" can still be true for the assets or the code; record both.
- "Listening" = `stems/vocals.wav` + Whisper (`faster-whisper`, model `small`, fed a 16 kHz float array from ffmpeg because the bundled PyAV rejects file paths) + spectral-flux tempo. Good enough for words, tempo and SFX timing, not for naming a song.
- **AI song first, picture to the song.** Suno ignores arrangement tags (it added no drums under a hook marked "full beat from the first second"), so measure the song and re-plan the shots to it rather than the other way round. Whisper cannot read sung Thai, but envelope onsets count syllables reliably: 9 onsets per line marks where the line is sung.
- `cases/_template/` has no `rea-video/` folder, so `new-case.sh` could not write `summary.txt`; the script now creates it.
