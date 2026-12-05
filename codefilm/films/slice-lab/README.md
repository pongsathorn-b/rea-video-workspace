# slice-lab: ทดสอบว่า engine หั่นวัตถุอะไรได้บ้าง

หน้าเดียว ใช้ได้กับทุกวัตถุ วัตถุหนึ่งชิ้น (`codefilm/objects/objects.js`, ใช้ร่วมกับ infinite-slice) คือโค้ด 3 อย่าง:

- `sdf(x,y,z)`: รูปทรงแบบ signed distance (ข้างในติดลบ) ใช้สร้างผิวด้วย marching cubes และใช้ตัดสินว่าลูกเต๋าลูกไหนมีอยู่จริง
- `glsl`: `skinColor(p)` สีผิวนอก และ `fleshColor(p)` สีเนื้อข้างใน (ใช้กับหน้าตัดและลูกเต๋าทุกลูก)
- `look`: ค่าวัสดุ (roughness, clearcoat, transmission สำหรับของใส)
- `sound`: ชื่อโปรไฟล์เสียงใน `codefilm/objects/sounds.py`

```bash
node engine/render.mjs films/slice-lab --query obj=cheese --prefix cheese --stills 0.1,1.8,4.7,7.9   # หั่น 1 รอบ
node engine/render.mjs films/slice-lab --query "obj=cheese&xsec=0.5" --prefix cheese_x --stills 3.4    # ภาพผ่าครึ่งดูข้างใน
```

พารามิเตอร์ใน URL: `obj`, `slices` (จำนวนครั้งที่หั่นขวาง), `res` (ความละเอียด marching cubes, ค่าเริ่มต้น 112), `xsec` (ความลึกที่ผ่า 0–1), `fill` (วัตถุกว้างกี่ส่วนของจอ, ค่าเริ่มต้น 0.8)

คลิปพร้อมเสียง (วัตถุเดียว):

```bash
node engine/render.mjs films/slice-lab --events --query obj=stone --prefix stone                         # out/stone_events.json
python3 films/slice-lab/audio.py films/slice-lab/out/stone_events.json films/slice-lab/out/stone.wav
node engine/render.mjs films/slice-lab --query obj=stone --prefix stone --audio films/slice-lab/out/stone.wav --out stone.mp4
```

## กล้อง

กล้องวัดจากจุดบนผิววัตถุจริงที่ฉายลงจอ (ไม่ใช่กล่อง bounding box) แล้วถอยจนวัตถุกว้าง `fill` ของจอ และไม่สูงเกินช่องว่างระหว่างตัวนับ CUTS กับ CUBES
ตอนหั่นเต๋ากล้องเลื่อนไปที่กองลูกเต๋า แล้ว fit กองแบบเดียวกัน วัตถุทุกชิ้นจึงเต็มเฟรมเท่ากัน ไม่ว่าจะเล็กหรือใหญ่

## เสียงตามวัสดุ (`codefilm/objects/sounds.py`)

สังเคราะห์จากตัวเลขล้วน (numpy) ไม่มีไฟล์เสียงสำเร็จรูป ทุกโปรไฟล์มี 4 ส่วน: มีดผ่านเนื้อ (`cut`), มีดหั่นยาวลงเขียง (`chop`), ลูกเต๋าตก 1 ลูก (`land`), เสียงพื้นตอนเต๋าร่วงพร้อมกันหลายพันลูก (`bed`)

| โปรไฟล์ | วัตถุ | เสียง |
|---|---|---|
| `juicy` | แตงโม, กีวี | กรอบ + ฉ่ำน้ำ, เต๋าตกเสียงเปียก |
| `soft` | ชีส, สบู่, ไข่ต้ม | มีดจมลงเนื้อนุ่ม ทึบ, เต๋าตกเสียงตุบ |
| `fluffy` | เค้ก | แทบไม่มีเสียง เคาะเขียงเบาๆ |
| `wax` | เทียน | ขูดสาก + ทึบ |
| `wood` | ไม้ | สับไม้มีเสียงก้องตัว + แตก, เต๋าเป็นไม้กระทบกัน |
| `stone` | หิน, ดวงจันทร์ | แกร๊ก: แตกกว้าง + เสียงแหลมก้อง + มีดกระทบหิน, เต๋าเป็นกรวดเด้ง 2–3 ที |
| `jelly` | วุ้น | หนึบ + บลุ๊บ, เต๋าเด้งดึ๋ง |
| `snap` | ช็อกโกแลต | หักดังเป๊าะ, เต๋าติ๊กเล็กๆ |
| `glass` | คริสตัล | กังวานแบบระฆังแก้ว, เศษแก้วกรุ๊งกริ๊ง |
| `rocky_planet` | โลก, ดาวอังคาร | ตูมทุ้มลึก + หินแตก, ฝนกรวด + เสียงครืน |
| `gas_giant` | ดาวพฤหัส, ดาวเสาร์ | มีดแหวกก๊าซ ฟึ่บ + เบสลึก, ลมอวกาศ |
| `ice_giant` | ดาวเนปจูน | ฟึ่บแบบก๊าซ + เต๋าน้ำแข็งกรุ๊งกริ๊ง |

ดนตรี: ของกินและของใช้ใช้ groove ห้องครัว (A minor, 148 BPM) ส่วนดาวเคราะห์และคริสตัลใช้ pad อวกาศ (96 BPM) และเสียงก้องยาวกว่า

ผลทดสอบ 14 วัตถุ: `media/slice-lab-test-A.jpg`, `media/slice-lab-test-B.jpg`; ชุดดาวเคราะห์ (earth, mars, jupiter, saturn, neptune, moon): `media/slice-lab-planets.jpg`

วัตถุวางกลางเขียง กล้องเริ่มที่วัตถุ แล้วค่อยๆ เลื่อนไปที่กองลูกเต๋าตอนหั่นเต๋า (`zoom` ใน URL ปรับระยะกล้อง ค่าเริ่มต้น 0.8)
