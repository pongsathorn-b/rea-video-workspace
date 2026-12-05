# Say it bruv: "Thai is easy, innit?" (ยายกินลำไย น้ำลายยายไหลย้อย on UK garage)

Reference: <https://www.instagram.com/reel/DgFFrKfiKd7/> by Say it bruv, series "Languages on garage" (46.4 s, 720×1280, 30 fps).
Caption: *"Thai is easy, innit? 🇹🇭👵 … Dex said 'nam-yai-lai' 💀 Can you say it 3x fast?"* #ThaiIsEasy #LearnThai #LanguageChallenge #ukgarage
Remake: not made yet (see the recipe in section 2).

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

## 3. Remake recipe (code only, same visual language, new content)

- **New line, same format:** another Thai tongue-twister (e.g. ยักษ์ใหญ่ไล่ยักษ์เล็ก, or ระนองระยองยะลา) with a gloss card per word, the 3x challenge on a beat drop, a fail, a correction, a callback ending.
- **Picture:** three.js scene of box-built characters (heads, torsos, limbs as `BoxGeometry` with canvas-drawn shirt patterns), a mouth rectangle driven by the vocal envelope, head bob on the beat, a night market of box shophouses with canvas-drawn Thai signs. Shots = camera moves from `shots.json`.
- **Overlays:** HTML on top of the canvas, pixel font, 3-layer subtitles from one script file that also times the mouth flaps.
- **Audio:** UK garage beat synthesised in Python from section 2: 134 BPM, 64 % swing, kick on 1 and 3+, clap 2/4, sub bass G♭–A♭–B♭ loop, G♭maj7–A♭7–B♭m7 stabs; no drums for 12 bars, drop on bar 13, 1-bar stop, re-drop. The new tongue-twister should be pitched on the minor pentatonic like the original. The voice is the hard part: no AI generation allowed, so either the user records it, or the remake uses on-screen text + a beat-only rap rhythm (chopped synth "vocal" blips).

## 4. Lessons

- **Check BPM by genre.** rea-video read 89 BPM; the drum stem gives 134.0 (89 × 1.5). Swung 2-step garage fools onset-based trackers into 2/3 tempo. `scripts/beat/analyse.py` now does this check with Demucs + beat_this.
- **beat_this beat times are quantised to 20 ms frames**: alternating 0.44/0.46 s intervals. Fit tempo from the mean interval (or a line fit), never the median, or 50 beats drift a whole bar. One stray half-bar downbeat also wrecks a naive downbeat line fit: take the bar phase as a circular mean.
- **Stems change the story.** rea-video said "music from 14 s"; on the stems, pads play from 0 s and the drums only from 22.4 s. Where the drums enter is the real structure of a beat-driven reel.
- Frame-by-frame zoom (`rea-video tiles … --every 0.1`) is how to settle "AI or 3D": here textures stayed glued to rigid boxes. "Made with AI" can still be true for the assets or the code; record both.
- "Listening" = `stems/vocals.wav` + Whisper (`faster-whisper`, model `small`, fed a 16 kHz float array from ffmpeg because the bundled PyAV rejects file paths) + spectral-flux tempo. Good enough for words, tempo and SFX timing, not for naming a song.
- `cases/_template/` has no `rea-video/` folder, so `new-case.sh` could not write `summary.txt`; the script now creates it.
