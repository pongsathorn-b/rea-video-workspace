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
| Exclude styles | `ballad, slow, acoustic, rock, EDM big room, four-on-the-floor house` |
| Weirdness | ~30–40 % |
| Style Influence | ~70–80 % |
| Vocal | Male |
| Model | the same version every episode |

Style:
```
UK garage, 2-step, 135 BPM, B-flat minor, starts immediately with the vocal hook, swung shuffled hi-hats, skippy kick, deep sub bass, Thai phin lute riff, ranat xylophone fills, rooster crow sample chopped into the drop, playful London male rap, Thai-English bilingual, tongue-twister chant, catchy, call and response
```

## Lyrics template (Claude fills LINE, the word glosses, the verse, the fail)
The song must open on the hook (the user's rule: first second = the line). The DJ tag "Gor Gai on the decks!" goes on the drop, never before the hook.
The Thai line is ALWAYS written joined, no spaces (the user's rule), in lyrics, subtitles, cover and caption.
```
[Hook, full beat from the first second]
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
Ask the user to press Create 4–6 times, keep the take where the Thai line is clearest (the trap words must sound different),
and send WAV + stems. Expect Suno to ignore some tags (case 003: no drums under the hook despite "full beat"): measure, don't assume.
