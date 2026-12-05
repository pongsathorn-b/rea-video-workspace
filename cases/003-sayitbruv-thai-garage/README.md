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
| Picture | **3D render, 100 %** (all 7 shots; 0.85 after review, 0.52 from tools alone). Voxel / blocky low-poly characters (Crossy-Road-like): box heads and limbs that rotate rigidly at the joints, a flat pink rectangle for a mouth that flaps open and shut, flat colours, soft night light. Geometry never warps and the Thai stall signs (ก๋วยเตี๋ยว, ลำไย) stay crisp, so it is not AI video. Most likely a real-time engine (Three.js / Unity / Blender Eevee). |
| Cast | **Dex** (brown skin, pink beret, yellow shades, plaid shirt + gold chain, striped trousers) tries and fails; **friend** (pink shades, purple shirt with gold crosses, orange striped trousers) corrects him; tiny **grandma** (white bun, cane) next to a **longan stall** = the "yai" of the sentence. |
| Scene | One set: a Thai night street market, purple gradient sky, pixel clouds, blocky shophouses and towers with lit windows, grey plaza. |
| Structure | 7 shots. ① 0–14 s wide dolly-in, the line, "Thai is easy, innit?", then a **word-by-word gloss** (Grandma? *Yai* ยาย / Longan? *Lam-yai* ลำไย / Saliva? Flow? *Lai* ไหล / Drip? *Yoi* ย้อย / Innit?). ② 14–22 s beat drops on "Say it three times fast. Go!", line ×3. ③ 22–31 s low orbit, English rap verse ("Grandma on the step with a bag of fruit … tried it in Thai and my tongue said bye … Nah, I've got this. One more go!"). ④ 31–35 s line + translation, "Ngai mak, chai mai? (so easy, right?)". ⑤ 35–39 s close-up **fail**: "Yai… lam… nam-yai-lai?" + pink pixel skull. ⑥ 39–42 s friend: "Mai chai! (no!)" + clean line. ⑦ 42–46 s "Thai is easy, chai mai?" (loops to the start). |
| Overlays | Pixel font (Press-Start-2P-like) in dark translucent boxes, top third. Three layers: romanised line (gold), English meaning (gold, in brackets), Thai script (white). Gloss cards: small white English question + big gold romanised word + white Thai word. One sticker: pink pixel skull on the fail. |
| Camera | Virtual camera: wide establishing dolly-in, medium two-shot, low orbit around legs, push-in close-ups for the fail and the correction. Cuts follow the lines, not the beat. |
| Audio | **0–14 s: voice only** (spoken lesson + pops on the gloss cards). **14 s on: UK garage, 134 BPM** (I re-measured: the tool's 89 BPM is 2/3 of it, a misread of the 2-step swing), key F major (tool, to confirm). Vocals are **sung / rapped** and laid across cuts as one track; the caption says full tracks are on Spotify/SoundCloud, so the song is made first and the animation is cut to it. Human singer vs AI-generated song (Suno-style): **to confirm**, no evidence either way from the audio. ~10 pops/whooshes, 3 land on subtitle pops. Whisper transcript matches the subtitles. |
| Hook | The tongue-twister itself in big subtitles in the first second, before any context, then sarcasm ("Thai is easy, innit?"). The fail + skull is the joke and the comment bait ("Can you say it 3x fast?"); Thai viewers comment to correct, learners comment to try. |

Claude's shot-by-shot review: [`rea-video/review_answers.json`](rea-video/review_answers.json) · summary: [`rea-video/summary.txt`](rea-video/summary.txt). The full report (`out/003-sayitbruv-thai-garage/report.html`) stays local (creator's frames).

## 2. Remake recipe (code only, same visual language, new content)

- **New line, same format:** another Thai tongue-twister (e.g. ยักษ์ใหญ่ไล่ยักษ์เล็ก, or ระนองระยองยะลา) with a gloss card per word, the 3x challenge on a beat drop, a fail, a correction, a callback ending.
- **Picture:** three.js scene of box-built characters (heads, torsos, limbs as `BoxGeometry` with canvas-drawn shirt patterns), a mouth rectangle driven by the vocal envelope, head bob on the beat, a night market of box shophouses with canvas-drawn Thai signs. Shots = camera moves from `shots.json`.
- **Overlays:** HTML on top of the canvas, pixel font, 3-layer subtitles from one script file that also times the mouth flaps.
- **Audio:** UK garage beat synthesised in Python (2-step kick, swung hats, sub bass, chord stabs, 134 BPM). The voice is the hard part: no AI generation allowed, so either the user records it, or the remake uses on-screen text + a beat-only rap rhythm (chopped synth "vocal" blips).

## 3. Lessons

- **Check BPM by genre.** rea-video read 89 BPM; a spectral-flux autocorrelation on `stems/music.wav` gives 134 (89 × 1.5). Swung 2-step garage often fools beat trackers into a 2/3 tempo.
- "Listening" = `stems/vocals.wav` + Whisper (`faster-whisper`, model `small`, fed a 16 kHz float array from ffmpeg because the bundled PyAV rejects file paths) + spectral-flux tempo. Good enough for words, tempo and SFX timing, not for naming a song.
- `cases/_template/` has no `rea-video/` folder, so `new-case.sh` could not write `summary.txt`; the script now creates it.
