# MicRubik: "100,000 baht in one month" from a faceless English NFL Shorts channel

Reference: https://www.instagram.com/p/Dfrz6jHg_1U/ by MicRubik - กูรูปั้นช่อง YT Shorts (@micrubik) (63 s, 1080×1920, 30 fps, posted 13 Nov 2026).
The channel it is about: **True. ([@true.touchdown](https://www.youtube.com/@true.touchdown))**, an English NFL story-Shorts channel started 1 Nov 2025. Research: [`channel/true-touchdown-shorts.md`](channel/true-touchdown-shorts.md).
Remake: [`media/heidi-minute.mp4`](../../media/heidi-minute.mp4) (30 s, 1080×1920), made only from code (`codefilm/films/heidi-minute/`).

## 0. Which channel, and what it actually posts

- The reel is MicRubik's own success story plus an ad for his course. His main channel is the Thai sports-facts channel `youtube.com/@micrubik` (Shorts with 6M+ views).
  The new channel he shows in YouTube Studio is **"True."**: day 0 = 1 Nov 2025, 1 subscriber, first Short *"This Is Why You Should Never Dance On Another Team's Logo"*.
  It is found on YouTube by that title as the oldest Short of channel `UCBl45PhF0NSz1n8UeRsD9Pw` (127 Shorts, ~32.7K subscribers in Dec 2026).
- **The footage is NFL TV broadcast footage, not Wikimedia / "open wiki" clips.** The sample Short in the reel (shots 4–5) shows a network scorebug
  (`JAX 0 · CAR 0 · 1ST 9:26`) and pro multi-camera game coverage. That is re-used copyrighted footage: it is monetized today, but it carries Content ID claim / "reused content" risk.
  Free footage (Wikimedia Commons, public-domain archive film) works with the same format but has much less NFL game action. That is why this remake draws everything in code.
- Format (from the sample, the Studio screenshots and the titles): **~35 s Short** (the retention graph x-axis ends at 0:35). Full-bleed broadcast clip, **AI voice-over in English**,
  **white word-by-word captions in the middle**, one story per Short, built on a title that is a question or a curiosity gap.
- The course syllabus at the end of the reel is the whole method: create the channel → find ideas → write the script → **AI voice-over** → edit.

### Title patterns that won (views from the Shorts page and the reel)

| Pattern | Examples (views) |
|---|---|
| "X got banned for the stupidest reason" | NFL cleat banned (5.4M; re-made 5×: 895.8K, 128K, …) |
| Dare / "would you" question | Would you dare invite an NFL cheerleader to prom (904K) |
| Tragic or emotional story | Kyren Lacy Tragic Story (702K), mocked for being short… (491K) |
| "Is this the dumbest rule…?" / outrage | Is this the dumbest NFL rule ever? (2.1M) |
| Hidden money / numbers | This Catch Made Him Enough Money To Buy A House (785K) |
| Celebration gone wrong | This Celebration Almost Ruined His Teammate's First Career Touchdown (1.6M) |

**Re-upload the winner.** "This NFL cleat got banned for the stupidest reason" exists in at least five versions. The channel recycles a topic that worked with a new clip and voice.
Growth (Studio screenshots in the reel): day 6 one Short 443,929 views in 12 h → day 7 1M views → day 10 9.04M views / 48 h → day 16 ฿12,498 per day, +9.9K subs → day 25 ฿32,996.97 in one day → month 1: 52.7M views, +17.4K subs, ฿198,000.52.

## 1. What rea-video says about the reference

```bash
rea-video decompose refs/005-micrubik-free-clips/ref.mp4 -o out/005-micrubik-free-clips --lang en
rea-video review out/005-micrubik-free-clips   # Claude filled review_answers.json shot by shot (24/24)
rea-video apply-review out/005-micrubik-free-clips --by claude
```

| | Result |
|---|---|
| Picture | Mixed: live-action talking head 38 % (A-roll on grey seamless), 2D cartoon course ad 22 %, screenshots / phone photos of Studio with Ken Burns 22 %, NFL broadcast + meme clips 7 %, screen recording 6 %. No AI video (rea-video's first "AI" calls were corrected by review: clean phone footage). |
| Structure | 63 s = hook (0–2.5) → proof he already runs a big channel (2.5–4) → day 0 (4–9) → struggle (9–12.6) → day 6, 7, 10 breakouts (12.6–29) → YPP and money (29–49) → course ad (49–63). A cut every 1.5–3.5 s. |
| Overlays | Thai captions, one phrase at a time, white with black outline, key word red. Every proof screenshot sits over a blurred copy of itself with a slow push-in and an animated **red arrow** on the number. Meme cut-ins (money-shower cartoon, screaming reaction). |
| Camera | Locked-off A-roll; handheld phone shots of the laptop and monitor. |
| Audio | His own Thai voice, no music bed; 21 whoosh/pop SFX on captions and arrows. |
| Hook | "จะหาเงิน 100,000 ในแค่ 1 เดือน": money + time promise, then real Studio numbers as proof. The comments are almost all "สนใจ" (lead capture for the course). |

Claude's review: [`rea-video/review_answers.json`](rea-video/review_answers.json) · summary: [`rea-video/summary.txt`](rea-video/summary.txt)

## 2. The remake: one True.-style story Short

**"A kids' movie made millions miss the craziest minute in NFL history"**: the 1968 "Heidi Game". The Jets led the Raiders 32–29 with 65 seconds left, then NBC cut to the movie *Heidi*.
The Raiders scored two touchdowns in nine seconds and won 43–32, the NBC switchboard crashed under the calls, and games have been shown to the end ever since.
It uses the same formula as the winning titles (curiosity gap + "you never saw it" + a rule that changed). The content is new, and no topic is copied from True.

| File | What it does |
|---|---|
| `script.json` | 7 narration lines (hook question → setup → twist → payoff → consequence → why it matters), title, voice settings |
| `make_voice.py` | Piper TTS (open-source, local; voice `en_US-ryan-high`, length 0.86 = fast "Shorts" pace) → `out/voice.wav` + `voice_timing.json` (line and estimated word times) |
| `build_timeline.py` | Shot per narration line, captions in 1–3 word chunks ("32 to 29" kept together), cues on words: static on "cut", "Heidi", touchdowns on "touchdowns"/"won", crash on "crashed", whistle on "second" |
| `index.html` | 6 code-drawn scenes in SVG: 1968 living-room TV (game → static → mountains), retro scoreboard with date and red 1:05 clock, *Heidi* title on the TV, pull-back to a night neighbourhood of TVs, top-down telestrator (pass TD, kickoff fumble TD, "9 SEC" timer), NBC switchboard lamps → sparks, final whistle "PLAYED TO 0:00". True.-style captions: Kanit SemiBold 86–100 px, white, 18 px black outline, numbers and key words yellow, pop-in. |
| `audio.py` | Voice + synthesised A-minor 96 BPM bed (sub pulse, pad, ticks), ducked under the voice and gated out at "Heidi" and the crash; SFX: TV static, whooshes on cuts, crowd roars, phone bell, crash + sparks, booms, referee whistle. −13.7 LUFS. |

```bash
cd codefilm/films/heidi-minute
python3 make_voice.py /path/to/en_US-ryan-high.onnx   # voice from huggingface.co/rhasspy/piper-voices (pip install piper-tts)
python3 build_timeline.py && python3 audio.py
cd ../.. && node engine/render.mjs films/heidi-minute --workers 4 --audio films/heidi-minute/out/audio.wav --out ../media/heidi-minute.mp4
```

### Version 2 (real free footage + Shorts-safe layout)

- **Footage**: free-licensed media from Wikimedia Commons, listed with licence and author in `media.json`; `prep_media.py` turns files in `out/raw/` into 30 fps frames
  (clip in a tall 9:16 box over a blurred copy of itself) and writes `credits.txt` for the description. `seek()` waits for the frame images before the screenshot.
  Used now: *Devin Singletary touchdown* (Ryan Dickey, CC BY 2.0, fan footage at Soldier Field) for the hook, both touchdowns and the ending, plus its crowd sound.
  It is illustrative B-roll (a modern game, not the 1968 one), the same way True. uses clips. Scenes with no free footage stay code-drawn (scoreboard, *Heidi* TV, switchboard).
- **Also cleared but not downloaded** (Wikimedia answered 429 to this server's shared IP): DeAndre Hopkins TD (CC BY-SA 2.0), UVA football 1950s 8 mm (public domain),
  Bell System switchboard (no known restrictions), Joe Namath 1960s (State Archives of Florida), LBJ family watching TV (public domain). Put any of them in `out/raw/`,
  run `python3 prep_media.py` and re-render: the film uses them automatically (Namath behind the scoreboard, the family for "millions of fans", the switchboard photo, the 1950s film at the end).
- **Layout**: subtitles in the centre (y 990, max 720 px wide, centred at x 490), every key element inside the Shorts safe area x 60–900, y 170–1420.
  Check any frame with `python3 scripts/shorts/safe_zone.py sheet.jpg frame1.png ...` (draws the app's top bar, right action column and bottom title area).
- Credits for the description: see `codefilm/films/heidi-minute/credits.txt` (CC BY / BY-SA need the author and licence in the description).

Upload text (English): title `A kids' movie made millions miss the craziest minute in NFL history #shorts`; description: `Nov 17, 1968: Jets 32, Raiders 29, 65 seconds left, and NBC cut to "Heidi". #nfl #football #history #shorts` + the lines of `credits.txt`.

## 3. Lessons

- **"Open wiki clips" is not what this channel uses**: it is broadcast footage. If you use free clips (Wikimedia Commons, public-domain archive film), check each file's licence page. CC BY needs credit in the description, and "NoDerivs" clips cannot be cut. Code-drawn scenes (this remake) have no claim risk at all.
- The money in this niche comes from **US audience RPM + story titles**, not editing. The script carries the Short: question hook in the first 3 s, one twist, one number per sentence, an ending that explains "why it matters".
- **Recycle what wins**: the channel's 5.4M Short is a re-make of a topic that had already worked. Keep a list of winners and re-tell them with new visuals.
- MicRubik's own reel uses a different, also reusable format: proof-of-results story (Studio screenshots + red arrows + day counter captions) → cartoon CTA for a product. The comments turn into leads ("สนใจ").
- Downloading: Instagram worked once and was then rate-limited (we used the URLs from the first metadata call). YouTube blocked the channel's videos with a bot check, so the analysis of True. comes from the reel's sample, Studio screenshots and the public Shorts page (titles + views).
