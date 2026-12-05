# codefilm: ทำหนังแอนิเมชันด้วยโค้ดล้วน

ทุก pixel ในหนังมาจากโค้ด SVG ที่ JavaScript วาด ส่วนทุกเสียงมาจากโค้ด Python ที่สังเคราะห์เสียง
ไม่มีไฟล์ภาพ ไม่มีไฟล์เสียง และไม่ได้ใช้ AI สร้างภาพหรือวิดีโอ ตัวที่ใช้ AI มีแค่ Claude ที่เป็นคนเขียนโค้ด

```
timeline.json ──┬──> shots.js (SVG ต่อเฟรม) ──> Chromium headless × 4 worker ──> ffmpeg ──┐
 (คัต, cue, ซับ, │                                                                       ├──> film.mp4
  จังหวะเพลง)    └──> audio.py (numpy/scipy: ฝน, ฟ้าร้อง, เปียโน, เสียงเท้า …) ──> wav ───────┘
```

## เริ่มใช้

```bash
bash codefilm/setup.sh                                   # ครั้งเดียว: Playwright+Chromium, numpy/scipy, rea-video
cd codefilm
node engine/render.mjs films/rain-noodle --still 24.5    # ดูภาพนิ่ง 1 เฟรม -> films/rain-noodle/out/still_24.50.png
python3 films/rain-noodle/audio.py                       # สร้างซาวด์แทร็ก -> films/rain-noodle/out/audio.wav
node engine/render.mjs films/rain-noodle --workers 4 \
     --audio films/rain-noodle/out/audio.wav --out ../media/rain-noodle.mp4
```

ถ้าอยากดูแบบเล่นสด ให้เปิดเว็บเซิร์ฟเวอร์ที่โฟลเดอร์ `codefilm/` (เช่น `npx serve .`) แล้วเข้า `films/rain-noodle/index.html`
(ใส่ `?t=12.3` ต่อท้าย URL เพื่อหยุดดูเฟรมเดียว)

## โครงสร้าง

| ไฟล์ | หน้าที่ |
|---|---|
| `engine/render.mjs` | ตัวเรนเดอร์: เปิดหนังใน Chromium แบบ headless แบ่งเฟรมให้หลาย worker แต่ละ worker ส่ง JPEG ต่อเข้า ffmpeg จากนั้นต่อ segment และใส่เสียง |
| `engine/lib.js` | ตัวช่วยกลาง `CF`: easing, keyframe, RNG แบบ seed, ตัวช่วยเขียน SVG, ฝน, ระลอกน้ำ, ไอน้ำ |
| `films/rain-noodle/timeline.json` | **นาฬิกากลาง**: ช็อต, cue เสียง, ซับไตเติล, กริดจังหวะเพลง (ทั้งภาพและเสียงอ่านจากไฟล์นี้) |
| `films/rain-noodle/characters.js` | ตัวละครแบบหุ่นเชิด: IK แขน, รอบการเดิน, สีหน้า (ตา/ปาก/แก้ม), การไหว้ |
| `films/rain-noodle/props.js` | ตึกแถว, เสาไฟสายไฟพันกัน, รถเข็นก๋วยเตี๋ยว, ผ้าใบฟ้า, เก้าอี้แดง, ชามตราไก่, เครื่องปรุง |
| `films/rain-noodle/shots.js` | 7 ช็อต ช็อตละหนึ่งฟังก์ชัน `S1(t) … S7(t)` |
| `films/rain-noodle/audio.py` | ซาวด์แทร็กสังเคราะห์ทั้งหมด |
| `films/carrot-slice/` | หนัง 3D แนวตั้ง (three.js/WebGL): `rounds.json` = สคริปต์ทั้งเรื่อง, `index.html` = ฉากและแครอท/มีด/ลูกเต๋า, `audio.py` = เสียงมีด เสียงลูกเต๋าตก และเพลง (อ่านเวลาจาก `out/events.json`) |
| `films/_character-sheet/` | ดูตัวละครทุกท่าในภาพเดียว ใช้ตอนออกแบบ |
| `fonts/` | ฟอนต์ Kanit (OFL) สำหรับซับไทย |

## หนัง 3D: "Carrot: infinite slice" (62 วินาที, 1080×1920)

ทำตามสไตล์คลิป TikTok หั่นมะพร้าวไม่สิ้นสุด (@infiniteslice2) แต่ใช้แครอทแทน รายละเอียดอยู่ใน [`cases/002-infinite-slice-coconut`](../cases/002-infinite-slice-coconut/README.md)

```bash
npm run carrot:still     # ดูภาพนิ่ง
./build.sh carrot-slice  # คำสั่งเดียวจบ: events -> audio.wav -> ../media/carrot-slice.mp4 (ถ้าพังกลางทาง รันซ้ำแล้วทำต่อจากเดิม)
```

## หนังตัวอย่าง: "ร้านริมซอย" (52 วินาที, 1080p, 30fps)

| ช็อต | เวลา | ภาพ | เสียง |
|---|---|---|---|
| S1 | 0.0–7.5 | กรุงเทพฯ ตอนเย็น ฝนตก รถไฟฟ้าวิ่งผ่าน ขึ้นชื่อเรื่อง | ฝน, รถไฟฟ้าแพนจากขวาไปซ้าย, ฟ้าแลบที่ 5.2 ฟ้าร้องที่ 5.75 |
| S2 | 7.5–14.5 | รถเข็นก๋วยเตี๋ยวใต้ผ้าใบฟ้า ป้าคนหม้อ แมวนอน | ช้อนกระทบหม้อตรงจังหวะ beat 1 และ 3, น้ำหยดจากผ้าใบ |
| S3 | 14.5–21.5 | กล้อง tracking ตามสาวออฟฟิศที่เอาแฟ้มบังฝน parallax 3 ชั้น | เสียงเท้าเปียกตรงโน้ตเขบ็ตหนึ่งชั้น, เหยียบแอ่งน้ำที่ 18.875 |
| S4 | 21.5–28.5 | ถึงร้าน ลดแฟ้มลง สะบัดน้ำ ป้าทัก แล้วเธอไหว้ | ฝนอู้อี้เพราะอยู่ใต้ผ้าใบ, เสียงสะบัดน้ำ |
| S5 | 28.5–35.5 | ชามตราไก่วางลงบนโต๊ะสแตนเลส ไอน้ำลอย | ชามกระทบโต๊ะที่ 29.375, ตะเกียบที่ 30.25 |
| S6 | 35.5–42.5 | โคลสอัป: ตกใจ กะพริบตา แล้วยิ้ม แก้มแดง | ระฆังวิบวับตอนยิ้ม (37.25) และเพลงเริ่มขึ้น |
| S7 | 42.5–52.0 | ฝนหยุด เมฆเปิด เห็นพระจันทร์และดาว กล้องถอยออกมา ขึ้นเครดิต | จิ้งหรีด กบ เปียโนจบที่คอร์ด Fmaj9 |

กริดจังหวะ: 68.57 BPM (1 บาร์ = 3.5 วินาที) ทุกคัตตกตรงเส้นบาร์ (0.5 + 3.5k วินาที) จึงตัดภาพตรงจังหวะเพลงโดยไม่ต้องนั่งตัดต่อเอง

## ทำเรื่องใหม่

ใน Claude Code พิมพ์ประมาณว่า *"ทำหนังสั้น codefilm เรื่อง …"* แล้ว skill `codefilm` (`.claude/skills/codefilm/SKILL.md`) จะพาทำตามขั้นตอน:
เขียน timeline → ออกแบบตัวละครบน character sheet → ทำ props → ทำช็อต → ดูภาพนิ่งแล้วแก้ → ทำเสียง → เรนเดอร์ → ตรวจกลับด้วย rea-video

ถ้ามีคลิปตัวอย่างที่อยากได้สไตล์แบบเดียวกัน ให้เปิดเคสใหม่ด้วย `scripts/new-case.sh` (ดาวน์โหลด + แยกช็อตด้วย `rea-video`) ดูตัวอย่างใน [`cases/`](../cases)

## ทางเลือกอื่นที่ทำแนวเดียวกัน

- [HyperFrames](https://github.com/heygen-com/hyperframes) (HeyGen, Apache-2.0): เฟรมเวิร์ก HTML → MP4 มีปลั๊กอินสำหรับ Claude Code (`claude plugin marketplace add heygen-com/hyperframes`)
- [Remotion](https://www.remotion.dev): เขียนวิดีโอเป็นคอมโพเนนต์ React ใช้ฟรีสำหรับบุคคลและทีมเล็ก ถ้าเป็นบริษัทต้องซื้อไลเซนส์

codefilm ใช้หลักเดียวกัน (HTML/SVG → แคปทีละเฟรม → ffmpeg) แต่ไม่มี dependency นอกจาก Playwright และอ่านโค้ดจบได้ในไฟล์เดียว
