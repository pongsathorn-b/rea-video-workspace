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
| `insights.md` | ตารางวิเคราะห์ (สร้างอัตโนมัติ) |
| `learnings.md` | บทเรียนที่ Claude สรุปเองจากตัวเลข |
| `experiments.json` | การทดลองทีละตัวแปร |
| `channel.json` | ชื่อ, คำอธิบาย, keyword, บัญชี Composio ของช่อง |
| `../codefilm/films/gridiron/` | engine: `scenes.js` (ฉาก), `core.js`, `tools/` (เสียง, timeline, ดนตรี/SFX, สื่อ, QA), `build.sh`, `episodes/<ep>/` |
| `../scripts/gridiron/` | `setup.sh`, `composio.py`, `upload.py`, `stats.py`, `channel_setup.py` |
| `../.claude/skills/gridiron-daily/SKILL.md` | ขั้นตอนประจำวันที่ Claude ทำเอง |

## Feedback loop (หัวใจของโปรเจกต์)

ทุกวันก่อนทำคลิปใหม่ Claude เรียนรู้จากคลิปที่ลงไปแล้ว:
1. `stats.py` เก็บยอดวิวตามอายุคลิป + YouTube Analytics (ดูจบกี่ %, ได้ sub กี่คน, retention curve)
2. `analyze.py` → `insights.md`: เทียบทุกคลิปที่อายุเท่ากัน, % คนที่ยังดูอยู่ที่วินาทีที่ 3, ประโยคไหนคนเลื่อนทิ้งมากสุด
3. Claude เขียนบทเรียนใน `learnings.md` แล้วใช้กับคลิปวันนี้ (แก้จุดที่คนเลื่อนทิ้งของคลิปก่อน)
4. ทดลองทีละตัวแปรใน `experiments.json` (เช่น hook แบบประโยคบอกเล่า vs คำถาม, คลิปสั้น vs ยาว) ครบ 3 คลิปต่อฝั่งแล้วตัดสิน

## ขั้นตอนต่อวัน (อัตโนมัติ)

1. Feedback loop ข้างบน; วันจันทร์เขียนรายงานประจำสัปดาห์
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

## ภาพจริง (ตั้งแต่ 15 ธ.ค. 2026)

คุณภาพภาพสำคัญ ทุกตอนจึงใช้ภาพจริงที่ใช้ได้ฟรีอย่างน้อย 2 ช็อตเมื่อเรื่องนั้นมีภาพ ส่วนที่เหลือเป็นภาพวาด
(`codefilm/films/gridiron/tools/find_media.py` ค้นหา, ทำ contact sheet ให้ Claude ดูแล้วเลือก, บันทึก licence + เครดิตให้อัตโนมัติ)

| แหล่ง | สถานะ | คุณภาพ |
|---|---|---|
| Library of Congress | ใช้ได้ ไม่ต้องมี key | ดีที่สุด: ไฟล์สแกนต้นฉบับ 5000-8000 px, ซูม 2-3 เท่าเข้าหน้าคนยังคม; ส่วนใหญ่เป็นภาพเก่า 1900-1960 + สนามยุคใหม่ |
| Openverse (Flickr CC) | ใช้ได้แต่โควต้า IP เต็มบ่อย (ใช้ IP ร่วมกับคนอื่น) | 1024 px ใช้ได้กับช็อตกว้าง ซูมลึกไม่ได้ |
| DVIDS (วิดีโอทหาร, public domain) | ดาวน์โหลด MP4 ได้; ค้นหาบนเว็บติด bot check (ไม่เลี่ยง) | 720p; มีงาน NFL Salute to Service, flyover |
| Wikimedia Commons | ✅ ใช้ได้ (token ของเจ้าของช่องเก็บใน network secret ของ environment, ดาวน์โหลดผ่าน thumb.wikimedia.org) | ดีมาก ภาพ NFL ยุคใหม่ (ผู้เล่นดัง, เกมจริง เช่น Madrid 2026) สูงสุด 3840 px; แหล่งหลัก |
| Internet Archive (newsreel เก่า) | **ติด**: ไฟล์ redirect ไปหลาย host (`*.archive.org`) | newsreel NFL ยุค 1930-60 เป็น public domain |

ไม่ใช้ภาพถ่ายทอดสด NFL / NFL Films / โลโก้ทีมเป็นตัวหลัก (โดน Content ID) และไม่ใช้ AI หรือ stock

## สิ่งที่เจ้าของช่องต้องทำเอง (API ทำแทนไม่ได้)

- YouTube Studio → ปรับแต่งช่อง: handle @gridironoddities และรูปโปรไฟล์ `branding/avatar.png` (ถ้ายังไม่ได้ทำ)
- ~~Wikimedia token~~ เสร็จแล้ว 15 ธ.ค. 2026 (ถ้าวันหนึ่ง Commons ตอบ 401: token หมดอายุ/ถูกยกเลิก ให้สร้างใหม่ที่
  https://meta.wikimedia.org/wiki/Special:OAuthConsumerRegistration/propose/oauth2 แล้วแก้ใน Network secrets ของ environment)
- (ช่วยเรื่องคุณภาพภาพ) Settings ของ environment: เพิ่ม allowed host `*.archive.org` (wildcard Claude ขอเองไม่ได้)
