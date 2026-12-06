# Suno setup for the channel (the user generates; Claude writes the prompts)

Suno has no official API: the user makes the song on suno.com and sends the file. Menu names change; these were checked in Dec 2026.

## One-time setup (user)
- Paid plan (Pro/Premier): commercial use, WAV downloads, stems (up to 12). Downloads are capped per month; stems of a song count as that song's download.
- Workspace **Gor Gai Garage** for every episode.
- Persona from the first song (soldier-cement-suno/song.mp3): `… (More Actions) → Create → Make Persona` (now under **Voices**), named `Gor Gai Garage`.
  A Persona gives resemblance, not an exact voice lock; a Style text that contradicts it (other genre, other singer) makes it drift.

## Every episode, Custom mode
| field | value |
|---|---|
| Persona / Voice | Gor Gai Garage |
| Style | the block below, unchanged |
| Exclude styles | `instrumental intro, long intro, ballad, slow, acoustic, rock, EDM big room, four-on-the-floor house` |
| Weirdness | ~30–40 % |
| Style Influence | ~70–80 % |
| Vocal | Male |
| Model | the same version every episode |

Style:
```
UK garage, 2-step, 135 BPM, B-flat minor, no intro, vocals start immediately on the first beat with the hook, swung shuffled hi-hats, skippy kick, deep sub bass, Thai phin lute riff, ranat xylophone fills, rooster crow sample chopped into the drop, playful London male rap, Thai-English bilingual, tongue-twister chant, catchy, call and response
```

## Lyrics template (Claude fills LINE, the word glosses, the verse, the fail)
The song must open on the hook (the user's rule: first second = the line). The DJ tag "Gor Gai on the decks!" goes on the drop, never before the hook.
The Thai line is ALWAYS written joined, no spaces (the user's rule), in lyrics, subtitles, cover and caption.
```
[Intro: vocals start immediately, hook, no instrumental]
LINE
LINE
Can you say it three times fast?

[Break, beat stops]
[Spoken]
Thai is easy, innit?

[Call and Response, light beat]
English1? thai1
English2? thai2
...
TRAP1... TRAP2... Easy?

[Build-Up, no drums]
Say it three times fast. Go!
LINE
LINE
LINE

[Drop]
(Gor Gai on the decks!)
[Verse, UK garage rap]
4 English lines telling the line's story, the last one: my tongue lost the fight

[Spoken, confused, stumbling]
the line with the trap words swapped...?

[Second Voice, laughing]
ไม่ใช่! LINE!

[Hook]
LINE
LINE
Your turn! Say it three times fast!
[End]
```
Suno often still adds a 4–8 s instrumental intro (bowl-flip: 7 s). Keep only takes whose first second is the line, or crop the
intro in Suno's song editor (check the menu: it moves) before downloading. Either way the film starts on the hook: `make_script.py`
sets `CLIP0` to the hook's first bar and `audio.py` cuts from there, so a video never opens on an intro.
Ask the user to press Create 4–6 times, keep the take where the Thai line is clearest (the trap words must sound different),
and send WAV + stems. Expect Suno to ignore some tags (case 003: no drums under the hook despite "full beat"): measure, don't assume.

## Hotter version (user asked for more energy, clam-bear)
Swap in the Style: `hard UK garage, 2-step, 137 BPM, …, high energy, hard-hitting punchy skippy kick, heavy wobbling sub bass, big festival drop, hype male MC rap with ad-libs and crowd shouts` (rest unchanged). Weirdness/Style Influence sliders were available on the free account (default 50 %).

## Cover of the soldier song (same sound, new line) — clam-bear
Remix across accounts is only possible for public songs, so upload the file instead: `+ Audio → Upload` (the native file dialog cannot be driven from the pane; serve the mp3 from a local CORS server on a free port, `fetch` it in the page, put it into the hidden `input[type=file]` with a `DataTransfer`, dispatch `change`). The user must accept Suno's upload terms (they state the file is theirs). Next time use `+ Audio → Browse` to pick the existing upload.
- Mode is **Cover**; Suno pre-fills the old lyrics, transcribed. `Clear lyrics` first, then paste the new ones (pasting without clearing prepends and keeps the old song after it).
- Cover follows the old melody, so the new line is sung to a tune built for a shorter one and the intro gets garbled (user: "ไม่รู้เรื่อง"). What worked: intro tag `[Intro: slow clear Thai chant, every syllable distinct, dry loud vocal, no effects, no rap yet]`, the hook twice before any English, "Can you say it three times fast?" moved after the break, and in Style `clear articulate Thai pronunciation, loud dry lead vocal upfront in the mix`.
- If still unclear, drop Cover and use the Persona `Gor Gai Garage` on the original (paid) account.

## Getting the MP3 to disk (the browser pane saves no downloads)
1. Song page → ⋯ → Download → click **MP3** (check the tick) → `Unlock & Download` (costs one of the plan's downloads; free plan had 7). If MP3 is not ticked first it downloads M4A and wastes one.
2. The page calls `GET /a/api/download/clip/<id>?format=mp3`: first `{status:"processing"}`, then `{download_url: <signed S3 link>}`. Hook `window.fetch` before clicking, read `download_url`, `fetch` it in the page and `POST` the blob to a throwaway local receiver (CORS, free port) that writes `takes/<name>.mp3`, or just `curl` the link. Stop the receiver after. `ffprobe` the file.
3. `cdn1.suno.ai/<id>.mp3` and `audio_url` return 403, and the API with cookies alone returns 401: do not bother.
4. Verify takes by metadata, not by title (all takes share the title): `metadata.prompt` length 0 means it was generated without lyrics.
