# ตัวละครประจำช่อง

## DJ Gor Gai (ดีเจ ก.ไก่)

ไก่ตัวผู้ voxel ดีเจประจำช่อง ต้องโผล่ทุกคลิป ทำจากโค้ดล้วน (`gorgai.js`)
ดูภาพรวมทั้งตัวได้ที่ `media/dj-gorgai-sheet.png` และคลิปเปิดตัวที่ `media/dj-gorgai-intro.mp4`

**ทำไมต้องเป็นไก่:** ก ไก่ คือตัวอักษรตัวแรกที่เด็กไทยทุกคนเรียน ช่องเราก็สอนไทยผ่านประโยคยาก ๆ เลยเท่ากับ "บทเรียนแรก" ของทุกคลิป
หน้าตาก็ต่างจากพิธีกรคนในช่องต้นฉบับชัดเจน เห็น thumbnail แล้วจำได้ทันที

**นิสัย:** ดีเจไก่สายลอนดอน-ไทย มั่นใจเกินเหตุ ("Thai is easy, innit?") แต่ลิ้นพันกับประโยคที่ตัวเองเปิดทุกครั้ง

**จุดจำ (ห้ามเปลี่ยน):**
- หงอนแดงทรงโมฮอว์ก + หูฟังสีเขียวมิ้นต์
- เสื้อแทร็กสีชมพูแถบขาว + สร้อยทองจี้ "ก"
- แว่นทองเกยหน้าผาก (ลงมาใส่เวลาเท่)
- ผงกหัวแบบไก่ทุกจังหวะ (หัวพุ่งไปข้างหน้าตอนลงบีต)
- เด็ค DJ มีป้ายไฟ "ก GOR GAI ON THE DECKS" และพวงมาลัยห้อย
- **ไม่มีป้ายนีออน "ก.ไก่" ลอยเหนือหัว** ในคลิปตอนใหม่ (เริ่มหลัง bowl-flip): ชื่อ DJ อยู่ที่หน้าเด็คพอแล้ว
- ตอนพลาด: ขนพองฟู ปีกห้อย หงอนพับ

**สี:** ขน `#fdfaf3`, หงอน `#e8423a`, ปาก/ขา `#ffb52e`, เสื้อ `#ff4fa3`, หูฟัง `#20c4b4`, ทอง `#ffd23f`, หาง `#1fb5a3` `#2c3c94` `#1b1726`

**สูตรทุกคลิป:**
1. hook: ยืนที่เด็ค หรือโผล่ในช็อตแรก
2. drop: สแครช + ผงกหัว (`pose: 'scratch'`)
3. ช็อตพลาด: ขนพอง (`pose: 'fail', face: 'fail'`)
4. ปิดคลิป: ชี้ปีกมาที่กล้อง "Your turn!" (`pose: 'point'`) และขึ้นปกด้วย

**ใช้ในหนัง:**
```js
import { makeGorGai, poseGorGai, makeDecks, animateDecks } from '../../characters/gorgai.js';
const G = makeGorGai(scene);                 // สูงราว 2.3 หน่วย ใกล้ ๆ กับนก/แบม
const D = makeDecks(scene); D.root.position.set(0, 0, 0.62);
// ใน seek(t):
poseGorGai(G, { beat: (t - origin) / beatLen, groove: 1, pose: 'scratch', face: 'smug', mouth: venv(t), shades: 0 });
animateDecks(D, t, (t - origin) / beatLen);
```
poses: `idle` `scratch` `point` `hype` `shrug` `fail` · faces: `happy` `smug` `shock` `fail` `laugh` · `shades` 0..1 · `mouth` 0..1

**เสียงประจำตัว (ใส่ใน Suno style):** `rooster crow sample chopped into the drop` ให้เสียงไก่ขันเป็นเสียงประจำตอน drop ทุกเพลง
และใส่ `(Gor Gai on the decks!)` ตรงท่อน `[Drop]` (เพลงต้องเปิดด้วย hook เสมอ ห้ามมีอะไรนำหน้า)
