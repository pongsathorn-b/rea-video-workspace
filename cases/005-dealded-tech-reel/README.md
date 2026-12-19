# AI ง่ายนิดเดียว: "turn a plain shop photo into a cute 4-panel pin picture" (Shopee affiliate tutorial)

Reference: <https://www.instagram.com/reel/DhH6KqnSN2o/> by AI ง่ายนิดเดียว (@aiissoeasy95) (68.0 s, 720×1280, 30 fps). The caption says it's a tip for days you have no time to post a video: post a picture with the product pinned instead, which earns the same commission. #claude #fyp #chatgpt #ตัดต่อ #shopee
Remake: [`media/dealded-scan.mp4`](../../media/dealded-scan.mp4), **DealDed SCAN: 5 tech products checked before you pin them** (52.7 s, 1080×1920, 30 fps), made only from code (`codefilm/films/dealded-scan/`): SVG drawn by JavaScript, products drawn as vector paths, and a soundtrack synthesised in Python. No AI generation, no photos, no stock assets. The 5 products are real listings on [dealded.com](https://dealded.com), validated live: [`validation.md`](validation.md).

## 1. What rea-video says about the reference

```bash
scripts/new-case.sh dealded-tech-reel https://www.instagram.com/reel/DhH6KqnSN2o/
rea-video review out/005-dealded-tech-reel                 # Claude fills review_answers.json shot by shot
rea-video apply-review out/005-dealded-tech-reel --by claude
```

| | Result |
|---|---|
| Picture | **Live action 90 %** (a phone filming another phone / a laptop screen, a real finger tapping) + **two held stills 6 %** for the hook + text overlays. Before the review, the tools alone called 10 shots "AI video" (confidence 0.45). Looking at the frames shows real hand motion blur, stable legible UI text (Shopee, ChatGPT, a Thai prompt) and the creator's own IG profile on the laptop, so after review it is live action (0.71). The **AFTER image is AI**: ChatGPT makes it from the shop photo during the video ("Worked for 46s"). |
| Structure | 13 shots. ① 0–2 s **BEFORE**: the seller's plain product photo on white with dimension arrows, title "วิธีการสร้างรูปสินค้า / จากแบบนี้". ② 2–3.1 s **AFTER**: a 2×2 lifestyle grid of the same product with hand-written Thai callouts and arrows, "ให้กลายเป็นน่ารักแบบนี้". ③–⑤ 3–14 s pick a product in Shopee, save its photo, open the gallery. ⑥–⑧ 14–45 s ChatGPT: attach the photo, paste a Thai prompt (asks for a 4-panel UGC picture with minimal cute Thai text for affiliate posts), wait, save, "แล้วก็สามารถปักตะกร้าได้". ⑨–⑫ 45–60 s second example (socks) on the laptop. ⑬ 60–68 s CTA: "ในคอร์สสอนทำคลิปปักตะกร้า 299 … คอมเมนต์ว่าสนใจ". |
| Overlays | Big Thai title text, white with a thick black outline, at the top of the frame. A hard cut-in for every spoken phrase (11× hard in), with keywords recoloured. The "฿299" price is placed on the spoken word. On the picture itself: hand-written callouts + curved arrows + underline squiggles + hearts. |
| Camera | Hand-held phone in front of a laptop: slight sway, a few push-ins, no cuts inside the demo except where a step is skipped. |
| Audio | Male Thai **voice-over** throughout (83 % of the time) over a light stock bed at **132.5 BPM, F major** that only comes in between phrases. 5 SFX land on text pops. Transcript (faster-whisper large-v3): "วิธีการสร้างรูปสินค้าจากแบบนี้ ให้กลายเป็นน่ารักแบบนี้นะครับ / ผมเข้าไปเลือกสินค้าจากใน Shopee เสร็จแล้วผมก็กด Save รูป / … เข้าไปหน้าของ ChatGPT … ใส่คำสั่งนี้ … ออกแบบตัวหนังสือสไตล์มินิมอล / คำสั่งนี้ … เซฟจากในคอร์สเรียน 299". |
| Hook | **Before → after in 3 seconds** (ugly shop photo → cute 4-panel), before any explanation. The payoff (the picture) is shown first and the method second, and the method's key (the prompt) is held back for the paid course, which is the comment bait ("คอมเมนต์ว่าสนใจ"). |

Claude's review: [`rea-video/review_answers.json`](rea-video/review_answers.json) · summary: [`rea-video/summary.txt`](rea-video/summary.txt). The full report and the creator's frames stay local in `out/`.

### Creator's other styles

The profile (@aiissoeasy95) has several formats. Listing the profile from here returned **HTTP 429 (Instagram rate limit)**, and per the workspace rules it was not worked around. Send individual reel links and each becomes its own case.

## 2. The remake: "completely tech", same visual language, new content

What carries over: the **before → after hook in the first 2 bars**, the big white outlined Thai captions with yellow keywords and a hard pop-in, and the **4-panel pin picture with hand-written callouts, arrows, squiggles and hearts** as the payoff. One idea is carried further: the reference is about *making the picture*; the remake also does the step before it, *choosing the product* (does it pay, do many people already post it, does the link work), which is what [dealded.com](https://dealded.com) is for.

What changes: no phone, no laptop, no AI image. Everything is a code-drawn "scanner" UI on a dark tech grid, and the pin pictures are built by code from the product's real description.

| Time (bar = 1.818 s, 132 BPM) | What happens |
|---|---|
| 0–3.6 s (bars 0–1) | BEFORE: a plain white "shop photo" of the cable, "รูปสินค้าธรรมดาแบบนี้". RGB-split glitch + flash on bar 1 → AFTER: the 4-panel pin picture flies in, callouts pop on the beats, "กลายเป็นแบบนี้ ด้วยโค้ดล้วน". |
| 3.6–7.3 s (bars 2–3) | "วันนี้ไม่รู้จะปักอะไร?": radar sweep, counter 0 → **1,265** products on dealded.com. Bar 3: the funnel rows land on the beats: EXTRA COMM **832** → comm ≥ 10 % **350** → few creators / bestseller **179** → gadgets picked **5** (all live numbers). |
| 7.3–43.6 s (bars 4–23) | 5 products × 4 bars. Bar 1: the product is drawn behind a scan line (cyan wireframe below the line), name types in. Bar 2: price / commission / **baht per sale** count up, the site's badges pop on beats. Bar 3: 4-row validation checklist (listed · /go → Shopee 302 · sub_id matches shop+item · comm ≥ 10 %), then the **"ผ่าน ✓ ปักได้"** stamp. Bar 4: that product's pin picture flies in + its `dealded.com/go/<code>` link. |
| 43.6–47.3 s (bars 24–25) | Recap of the 5, "5/5 ผ่านหมด", total commission if each sells once: **฿514.27**. |
| 47.3–52.7 s (bars 26–28) | CTA: the DealDed capsule logo, "ป้ายยา จนกว่าจะแมส", **dealded.com**, "คัดของน่าปัก อัปเดตให้ทุกวัน". |

The 5 products (validated 2026-12-19, all PASS; details in [`validation.md`](validation.md)):

| # | Product | Price | Comm | ฿/sale | Badges |
|---|---|---|---|---|---|
| 1 | ANTIMONSTER LOOP mini 240W Type-C cable | ฿490 | 12 % | ฿58.80 | EXTRA COMM, คอมสูง |
| 2 | GOOJODOQ GFS007 handheld fan | ฿329 | 11 % | ฿36.19 | EXTRA COMM, คอมสูง, ขายดี |
| 3 | Simgot EG280 gaming IEM | ฿3,290 | 11 % | ฿361.90 | EXTRA COMM, คอมสูง, คนทำน้อย |
| 4 | GOOJODOQ 5000mAh mini power bank | ฿161 | 10 % | ฿16.10 | EXTRA COMM, คอมสูง, ขายดี |
| 5 | USB RGB monitor light bar | ฿344 | 12 % | ฿41.28 | EXTRA COMM, คอมสูง, คนทำน้อย |

| File | What it does |
|---|---|
| `scripts/dealded/validate.py` | Reads the live product list from dealded.com/products, follows each `/go/<code>` (no redirect), checks the 302 goes to `s.shopee.co.th/an_redir` with a `shopee.co.th/product/<shop>/<item>` origin and a matching `sub_id`, applies the site's badge rule, computes ฿/sale. Writes the film's `products.json` and `validation.md`. Exit 1 if any product fails. |
| `codefilm/films/dealded-scan/art.js` | The 5 products as parametric SVG (coiled cable that stretches, fan with spinning blades and a live LED level, IEMs with mirror / smoke faceplates, power bank with fold-out plug and LEDs, monitor with a hue-cycling RGB glow), each with colour variants for the "variants" panel. |
| `codefilm/films/dealded-scan/film.js` | Timeline on a 132 BPM bar grid, scenes, captions, the pin-picture builder (`poster()`), and `FILM.events()` for the sound cues. Only facts from each product's dealded.com description go on screen. |
| `codefilm/films/dealded-scan/audio.py` | 132 BPM F major I–vi–IV–V bed (pad, plucks, bass, 4-on-the-floor; drums drop on the AFTER), plus pop / tick / stamp / ding / whoosh / glitch / boom / counter roll / scan / typing on every cue. |

Re-validate and rebuild for new products: `python3 scripts/dealded/validate.py <5 codes> --json codefilm/films/dealded-scan/products.json --md cases/005-dealded-tech-reel/validation.md`, add 5 entries to `COPY` (and drawings to `ART` if the shapes are new), then `codefilm/build.sh dealded-scan`.

## 3. Lessons

- **rea-video's "AI video" on a phone-films-a-screen tutorial is wrong**: there are no duplicate frames, it's a soft re-encode, and screens give the "sharpness rhythm" its heuristic flags. Real fingers, stable UI text and the creator's own profile settle it as live action.
- The **AI part is the product of the tutorial, not its footage**: the AFTER picture is a ChatGPT image. A remake that bans AI images has to rebuild that output itself, here as code-drawn panels with callouts written from the product's real description.
- dealded.com's product list is in the Next.js RSC payload of `/products` (`{"products":[…]}`, 1,265 items with `commission_pct`, `is_extra_comm`, `tags`). The `/go/` links are 302s you can check without visiting Shopee. Shopee itself is not reachable from here, so stock and the live Shopee price are not checked.
- whisper `small` is useless on Thai voice-over; `large-v3` (int8, CPU) transcribes it well in a few minutes. If the model download fails on the HF xet host, set `HF_HUB_DISABLE_XET=1`. With the installed PyAV, pass a numpy array instead of a file path.
