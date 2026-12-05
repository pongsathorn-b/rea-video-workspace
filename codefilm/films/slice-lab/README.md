# slice-lab: ทดสอบว่า engine หั่นวัตถุอะไรได้บ้าง

หน้าเดียว ใช้ได้กับทุกวัตถุ วัตถุหนึ่งชิ้น (`objects.js`) คือโค้ด 3 อย่าง:

- `sdf(x,y,z)`: รูปทรงแบบ signed distance (ข้างในติดลบ) ใช้สร้างผิวด้วย marching cubes และใช้ตัดสินว่าลูกเต๋าลูกไหนมีอยู่จริง
- `glsl`: `skinColor(p)` สีผิวนอก และ `fleshColor(p)` สีเนื้อข้างใน (ใช้กับหน้าตัดและลูกเต๋าทุกลูก)
- `look`: ค่าวัสดุ (roughness, clearcoat, transmission สำหรับของใส)

```bash
node engine/render.mjs films/slice-lab --query obj=cheese --prefix cheese --stills 0.1,1.8,4.7,7.9   # หั่น 1 รอบ
node engine/render.mjs films/slice-lab --query "obj=cheese&xsec=0.5" --prefix cheese_x --stills 3.4    # ภาพผ่าครึ่งดูข้างใน
```

พารามิเตอร์ใน URL: `obj`, `slices` (จำนวนครั้งที่หั่นขวาง), `res` (ความละเอียด marching cubes, ค่าเริ่มต้น 112), `xsec` (ความลึกที่ผ่า 0–1)

ผลทดสอบ 14 วัตถุ: `media/slice-lab-test-A.jpg`, `media/slice-lab-test-B.jpg`; ชุดดาวเคราะห์ (earth, mars, jupiter, saturn, neptune, moon): `media/slice-lab-planets.jpg`

วัตถุวางกลางเขียง กล้องเริ่มที่วัตถุ แล้วค่อยๆ เลื่อนไปที่กองลูกเต๋าตอนหั่นเต๋า (`zoom` ใน URL ปรับระยะกล้อง ค่าเริ่มต้น 0.8)
