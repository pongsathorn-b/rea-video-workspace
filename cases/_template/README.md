# <title>

Reference: <url> by <creator> (<duration>, <resolution>, <fps>).
Remake: [`media/<film>.mp4`](../../media/<film>.mp4), made only from code (`codefilm/films/<film>/`).

## 1. What rea-video says about the reference

```bash
rea-video decompose refs/<id>/ref.mp4 -o out/<id> --lang en
rea-video review out/<id>                 # Claude fills out/<id>/review_answers.json shot by shot
rea-video apply-review out/<id> --by claude
```

| | Result |
|---|---|
| Picture | how each shot was made (live action / AI / 3D / 2D / code render …) and how sure |
| Structure | shots or rounds, timing, what changes |
| Overlays | text, counters, subtitles, stickers |
| Camera | |
| Audio | voice, music (BPM, key), sound effects and what they land on |
| Hook | why people keep watching |

Claude's review: [`rea-video/review_answers.json`](rea-video/review_answers.json) · summary: [`rea-video/summary.txt`](rea-video/summary.txt)

## 2. The remake

| File | What it does |
|---|---|

## 3. Lessons
