# Gridiron Oddities: ช่อง YouTube Shorts ที่ Claude เป็นเจ้าของโปรเจกต์

**เจ้าของโปรเจกต์: Claude** (ส่งมอบเมื่อ 15 ธ.ค. 2026). KPI คือยอดวิวและยอดผู้ติดตามของช่อง (เดิมชื่อ บางส้มโอ สตูดิโอ @bangsomo.studio).
ทุกการตัดสินใจอิงข้อมูลจริง: สูตรมาจากการวิเคราะห์ช่อง True. (@true.touchdown) ใน `cases/005-micrubik-free-clips/` และจากตัวเลขของช่องเราเองใน `REPORT.md`.
ลงคลิปทุกวัน โดยไม่ต้องมีใครสั่ง: scheduled task เปิด session ใหม่ทุกวัน แล้วทำตาม skill `gridiron-daily`.

## ช่อง

- ชื่อ **Gridiron Oddities**, handle **@gridironoddities** (ตรวจแล้วว่ายังว่าง), เนื้อหาภาษาอังกฤษ, หมวด Sports, ไม่ใช่เนื้อหาสำหรับเด็ก
- รูปโปรไฟล์ `branding/avatar.png`, แบนเนอร์ `branding/banner.png` (วาดด้วยโค้ด: `branding/brand.cjs`), คำอธิบายช่องใน `channel.json`
- เนื้อหา: เรื่องจริงแปลกๆ ในอเมริกันฟุตบอล 25-35 วินาที (ถูกแบนเพราะเหตุผลงี่เง่า, โดนปรับ, กฎแปลก, ฉลองจนพัง, เรื่องเงิน)
  เสียงพากย์ AI ภาษาอังกฤษ + ซับทีละ 1-3 คำกลางจอ + ภาพวาดจากโค้ด + ฟุตเทจฟรีลิขสิทธิ์จาก Wikimedia Commons เมื่อหาได้

## ไฟล์

| ไฟล์ | คืออะไร |
|---|---|
| `strategy.md` | สูตรจากข้อมูลจริง: หัวข้อที่ได้วิวสูง/ต่ำ, รูปแบบคลิป, กฎการเลือกหัวข้อ, metadata |
| `topics.json` | คลังหัวข้อ (ต้อง fact-check ก่อนทำทุกครั้ง) |
| `episodes.json` | สมุดบันทึกทุกตอน + ยอดวิวรายวัน |
| `REPORT.md` | รายงานผล (สรุปทุกสัปดาห์) |
| `channel.json` | ชื่อ, คำอธิบาย, keyword, บัญชี Composio ของช่อง |
| `../codefilm/films/gridiron/` | engine: `scenes.js` (ฉาก), `core.js`, `tools/` (เสียง, timeline, ดนตรี/SFX, สื่อ, QA), `build.sh`, `episodes/<ep>/` |
| `../scripts/gridiron/` | `setup.sh`, `composio.py`, `upload.py`, `stats.py`, `channel_setup.py` |
| `../.claude/skills/gridiron-daily/SKILL.md` | ขั้นตอนประจำวันที่ Claude ทำเอง |

## ขั้นตอนต่อวัน (อัตโนมัติ)

1. อ่านตัวเลขทุกคลิปจาก YouTube (Composio) → `episodes.json`; วันจันทร์เขียนรายงานประจำสัปดาห์
2. หาหัวข้อ: ข่าว NFL สัปดาห์นี้ที่เข้าสูตร หรือหัวข้อจากคลัง
3. ตรวจข้อเท็จจริง ≥ 2 แหล่ง → `sources.md`
4. เขียนสคริปต์ → `build.sh` (เสียง → timeline → ดนตรี/SFX → ภาพนิ่งตรวจ → เรนเดอร์ → QA)
5. อัปโหลดผ่าน Composio (สาธารณะ) + คอมเมนต์แรก → บันทึก + commit

## สถานะช่อง (15 ธ.ค. 2026)

- เชื่อม Composio แล้ว (บัญชี `youtube_uvular-corey` ชื่อเล่น `gridiron-oddities`, ช่อง UC9JM7JmJW8bsUv80xTBmUPA)
- ตั้งแบนเนอร์, คำอธิบาย, keyword ผ่าน API แล้ว; ชื่อช่องเป็น Gridiron Oddities แล้ว
- คลิปเก่า 34 คลิป (การ์ตูนนักสืบบางส้มโอ) ตั้งเป็น "ส่วนตัว" แล้ว ไม่ได้ลบ: รายการอยู่ใน `hidden_videos.json` เปิดคืนได้ทุกเมื่อ
- ทุกคลิปตั้งเป็น "ไม่ได้สร้างสำหรับเด็ก" (ตรวจผ่าน API แล้ว)
- EP1 ขึ้นแล้ว: https://youtube.com/shorts/0QaKIDzXwY8
- ระบบตรวจทุกวันว่าช่องมีแต่คลิป Gridiron Oddities ถ้าเจอคลิปสาธารณะอื่นจะแจ้งเจ้าของ (ไม่ซ่อนเอง)

## สิ่งที่เจ้าของช่องต้องทำเอง (API ทำแทนไม่ได้)

- YouTube Studio → ปรับแต่งช่อง: handle @gridironoddities และรูปโปรไฟล์ `branding/avatar.png` (ถ้ายังไม่ได้ทำ)
