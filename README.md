# rea-video-workspace: แกะคลิป แล้วทำตามด้วยโค้ด

รีโปนี้ใช้แกะวิดีโอต้นแบบด้วย [rea-video](https://github.com/JuneYaooo/rea-video) ว่าแต่ละคลิปทำมาด้วยอะไร (ถ่ายจริง / AI / 3D / 2D / โค้ด) แล้วทำคลิปสไตล์เดียวกันขึ้นมาใหม่ด้วย **โค้ดล้วน** ไม่ใช้ AI สร้างภาพ วิดีโอต้นแบบ 1 คลิปนับเป็น 1 **เคส** อยู่ในโฟลเดอร์ `cases/`

## เคสทั้งหมด

<!-- cases:start -->
| # | Reference | How it was made (rea-video + Claude review) | Remake from code | Status |
|---|---|---|---|---|
| [001](cases/001-kreycin-claude-animation/README.md) | **Kreycin: a rainy cozy animated short made 100% with Claude**<br>[YouTube](https://youtu.be/_g7sFMynQ3E) · Kreycin · 16:9<br>[rea-video reverse check of the remake](cases/001-kreycin-claude-animation/remake-check/README.md) | Code-only 2D flat-vector animation (Claude writing SVG/HTML, rendered to video) | [ร้านริมซอย (52 s, 1920×1080)](media/rain-noodle.mp4) · [code](codefilm/films/rain-noodle) | done |
| [002](cases/002-infinite-slice-coconut/README.md) | **Infinite slice: a coconut cut 10 → 1,000 times, CUTS/CUBES counters**<br>[TikTok](https://vt.tiktok.com/ZSsnRJFVR/) · @infiniteslice2 · 9:16 | 3D render (100 %), counters composited, stock-style music bed 148 BPM A minor | [Carrot: infinite slice (62 s, 1080×1920, three.js)](media/carrot-slice.mp4) · [code](codefilm/films/carrot-slice) | done |
| [003](cases/003-sayitbruv-thai-garage/README.md) | **Say it bruv: Thai tongue-twister 'ยายกินลำไย น้ำลายยายไหลย้อย' over UK garage, blocky 3D characters**<br>[Instagram](https://www.instagram.com/reel/DgFFrKfiKd7/) · Say it bruv (@sayitbruv) · 9:16 | 3D engine render (100 %), made with AI help (AI 3D assets / AI-written scene code); pixel-font bilingual subtitles; UK 2-step garage song 134 BPM B♭ minor, drums held back to 22.4 s | [ทหารถือปืนแบกปูนไปโบกตึก v2 (62.9 s, 1080×1920, voxel three.js timed to the user's Suno song)](media/soldier-cement-suno.mp4) · [code](codefilm/films/soldier-cement-suno) | done |
| [004](cases/004-infinite-slice-side-cut/README.md) | **The Earth in 19.8 Million Pieces**<br>[YouTube Shorts](https://youtube.com/shorts/9uZX8Shj3pk) · Created Randomly (@createdrandomly) · 1080x1920, 70 s |  | — | waiting for video (download blocked: YouTube 403) |
| [005](cases/005-instagram-reel-dhszeqfp8r5/README.md) | **เลือกข้าง ep.1: Shopee-affiliate story reel (rain, flood, A/B product choice) — remade as a code series**<br>[Instagram](https://www.instagram.com/reel/DhSZeqfP8r5/) · Shopee affiliate creator (unidentified; file supplied by the channel) · 9:16 · 720x1280 · 87.3 s · 30 fps | 3 acts, 3 cameras: live-action proof (affiliate list + a ChatGPT prompt), an AI-generated illustrated story (labelled ภาพจำลอง), then a phone screen recording of the posting flow. Story act: ~50 cuts in 59 s, one female narrator over rain + pad, dialogue subtitles, A/B product cards with prices as the comment bait. Remake keeps only the animated act and swaps the products for two from dealded.com (LED string ฿59 vs long-handled brush ฿388), both code-drawn | [เลือกข้าง ep.1 ไฟดับ (48 s, 23 ช็อต, 1080×1920, animation ท่อนเดียว, เงาดำ+แสงนีออน+ฟ้าแลบจากโค้ด, สินค้าจาก dealded.com)](media/story-choice-ep01-blackout.mp4) · [code](codefilm/films/story-choice) | done |
<!-- cases:end -->

## โครงสร้างรีโป

```
cases/                     หนึ่งโฟลเดอร์ต่อหนึ่งคลิปต้นแบบ: NNN-<ชื่อสั้น>/
  NNN-slug/
    case.json              ข้อมูลเคส (ลิงก์ต้นแบบ, ผลวิเคราะห์, หนังที่ทำตาม) -> ใช้สร้างตารางด้านบน
    README.md              บทวิเคราะห์ + วิธีทำตาม + บทเรียน
    rea-video/             คำตอบรีวิวทีละช็อตของ Claude + สรุปจาก rea-video (ข้อความล้วน ไม่มีภาพของเจ้าของคลิป)
  _template/               ต้นแบบของเคสใหม่
codefilm/                  เครื่องมือทำหนังจากโค้ด
  engine/                  ตัวเรนเดอร์ (Chromium headless -> ffmpeg) + ตัวช่วย
  films/<film>/            โค้ดของหนังแต่ละเรื่อง (2D SVG หรือ 3D three.js) + audio.py
  films/infinite-slice/    เครื่องผลิตคลิปรายวัน: หั่นวัตถุใดก็ได้เป็นลูกเต๋าหลายรอบ (rounds/daily.json = 62 วิ, test.json = 8 วิ)
  films/slice-lab/         ม้านั่งทดสอบรอบเดียว (วัสดุ/เสียงใหม่ลองที่นี่ก่อน)
  objects/                 วัตถุทั้งหมด (objects.js: รูปทรง SDF + สีผิว/เนื้อ) และเสียงตามวัสดุ (sounds.py)
daily/                     คลิปรายวัน: catalogue.json (วัตถุที่อนุมัติ), config.json, episodes.json (สมุดบัญชีทุกตอน), REPORT.md
media/<film>.mp4           หนังที่เรนเดอร์เสร็จแล้ว
scripts/
  new-case.sh              เปิดเคสใหม่: ดาวน์โหลดคลิป + rea-video decompose
  build-index.py           สร้างตาราง "เคสทั้งหมด" ใหม่จาก cases/*/case.json
  beat/analyse.py          แกะบีตและเสียง: แยกกลอง/เบส/ร้อง/อื่นๆ (Demucs), หาจังหวะและห้อง (beat_this), แพตเทิร์นกลอง, สวิง, เบส, คีย์, ร้องตรงจังหวะไหม (ติดตั้ง: beat/setup.sh)
  daily/                   pick / score / build-episode / qa / metadata / thumb (ดูหัวข้อ "คลิปรายวัน")
.github/workflows/daily.yml  ทุกวันอาทิตย์: วางแผน 7 วัน -> เรนเดอร์ -> Release -> รอคนกดอนุมัติ
.claude/skills/codefilm/   skill ให้ Claude ทำหนังจากโค้ด
.claude/skills/film-secrets/  skill ทำคลิปความลับในหนัง (ไทย 9:16)
refs/  out/                (ไม่เข้า git) คลิปต้นแบบที่ดาวน์โหลด และผลงานดิบของ rea-video แยกโฟลเดอร์ตามเคส
```

## เพิ่มเคสใหม่

```bash
bash codefilm/setup.sh                                    # ครั้งแรกครั้งเดียว: Playwright, numpy/scipy, rea-video
scripts/new-case.sh <ชื่อสั้น> <ลิงก์คลิป>                  # เช่น scripts/new-case.sh infinite-slice-coconut https://vt.tiktok.com/ZSsnRJFVR/
```

จากนั้นใน Claude Code สั่งได้เลย เช่น *"rea เคส 003 แล้วทำแบบนี้แต่เป็น …"* Claude จะทำตาม [`CLAUDE.md`](CLAUDE.md):
รีวิวทีละช็อต → เขียน `cases/NNN/README.md` → ทำหนังใน `codefilm/films/` → เรนเดอร์ไปที่ `media/` → อัปเดตตาราง

## คลิปความลับในหนัง (film-secrets)

คลิปอธิบายภาษาไทย 9:16 ยาวราว 80 วินาที: หยิบรายละเอียดที่ซ่อนในหนังมา 1 อย่าง แล้วพาไปเจอความรู้จริง

| คลิป | ความลับ → ความรู้ |
|---|---|
| [เลข 2.0024 ของ Doom](media/doom-g-factor.mp4) · [code](codefilm/films/doom-g-factor) | เลขบนกระดาน → ค่า g ของอิเล็กตรอน |
| [รหัสลับบนเสื้อของ Doom](media/doom-runes.mp4) · [code](codefilm/films/doom-runes) | อักษรรูนบนเสื้อ → วิชาถอดรหัส |

**หลักการทำงาน**

1. **หาเรื่อง:** ต้องมีหลักฐานจริง และต่อยอดเป็นความรู้ได้
2. **ตรวจก่อนเขียนบท:** ทุกข้อความมีแหล่งอ้างอิง อันไหนผิดหรือเก่าแล้วไม่ใส่
3. **แยกให้ชัดบนจอ:** อะไรคือข้อเท็จจริง อะไรคือแฟนตีความ
4. **ดูของจริงก่อนวาด:** วาดใหม่ด้วยโค้ดทั้งหมด ไม่ใช้ภาพ AI ไม่เก็บภาพคนอื่นไว้ใน repo
5. **เสียงนำภาพ:** บท 8 ฉาก → เสียงบรรยาย → จับเวลาซับ → ภาพและเอฟเฟกต์เกาะตามเสียง
6. **ดูภาพนิ่งก่อนเรนเดอร์** แล้วตรวจไฟล์จริงอีกรอบ
7. **เตือนก่อนสปอยล์ และให้เครดิตคนค้นพบเสมอ**
8. **ส่งมอบครบชุด:** MP4, ภาพปก, แคปชัน, ตารางตรวจข้อเท็จจริง แล้วให้คนฟังทวนก่อนโพสต์

สั่งได้เลย เช่น *"ทำคลิปความลับหนังอีกเรื่อง หาข้อมูลเองเลย"* ขั้นตอนละเอียดอยู่ใน [`film-secrets`](.claude/skills/film-secrets/SKILL.md)

## คลิปรายวัน (Autonomous Daily Factory v2)

ทุกวันอาทิตย์ 09:23 น. (เวลาไทย) GitHub Actions (`daily.yml`) + รอบรายวัน (`daily-post.yml`) + รอบขยายคลังอัตโนมัติ (`expand-catalogue.yml`) ทำงานครบวงจรโดยไม่ต้องนั่งเฝ้า:

1. **Brain & Feedback Loop (`scripts/daily/score.py` + `comments.py` + `pick.py`)**:
   - ดึงยอดวิว 48 ชม., engagement, % ดูจนจบ (YouTube Analytics) และ **เก็บคอมเมนต์คนดูที่ขอวัตถุถัดไป** (`daily/requests.json`)
   - จัดคิว 7 วันล่วงหน้าจากคลัง **45 วัตถุ** (อวกาศ 16, อาหาร 18, วัสดุ 7, อัญมณี 4) พร้อมเลือก **Story Mode** อัตโนมัติ (`standard` + Real-World Scale Fact, `cake` พลิกเป็นเค้ก, `unbreakable` มีดหัก → Plasma Blade, `request` โชว์ชื่อคนดูบนจอ)
2. **Viral Render Engine (`codefilm/films/infinite-slice/` + `characters/chef-chop.js`)**:
   - คลิป 5 รอบกระชับ (~44 วิ) + **มาสคอต Chef Chop** (8 สีหน้าตอบสนองตามวัตถุ เช่น ร้องไห้ตอนสับหอม, ช็อกตอนเจอเค้ก, โกรธตอนมีดหักบน Bedrock) + คนดูโรงละครชูป้ายอีโมจิ + Micro-bump shading + บีบอัด MP4 ~20–35 MB
3. **Dual Quality Gate (`scripts/daily/qa.py` + `vision_qa.py`)**:
   - **Gate 1 (Tech + Pixel Visual QA):** ตรวจความละเอียด, เฟรมครบ, เสียง -14 LUFS, ขนาดไฟล์ ≤ 75 MB, ตรวจจับเงาดำ/glitch และความคมชัดปกอัตโนมัติ (ไม่ต้องใช้ API key)
   - **Gate 2 (Gemini Vision QA):** เมื่อตั้ง secret `GEMINI_API_KEY` ระบบจะส่ง `contact.jpg` + `thumb.jpg` ให้ Gemini Vision ให้คะแนนความสมจริง/ตรวจ glitch/HUD overlap (ต่ำกว่าเกณฑ์ → Auto-Reject ไม่ปล่อยลงช่อง)
4. **Self-Healing Publish (`scripts/daily/post.py`)**:
   - มี **Auto-Fallback Buffer** หากตอนไหนไม่ผ่าน QA ระบบจะเลื่อนตอนสำรองที่ผ่าน QA แล้วขึ้นมาลงแทน ช่องไม่เคยขาดตอน + ปิด issue เก่าอัตโนมัติเมื่อรันผ่าน
5. **Autonomous Catalogue Expansion (`.github/workflows/expand-catalogue.yml`)**:
   - ทุกวันเสาร์ อ่านคำขอคนดูที่ยังไม่มีในคลัง (`daily/requests.json`) → ให้ Gemini สร้างโค้ด SDF+GLSL วัตถุใหม่ → เรนเดอร์ 3 มุม → ผ่าน Gemini Vision QA ≥ 8.5/10 ก่อนเปิด PR เข้าคลัง

```bash
python3 scripts/daily/pick.py --start 2026-12-14 --days 7 --dry   # ดูคิวล่วงหน้า (ไม่บันทึก)
PRESET=test scripts/daily/build-episode.sh 2026-12-10              # ทดสอบสร้าง 1 ตอนสั้น 8 วิ -> out/episodes/
python3 scripts/daily/vision_qa.py out/episodes/2026-12-10         # รัน Gemini Vision QA (ต้องมี GEMINI_API_KEY)
```

Secrets ที่ใช้ใน GitHub Actions:
- `YT_TOKEN_JSON` (จำเป็น): OAuth token ช่อง YouTube (`clickclip`)
- `GEMINI_API_KEY` (แนะนำ): เปิดใช้ **Gemini Vision QA Gate** ใน `daily.yml` และ **Auto Object Builder** ใน `expand-catalogue.yml`
