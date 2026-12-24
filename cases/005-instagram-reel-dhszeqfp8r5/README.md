# เลือกข้าง ep.1: "คืนน้ำท่วม" — a code remake of the Shopee-affiliate story reel

Reference: <https://www.instagram.com/reel/DhSZeqfP8r5/> (the `?evlk=` part of the shared link is a share token, not part of the reel).
The copy analysed here is the one the channel owner sent by Google Drive: **87.3 s, 720×1280 (9:16), 30 fps, H.264 1.21 Mbps + AAC 66 kbps**.
Creator not identified from the file (Instagram is unreachable from this sandbox, see *How this case was unblocked*).
Remake: [`media/story-choice-ep01-blackout.mp4`](../../media/story-choice-ep01-blackout.mp4) — **48 s, 1080×1920, 30 fps, 23 cuts**, drawn and scored entirely by code
(`codefilm/films/story-choice/`), with new characters and a new crisis. **Only the animated act is remade** (no handheld proof, no posting tutorial),
and the two products are real items from **dealded.com**. No frame, image, voice or bar of music from the reference is used.

There is an earlier 32 s take, kept for comparison: [`media/story-choice-pilot-night-flood.mp4`](../../media/story-choice-pilot-night-flood.mp4)
(JMAX speaker vs TinyLion RC car, the products the reference itself used; episode file `episodes/ep00-pilot-night-flood.json`).
Same engine, shorter arc — the current ep.1 replaces the borrowed products with real dealded ones and adds the two "how it would work" beats.

## 0. What the reel actually is

Not a story clip: a **three-part meta reel that teaches the story-clip format while showing one**, made by a Shopee affiliate creator.
The three acts are three different "cameras":

| act | time | what it is | where it comes from |
|---|---|---|---|
| ① the proof | 0–11.33 s | handheld phone over a shop floor: the affiliate product list, then a laptop with a ChatGPT prompt | real footage, one room, one hand |
| ② the story | 11.33–70.37 s | the product-film itself: rain, a brother and sister on the phone, zombies | AI-generated 2D illustration/video (labelled "ภาพจำลอง" on screen) |
| ③ the how-to | 70.37–87.33 s | screen recording of the phone: caption, product tags, "AI content" toggle, post | screen capture |

The file the owner sent is named **"อีกหนึ่ง การทำคลิปสไตล์เรื่องเล่าให้คนมีส่วนร่วม ความยาวไม่ต้องยาวมากครับประมาณ 1 นาทีพอ 45 วิ ก.mp4"** —
"another one: making story-style clips that get people to take part; it does not have to be long, about a minute, 45 s is enough".

## 1. What rea-video says about the reference

`rea-video decompose` could not be run here (it needs to download models, and this sandbox can only reach github / npm / pypi).
The measurements below come from ffmpeg + the beat/signal scripts instead; the `rea-video/` folder is therefore empty for this case.

| | Result (measured) |
|---|---|
| Picture | **①** live action, handheld, phone and laptop in one room, natural light, shallow focus. **②** 2D illustration with painted lighting: night rain, wet asphalt, sodium and neon light, Thai shop signs, an elevated track. Cuts are hard, inside the act only. **③** phone screen recording, UI legible, thumb visible. The story act carries a "ภาพจำลอง" (simulated image) chip and the posting screen has the platform's **"เนื้อหาสร้างโดย AI"** switch turned on — the creator says it is AI-generated, and the frames agree (no two consecutive shots share a lens; hands and rain are re-invented every shot; frame-to-frame motion inside a shot is continuous, mean \|Δ\| 4.74/255, while the handheld act is 6.20/255). |
| Structure | 3 acts, ~50 cuts inside act ② (scene score > 0.13) for 59 s of picture: a new shot every **1.2 s** on average. Act ② is itself three movements: 11.3–33 s the call and the first scare, 33–54 s the chase and the failed escape, 54–70 s the choice and the product reveal. |
| Overlays | White bold Thai subtitles low in the frame, black outline, no box, one line at a time, each line = one spoken beat. In act ② the subtitles are **dialogue** (two characters), which is what makes it read as a drama rather than a voice-over ad. Act ③ uses the same subtitle style for instructions ("ก็อปปี้ลิงก์เนื้อหาแบบนี้", "ใส่แคปชั่นในโพสต์นี้"). Product cards appear only in the last movement: **A ลำโพง JMAX JM-4PRO ฿769 / B รถบังคับ TinyLion ฿342**, with a "คอมเมนต์ A หรือ B เลย!" line. |
| Camera | Act ①: handheld, breathing, slight drift. Act ②: virtual camera, locked-off wide, then push-ins on faces, one low angle, no handheld shake. Act ③: static screen capture. The three "camera languages" are what tells the viewer which act they are in without a single label. |
| Audio | Act ①: room tone, quiet (−30 dBFS). Act ②: loud (−20 dBFS), rain as a continuous bed, a music pad, and **speech on top** — pitch tracking (pyin) finds 250–280 Hz voiced runs with σ 34–55 Hz over 50–60 % of frames, i.e. one narrator of that register reading both parts of the dialogue (no Thai ASR offline here, so the words are transcribed from the on-screen subtitles, not from the audio). Act ③: back to room tone and a tap or two. Loudness overall −17.0 dBFS RMS, peak −1.8 dBFS. No tempo the cuts follow: librosa reads 99 BPM with weak evidence (145 beats in 87 s), the picture follows the dialogue, not a grid. |
| Hook | Two hooks stacked: **money + behind-the-scenes** ("อีกหนึ่งรีวิวที่ผมทำค่าคอมมิชชั่น", showing the dashboard), then, 11 s in, the first line of the drama — *"พี่! มันล้อมผมหมดแล้ว!"* ("Sis, they've surrounded me!"). The viewer who came for the trick stays for the story. |
| Bait | The A/B choice: two real products, real prices, both plausible, and a question the viewer can answer with one letter. Thai viewers answer to argue, affiliates answer to bookmark. |

## 2. Why the format works (the five rules to copy)

1. **One format, any product.** The story is a *shape* (two people + one phone line + a crisis + a gadget that can reach across the gap), and the product is a slot in it. Swap the product and the same script skeleton still runs — which is exactly what "เปลี่ยนสินค้าไปเรื่อยๆ" needs.
2. **The product is a tool in the plot, never the subject.** A (speaker, waterproof, plays sound) and B (RC car, carries things) are two *different ways to reach the sister*. The audience argues about physics, not about advertising.
3. **Both answers must be defensible.** If one option is obviously right the comments die. The products are priced ฿769 vs ฿342, so "expensive but waterproof" and "cheap but slow" both have an argument.
4. **Ask in the last 3 seconds, with cards, and nothing after it.** The question is the outro: no "follow for more" over the top, the card *is* the follow prompt.
5. **Meta sells the series.** Showing the workshop (products, prompt, posting screen) is what makes a stranger follow the account instead of just liking the clip: they follow for the recipe, not the episode.

## 3. The remake

`codefilm/films/story-choice/` — a small **series engine**, not a one-off film:
`episodes/ep01-blackout.json` holds the cast, the shot list, the dialogue and the two products; `render.mjs` turns that into SVG frames
(rasterised with resvg, so no browser is needed) and `audio.py` synthesises the whole track from the same cue list.

| File | What it does |
|---|---|
| `episodes/ep01-blackout.json` | **the episode**: 23 shots with kind (`black` / `wide` / `face` / `detail` / `insert` / `cards` / `use` / `split` / `endcard`), camera push, speaker, subtitle line, and the two products |
| `render.mjs` | rain, wet street, neon, elevated track, rim-lit silhouettes, subtitle bar, A/B cards, the "how each one would work" panel, end card → PNG per frame → ffmpeg |
| `audio.py` | rain bed, heartbeat 66→106 BPM, minor pad, thunder, whooshes on cuts, riser + impact on the reveal, low-battery beeps; −14 LUFS |
| `grain.png` | one 128×128 dither tile (unused now that the glows were rebuilt — see lessons) |

The two products, taken from [dealded.com](https://dealded.com) with their own claims and prices:

| | product | price | the claim used in the plot | what it does in the story |
|---|---|---|---|---|
| **A** | ไฟประดับ LED 10 ม. (8 modes, many colours) | ฿59 | bulbs sealed with hot glue, rain-proof, outdoor use | tie the end to the air vent and lower it: the string becomes the light that shows her the way out |
| **B** | BOOMJOY bathroom cleaning brush, 58 cm handle | ฿388 | handle extends, head tilts | push the shaft through the window grille and shove the stuck door latch from outside |

Both solve the same crisis in a **different physics** (light vs reach), at prices 7× apart, and neither sounds like rescue equipment — which is exactly the argument the comments are for.

Remake vs reference, on purpose:

| | reference | remake |
|---|---|---|
| acts | 3 (proof → story → how-to) | **1 — the animated act only**, as asked |
| cast | AI-illustrated anime faces, zombies | rim-lit silhouettes, a flood and a blackout (no monsters: same pressure, everyday danger) |
| products | JMAX speaker vs TinyLion RC car | LED string ฿59 vs long-handled brush ฿388, both from dealded.com |
| where the product sits | hero shots | inside the plot: A is the light line, B is the reaching arm |
| length | 87 s (59 s of story) | 48 s of story, 23 shots |
| cutting | ~1.2 s per shot in the drama | ~2.1 s per shot (was 3.4 s in the first pass) |
| making | AI images/video + CapCut | code only, every pixel a shape, every sound a waveform |

## 4. Lessons

- **The three-camera structure is the trick, not the animation.** Proof → drama → workshop. Any one of them alone is a weaker clip.
- **Take the product list, not the product fantasy.** dealded.com lists what actually sells (beauty, household, cheap gadgets), so the crisis has to be written *after* the products, not before: pick the two items first, then invent a night where those two are the only things in the car. Writing the story first and hunting for products second always ends with a product that does not fit.
- **Silhouettes beat bad faces.** The first pass drew faces in SVG; at 1080 px they looked like dolls and killed the tension. Removing the face (rim light + phone glow only) made it read as a thriller and is honest about being code.
- **Write the A/B into the crisis, not after it.** The remake's dialogue is built so that "which gadget?" is the plot's question at 0:18, not an ad break.
- **Technical: resvg banded large radial gradients into visible rings, and stacked low-opacity ellipses came out far brighter than asked (resvg rounds each opacity up).** One gradient with 24 stops on a true quadratic ramp fixed both. Worth knowing for every future code film.
- **Instagram is unreachable from this sandbox** (TLS egress refused for curl, yt-dlp and the oEmbed endpoint alike; the shortcode is not indexed anywhere). The case only started when the owner sent the file — Google Drive worked, but the Drive→workspace download failed on a Thai filename and succeeded after copying the file to an ASCII name. Ask for the MP4 first next time.
