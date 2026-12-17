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

## คิว + ระบบสำรอง (ช่องไม่หยุดแม้ไม่มี Claude)

เวลาอยู่ช่วงต้นวันโควต้า YouTube (รีเซ็ต 15:00 เวลาไทย) เพราะ Composio ใช้โควต้าร่วมกับผู้ใช้อื่น ช่วงดึกมักหมด (17 ธ.ค. อัปโหลดตอนตี 7 ไม่ผ่าน)

ทุกคลิปเข้าคิวก่อน (`scripts/gridiron/publish_next.py`: `add` / `status` / `publish`) แล้วขึ้นวันละ 1 คลิป (ห่างกันอย่างน้อย 12 ชม.)

| ใคร | เวลา (ไทย) | ทำอะไร |
|---|---|---|
| Claude (scheduled task) | 15:21 | ดูสถิติ → ทำคลิปคุณภาพสูงสุด → เข้าคิว → ปล่อยคลิปเก่าสุดในคิว; คิวเหลือ < 3 ทำเพิ่มอีก 1 |
| GitHub Actions `gridiron.yml` (ฟรี ไม่ใช้ Claude) | 17:47 | ถ้าวันนี้ยังไม่มีคลิปขึ้น → ปล่อยคลิปถัดไปในคิว; ถ้าคิวว่าง → **Gemini** ทำคลิปเอง (`scripts/gridiron/gemini_episode.py`) แล้วปล่อย |

Gemini ทำคลิปตามขั้นตอนเดียวกับ Claude: หาข้อมูลจาก Wikipedia + แหล่งอ้างอิง → เขียนสคริปต์ (ทุกข้อเท็จจริงต้องมีประโยคอ้างอิงที่อยู่ในแหล่งจริง
ไม่งั้นเขียนใหม่) → เลือกภาพจริงด้วยการดูภาพ → ตรวจภาพกับเนื้อหา (fit sheet) → QA เดียวกัน. คลิปของ Gemini บันทึก `made_by: gemini`
ใน ledger และ Claude เทียบผลกับคลิปของตัวเองเพื่อแก้ prompt.

ถ้าไม่มี Claude ระบบยังทำ 3 อย่างนี้ได้เอง (เพิ่ม 16 ธ.ค. 2026):
- **ข่าวสัปดาห์นี้** (`scripts/gridiron/news.py`): อ่าน RSS ฟรีของ ESPN, CBS Sports, Yahoo Sports, ProFootballTalk, The Guardian →
  Gemini เลือกเรื่องแปลก/ตลกที่มีอย่างน้อย 2 สำนักรายงาน → ดึงเนื้อข่าวจริงมาเป็นแหล่งอ้างอิงสำหรับตรวจข้อเท็จจริง
  (ไม่มีเรื่องเข้าเกณฑ์ → ใช้คลังหัวข้อ; คลังเหลือน้อย → Gemini เติมเรื่องใหม่ที่มีบทความ Wikipedia)
- **วิเคราะห์ยอดทุกวันจันทร์** (`scripts/gridiron/gemini_review.py`): อ่านตัวเลขจาก insights.md → เขียน `gridiron/review_gemini.md`
  (คำแนะนำให้คนเขียนสคริปต์ + หัวข้อที่ควรเน้น) → ตัดสินการทดลองที่ครบจำนวนแล้ว → บันทึกรายงานประจำสัปดาห์ใน REPORT.md;
  คลิปถัดไปของ Gemini ใช้คำแนะนำนี้ทันที
- **คุณภาพ**: เขียน 2 เวอร์ชัน (แบบปกติ + เปิดด้วยจุดที่ช็อกที่สุด) ให้ Gemini เลือกอันที่คนจะดูจนจบ → ดูภาพนิ่งทุกช็อตเหมือนคนดู
  → ถ้าได้ต่ำกว่า 8/10 แก้สคริปต์ 1 รอบ (ห้ามเพิ่มข้อเท็จจริง ห้ามเปลี่ยนภาพจริง ไม่ผ่านเกณฑ์ใช้เวอร์ชันเดิม)

ข้อจำกัด: Gemini key ฟรีใช้รุ่น Flash (รุ่น Pro ต้องเปิด billing); บางช่วงตอบ 503 คนใช้เยอะ โค้ดรอแล้วลองใหม่เอง.
Google Search ของ Gemini ต้องเปิด billing (ใส่ `GEMINI_SEARCH=1` ถ้าเปิดแล้ว) แต่ไม่จำเป็นเพราะใช้ RSS แทนได้.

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
| Internet Archive (Universal Newsreels) | ✅ ใช้ได้ (เจ้าของช่องเพิ่ม `*.archive.org` แล้ว) | **ฟุตเทจเกม NFL จริง** ยุค 1940-60 (เช่น Rams vs Colts 1955) public domain, 640x480; ดึงเฉพาะวินาทีที่ใช้ |

ไม่ใช้ภาพถ่ายทอดสด NFL / NFL Films / โลโก้ทีมเป็นตัวหลัก (โดน Content ID) และไม่ใช้ AI หรือ stock

## สิ่งที่เจ้าของช่องต้องทำเอง (API ทำแทนไม่ได้)

- YouTube Studio → ปรับแต่งช่อง: handle @gridironoddities และรูปโปรไฟล์ `branding/avatar.png` (ถ้ายังไม่ได้ทำ)
- ~~Wikimedia token~~ เสร็จแล้ว 15 ธ.ค. 2026 (ถ้าวันหนึ่ง Commons ตอบ 401: token หมดอายุ/ถูกยกเลิก ให้สร้างใหม่ที่
  https://meta.wikimedia.org/wiki/Special:OAuthConsumerRegistration/propose/oauth2 แล้วแก้ใน Network secrets ของ environment)
- ~~`*.archive.org`~~ เพิ่มแล้ว 16 ธ.ค. 2026
- **เปิดระบบสำรอง (GitHub Actions)** ทำครั้งเดียว:
  1. GitHub → repo → Settings → Secrets and variables → Actions → New repository secret ใส่ 3 ตัว:
     `GEMINI_API_KEY` (คีย์ใหม่จาก https://aistudio.google.com/apikey ), `COMPOSIO_API_KEY` (คีย์ใหม่จาก Composio dashboard; ตัวเก่าเคยวางในแชต ควรสร้างใหม่),
     `WIKIMEDIA_TOKEN` (ตัวเดียวกับที่ใส่ใน environment, ไม่ใส่ก็ได้)
  2. ไฟล์ `.github/workflows/gridiron.yml` ต้องอยู่บน branch `main` ด้วย (GitHub รัน schedule จาก main เท่านั้น):
     merge PR ที่ Claude เปิดไว้ หรือคัดลอกไฟล์นี้ไปไว้บน main; ตัว workflow จะ checkout branch ของช่องเอง
  3. ทดสอบ: Actions → gridiron → Run workflow (`make=1`, `publish=0` = ให้ Gemini ทำคลิปเข้าคิวโดยไม่อัปโหลด)
