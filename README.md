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
refs/  out/                (ไม่เข้า git) คลิปต้นแบบที่ดาวน์โหลด และผลงานดิบของ rea-video แยกโฟลเดอร์ตามเคส
```

## เพิ่มเคสใหม่

```bash
bash codefilm/setup.sh                                    # ครั้งแรกครั้งเดียว: Playwright, numpy/scipy, rea-video
scripts/new-case.sh <ชื่อสั้น> <ลิงก์คลิป>                  # เช่น scripts/new-case.sh infinite-slice-coconut https://vt.tiktok.com/ZSsnRJFVR/
```

จากนั้นใน Claude Code สั่งได้เลย เช่น *"rea เคส 003 แล้วทำแบบนี้แต่เป็น …"* Claude จะทำตาม [`CLAUDE.md`](CLAUDE.md):
รีวิวทีละช็อต → เขียน `cases/NNN/README.md` → ทำหนังใน `codefilm/films/` → เรนเดอร์ไปที่ `media/` → อัปเดตตาราง

## คลิปรายวัน (daily)

ทุกวันอาทิตย์ 09:23 น. (เวลาไทย) GitHub Actions จะ

1. **ให้คะแนนคลิปเก่า** (`scripts/daily/score.py`): คลิปละ `log(วิว/มัธยฐาน) + โบนัส %ที่คนดูจบ` แล้วเฉลี่ยต่อหมวดและต่อแท็ก
   (ดึงเข้าหาศูนย์จนกว่าจะมีข้อมูลพอ) -> `daily/weights.json` และรายงานภาษาไทย `daily/REPORT.md`
2. **เลือกวัตถุ 7 วัน** (`scripts/daily/pick.py`): สุ่มหมวดตามน้ำหนักจากข้อ 1 (กัน 20% ไว้สำรวจทุกหมวด, หมวดเดียวกันติดกันไม่เกิน 2 วัน)
   -> ในหมวดเลือกตัวที่ยังไม่เคยลงก่อน แล้วตัวที่แท็กคล้ายคลิปที่คนชอบ; ตัวที่ลงแล้วพัก 21 วัน.
   ผลลัพธ์ซ้ำได้เสมอ (seed มาจากวันที่) และเหตุผลบันทึกในช่อง `why`
3. **เรนเดอร์ 7 ตอนพร้อมกัน** (`scripts/daily/build-episode.sh <วันที่>`): เครื่อง GitHub ไม่มีการ์ดจอ วาดได้ ~0.15 เฟรม/วิ
   จึงแบ่งเฟรมแต่ละตอนให้ 8 เครื่องวาดพร้อมกัน (`part K/8`) แล้วต่อกัน (`assemble`) + เสียงตามวัสดุ + ปรับความดัง -14 LUFS +
   ชื่อ/คำอธิบาย/คอมเมนต์แรก/แท็ก ภาษาอังกฤษ (`metadata.py`) + ปก (`thumb.py`) + ตรวจคุณภาพ 15 ข้อ (`qa.py`)
4. เก็บแต่ละตอนเป็น **GitHub Release** `ep-YYYY-MM-DD` (วิดีโอ, ปก, contact sheet, metadata) ถ้าพังเปิด issue ให้
5. **อนุมัติอัตโนมัติ** ทุกตอนที่ผ่านการตรวจคุณภาพ (ไม่ต้องกด) -> อัปโหลด 2 วันแรกขึ้นช่อง clickclip (King-ling) ตั้งเวลา 18:00 น.
6. **ทุกวัน** (`.github/workflows/daily-post.yml`, 10:41 และ 18:37 น.): อัปโหลดตอนถัดไปวันละ 1–2 ตอน (โควตา YouTube),
   โพสต์คอมเมนต์แรกเมื่อคลิปขึ้นแล้ว, ดึงยอดวิว/ไลก์/คอมเมนต์เข้า feedback loop (`scripts/daily/post.py`).
   ใช้ secret `YT_TOKEN_JSON` (ไฟล์ token ของ youtube-publish) และอัปโหลดเฉพาะช่องที่ตรงกับ `channel_id` ใน `daily/config.json`

```bash
python3 scripts/daily/pick.py --start 2026-12-07 --days 7 --dry   # ดูว่าจะเลือกอะไร (ไม่บันทึก)
PRESET=test scripts/daily/build-episode.sh 2026-12-08              # สร้าง 1 ตอนแบบสั้น 8 วิ เพื่อทดสอบ -> out/episodes/2026-12-08/
python3 scripts/daily/stats.py set 2026-12-08 views_48h=12000 avg_view_pct=71   # ใส่ยอดเองจาก YouTube Studio ถ้ายังไม่ต่อ API
```

เพิ่มวัตถุใหม่: เขียนรูปทรงใน `codefilm/objects/objects.js` (ลองใน slice-lab ก่อน) แล้วเพิ่มใน `daily/catalogue.json`
พร้อมหมวด แท็ก และ fact (ข้อเท็จจริงจริง ภาษาอังกฤษ). ตอนนี้มี 32 ชิ้น (อวกาศ 15, อาหาร 10, วัสดุ 4, อัญมณี 3). ควรมีมากกว่ารอบพัก (21 วัน) เยอะๆ
ไม่งั้นลำดับจะวนซ้ำเป๊ะทุกเดือนและ feedback ไม่มีผล
