# rea-video-workspace: แกะคลิป แล้วทำตามด้วยโค้ด

รีโปนี้ใช้แกะวิดีโอต้นแบบด้วย [rea-video](https://github.com/JuneYaooo/rea-video) ว่าแต่ละคลิปทำมาด้วยอะไร (ถ่ายจริง / AI / 3D / 2D / โค้ด) แล้วทำคลิปสไตล์เดียวกันขึ้นมาใหม่ด้วย **โค้ดล้วน** ไม่ใช้ AI สร้างภาพ วิดีโอต้นแบบ 1 คลิปนับเป็น 1 **เคส** อยู่ในโฟลเดอร์ `cases/`

## เคสทั้งหมด

<!-- cases:start -->
| # | Reference | How it was made (rea-video + Claude review) | Remake from code | Status |
|---|---|---|---|---|
| [001](cases/001-kreycin-claude-animation/README.md) | **Kreycin: a rainy cozy animated short made 100% with Claude**<br>[YouTube](https://youtu.be/_g7sFMynQ3E) · Kreycin · 16:9<br>[rea-video reverse check of the remake](cases/001-kreycin-claude-animation/remake-check/README.md) | Code-only 2D flat-vector animation (Claude writing SVG/HTML, rendered to video) | [ร้านริมซอย (52 s, 1920×1080)](media/rain-noodle.mp4) · [code](codefilm/films/rain-noodle) | done |
| [002](cases/002-infinite-slice-coconut/README.md) | **Infinite slice: a coconut cut 10 → 1,000 times, CUTS/CUBES counters**<br>[TikTok](https://vt.tiktok.com/ZSsnRJFVR/) · @infiniteslice2 · 9:16 | 3D render (100 %), counters composited, stock-style music bed 148 BPM A minor | [Carrot: infinite slice (62 s, 1080×1920, three.js)](media/carrot-slice.mp4) · [code](codefilm/films/carrot-slice) | done |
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
media/<film>.mp4           หนังที่เรนเดอร์เสร็จแล้ว
scripts/
  new-case.sh              เปิดเคสใหม่: ดาวน์โหลดคลิป + rea-video decompose
  build-index.py           สร้างตาราง "เคสทั้งหมด" ใหม่จาก cases/*/case.json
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
