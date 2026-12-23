# doom-runes: รหัสลับบนเสื้อของ Doom

คลิปอธิบาย 9:16 (1080×1920, 30 fps, ~82 วิ) เรื่องอักษร "Latverian" ที่แฟน ๆ ถอดรหัสได้ก่อน *Avengers: Doomsday* ฉาย · ผลงาน: `media/doom-runes.mp4`

ภาพ เพลง และเอฟเฟกต์มาจากโค้ดทั้งหมด เสียงบรรยายเป็นเสียงสังเคราะห์ (`voice/s1..s8.mp3`) โครงเดียวกับ `doom-g-factor`

| ไฟล์ | หน้าที่ |
|---|---|
| `prep_voice.py` | ตัดช่วงเงียบ เร่งเสียง 1.2 เท่า จับเวลาซับ → `out/voice.wav` + `timeline.js` (**แก้ข้อความซับที่นี่**; `HOLD` = เว้นจังหวะก่อนสปอยล์) |
| `props.js` | อักษรรูน (`R`, `runes`), เสื้อ, ถุงกาแฟ, รองเท้า, ตัวละคร |
| `shots.js` | ฉากทั้ง 8 + คิวเสียง (`SFX`) |
| `audio.py` | เสียงบรรยาย + เพลง + เอฟเฟกต์ → `out/audio.wav` (-14 LUFS, ความดังเพลง = `MUS`) |

```bash
python3 codefilm/films/doom-runes/prep_voice.py   # เฉพาะเมื่อแก้บทหรือเสียง
codefilm/build.sh doom-runes
```

## ตรวจข้อเท็จจริง (23 ธ.ค. 2026)

| ข้อความ | ผล |
|---|---|
| กาแฟ Dom Latveria ที่ SXSW London มิ.ย. 2026 มีชื่ออังกฤษคู่กับรูน | ตรง เห็นในภาพถ่ายถุง ([CBR](https://cbr.com/sxsw-london-2026-dom-latverian-coffee-pop-up-details)) |
| RDJ ใส่เสื้อที่ Comic-Con 25 ก.ค. หนังฉาย 18 ธ.ค. = 146 วัน | ตรง ([Disney](https://thewaltdisneycompany.com/news/marvel-studios-comic-con-2026/)) |
| เดา H จาก T?E | ตามวิธีที่ [Popverse](https://www.thepopverse.com/movies-marvel-avengers-doomsday-latverian-language-robert-downey-jr-jacket-san-diego-comic-con-2026) เล่า · การตัด TIE/TOE ทิ้งเป็นคำอธิบายเสริมของคลิป (I กับ O มีบนถุงแล้ว) |
| คำบนกระเป๋า ปก แขนเสื้อ | **แฟนถอด ไม่ใช่ประกาศจาก Marvel** (@editwithego, Popverse ตรงกัน) มีป้ายกำกับตลอดคลิป |
| ตัวที่เจอบ่อยสุดบนเสื้อคือ O (10) ชนะ E (9) จาก 61 ตัว | นับจากคำที่ถอดได้ 5 ข้อความ ในภาพถ่ายปกเสื้อเห็น O ครบ 6 ตัว |
| อัลคินดี แบกแดด ราว ค.ศ. 850 = คำอธิบายวิธีนับความถี่ที่เก่าที่สุดที่รู้จัก | ตรง ([Simon Singh](https://simonsingh.net/media/articles/maths-and-science/arab-code-breakers/)) · แฟนที่ถอดเสื้อไม่ได้ใช้วิธีนี้เป็นหลัก คลิปจึงเล่าเป็นความรู้ประกอบ |
| รองเท้าเขียน VALERIA | ตรงหลายแหล่ง ([ARGNet](https://www.argn.com/2026/08/prelude_to_doomsday_are_we_getting_an_avengers_arg/)) |
| ในหนัง Valeria คือภรรยาของ Doom เสียชีวิตพร้อมลูกชาย เป็นเหตุให้แก้แค้น | ตรง ([SlashFilm](https://www.slashfilm.com/2348752/doctor-doom-wife-valeria-avengers-doomsday-actress-sandra-huller/)) |
| คำตรงหัวใจยังไม่มีคำตอบ | ไม่พบคำตอบที่ยืนยันได้ ณ วันที่ตรวจ ถ้ามีข่าวใหม่ให้แก้ฉาก 8 |

รูปอักษรวาดใหม่จากภาพถ่ายถุงกาแฟและเสื้อ และเทียบกับตารางของ @editwithego (ไม่ได้เก็บภาพถ่ายไว้ใน repo) เครื่องมือแปล `Milouuuuuuuu/doom-cipher` ใช้รูปอักษรที่ไม่ตรงกับของจริง จึงไม่ได้ใช้
