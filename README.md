# how-to
This is channel setup for find the way to make Claude do this things

## หนังแอนิเมชันจากโค้ดล้วน (ไม่ใช้ AI สร้างภาพ)

| | |
|---|---|
| 🎬 หนังตัวอย่าง | [`media/rain-noodle.mp4`](media/rain-noodle.mp4): "ร้านริมซอย" 52 วินาที ภาพและเสียงทั้งหมดมาจากโค้ด |
| 🥕 หนัง 3D จากโค้ด | [`media/carrot-slice.mp4`](media/carrot-slice.mp4): "Carrot: infinite slice" 62 วินาที แนวตั้ง 9:16 สไตล์คลิป TikTok หั่นไม่สิ้นสุด (three.js + เสียงสังเคราะห์) · [วิเคราะห์ต้นแบบ + วิธีทำ](docs/analysis-infinite-slice.md) |
| 🔍 วิเคราะห์คลิปต้นแบบ | [`docs/analysis-kreycin-claude-animation.md`](docs/analysis-kreycin-claude-animation.md): คลิปของ Kreycin ทำด้วยอะไร และทำอย่างไร |
| 🧪 ตรวจย้อนกลับด้วย rea-video | [`docs/rea-video-check.md`](docs/rea-video-check.md): ให้เครื่องมือวิเคราะห์หนังของเราว่าทำมาจากอะไร |
| 🛠️ เครื่องมือ | [`codefilm/`](codefilm/README.md): engine เรนเดอร์ + โค้ดของหนังตัวอย่าง |
| 🤖 Skill ให้ Claude | [`.claude/skills/codefilm/SKILL.md`](.claude/skills/codefilm/SKILL.md): สั่ง "ทำหนังสั้น codefilm เรื่อง …" ได้เลย |

ติดตั้งครั้งเดียว: `bash codefilm/setup.sh` (Playwright + Chromium, numpy/scipy, [rea-video](https://github.com/JuneYaooo/rea-video))
