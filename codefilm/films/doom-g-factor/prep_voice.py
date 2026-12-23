#!/usr/bin/env python3
"""Narration -> timeline.  Tightens the pauses of voice/s*.mp3, speeds the read up a little, and finds when every
subtitle phrase starts by matching phrase lengths (in syllables) to the real pauses of the recording.

    python3 prep_voice.py      # -> out/voice.wav + timeline.js (scenes + phrases; read by index.html and audio.py)
"""
import json, subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
SR, TEMPO, MAX_PAUSE, GAP, LEAD, TAIL = 48000, 1.2, 0.17, 0.32, 0.25, 1.9

# (subtitle, syllables spoken)
SCRIPT = [
  [('ใน *Avengers: Doomsday*', 6), ('มีคนตาดีสังเกตว่า', 7), ('Doom เขียนเลข *2.0024*', 9), ('ถึง *2 ครั้ง*', 3),
   ('คนทั่วไปอาจมองผ่าน', 6), ('แต่สำหรับนักฟิสิกส์', 6), ('เลขนี้*ผิดระดับจักรวาล!*', 8)],
  [('เลขนี้เกือบตรงกับ|*ค่า g ของอิเล็กตรอน*', 11), ('ซึ่งบอกว่าอิเล็กตรอน|เป็น*แม่เหล็กจิ๋ว*ที่แรงแค่ไหน', 14),
   ('เมื่อเทียบกับสปินของมัน', 7), ('แต่ค่าจริงปัดแล้วต้องลงท้ายด้วย|*23* ไม่ใช่ 24', 15)],
  [('ย้อนไปปี 1928', 10), ('Paul Dirac ทำนายว่า', 6), ('ค่า g ต้องเท่ากับ *2 เป๊ะ ๆ*', 8)],
  [('แต่ที่ว่าง ไม่ได้ว่างจริง', 7), ('อิเล็กตรอนปล่อยและดูดกลืน|*โฟตอนเสมือน*ตลอดเวลา', 15),
   ('ค่า g เลยถูกดันให้|*เกิน 2* มานิดเดียว', 11), ('ปี 1948 Julian Schwinger', 12),
   ('คำนวณส่วนเกินนี้ได้', 6), ('จนสูตรถูกสลักไว้|บน*หลุมศพ*ของเขา', 11)],
  [('แล้ววัดยังไง?', 4), ('ขังอิเล็กตรอนแค่*ตัวเดียว*', 7), ('แช่เย็นจนเกือบถึง*ศูนย์สัมบูรณ์*', 8),
   ('แล้วเทียบความถี่ที่มันวิ่งวน', 8), ('กับความถี่ที่สปินหมุนควง', 8), ('ได้ค่าละเอียดถึง|ทศนิยมราว *12 ตำแหน่ง*', 14)],
  [('เลขของ Doom เพี้ยนไป|ไม่ถึง *1 ในหมื่น*', 10), ('ฟังดูนิดเดียว', 4),
   ('แต่มันใหญ่กว่า|ความคลาดเคลื่อนของการทดลอง', 11), ('กว่า *200 ล้านเท่า!*', 5)],
  [('ถ้าหนังจงใจล่ะ?', 5), ('ข้อแรก *แรงแม่เหล็กไฟฟ้า*|ในจักรวาลนั้นอาจต่างจากของเรา', 17),
   ('แต่ถ้าเป็นแบบนั้น', 5), ('*เคมี*กับ*ดวงดาว*|ก็ควรเพี้ยนไปด้วย', 10), ('อีกข้อที่เข้ากับหนังมากกว่า', 8),
   ('คือมี*อนุภาคหรือแรงลึกลับ*|ซ่อนอยู่', 11), ('ทุกอย่างดูปกติ', 6), ('แต่ทิ้ง*รอยนิ้วมือ*ไว้ที่|ทศนิยมตำแหน่งที่ 4', 15)],
  [('ทั้งหมดนี้ยังเป็นแค่|*ทฤษฎีแฟนหนัง*นะครับ', 13), ('แต่ถ้าสุดท้าย|ทีมพร็อพแค่*จำเลขผิด*', 10),
   ('ก็ถือว่าเราได้|*เรียนควอนตัมฟรี!*', 9)],
]


# boundaries checked by ear-independent evidence (the /s/ bursts of สองร้อย and สุดท้าย): (scene, phrase) -> seconds into the scene's audio
FIX = {(5, 1): 1.91, (5, 2): 2.61, (5, 3): 4.96, (7, 1): 2.01}


def load(f, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', str(f)] + (['-af', af] if af else []) + ['-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.float32).copy()


def pauses(x, thr_db=-38, mind=0.07):
    h = SR // 200
    e = np.sqrt(np.convolve(x ** 2, np.ones(h * 3) / (h * 3), 'same'))[::h]
    q = e < 10 ** (thr_db / 20)
    out, i = [], 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if (j - i) * h / SR >= mind: out.append((i * h, min(j * h, len(x))))
            i = j
        else: i += 1
    return out


def tighten(x):
    ps = pauses(x)
    a = ps[0][1] if ps and ps[0][0] == 0 else 0
    b = ps[-1][0] if ps and ps[-1][1] >= len(x) - SR // 50 else len(x)
    a, b = max(0, a - int(.03 * SR)), min(len(x), b + int(.09 * SR))
    keep, cur, m = [], a, int(MAX_PAUSE * TEMPO * SR / 2)
    for s, e in ps:
        if s <= a or e >= b or e - s <= 2 * m: continue
        keep.append(x[cur:s + m]); cur = e - m
    keep.append(x[cur:b])
    f = int(.004 * SR)
    for k in keep: k[:f] *= np.linspace(0, 1, f); k[-f:] *= np.linspace(1, 0, f)
    return np.concatenate(keep)


def align(x, phrases):
    """Pick one pause per phrase boundary so that phrase durations fit their syllable counts (dynamic programming)."""
    ps = [(s, e) for s, e in pauses(x, mind=.05) if s > .15 * SR and e < len(x) - .15 * SR]
    n = len(phrases); syl = np.array([p[1] for p in phrases], float); rate = len(x) / SR / syl.sum()
    ends = [s / SR for s, _ in ps] + [len(x) / SR]; starts = [0.] + [e / SR for _, e in ps]
    best = {(-1): (0., [])}
    for i in range(n):
        new = {}
        for j, (c, path) in best.items():
            for k in range(j + 1, len(ends)):
                if (i == n - 1) != (k == len(ends) - 1): continue
                d = ends[k] - starts[j + 1]
                gap = (ps[k][1] - ps[k][0]) / SR if k < len(ps) else 1
                cost = c + (d - syl[i] * rate) ** 2 / (syl[i] * rate) - .25 * min(gap, .2)
                if k not in new or cost < new[k][0]: new[k] = (cost, path + [starts[j + 1]])
        best = new
    return next(iter(best.values()))[1]


t, scenes, track = LEAD, [], [np.zeros(int(LEAD * SR), np.float32)]
for i, phrases in enumerate(SCRIPT):
    raw = tighten(load(HERE / f'voice/s{i+1}.mp3'))
    wavfile.write(OUT / 'tmp.wav', SR, raw)
    x = load(OUT / 'tmp.wav', f'atempo={TEMPO}')
    st = [FIX.get((i, k), v) for k, v in enumerate(align(x, phrases))]; d = len(x) / SR
    ph = [{'t': round(t + s, 3), 'end': round(t + (st[k + 1] if k + 1 < len(st) else d), 3), 'text': phrases[k][0], 'syl': phrases[k][1]} for k, s in enumerate(st)]
    scenes.append({'start': 0 if i == 0 else round(t - GAP / 2, 3), 'phrases': ph})
    track += [x, np.zeros(int(GAP * SR), np.float32)]; t += len(x) / SR + int(GAP * SR) / SR
dur = round((t - GAP + TAIL) * 30) / 30
for a, b in zip(scenes, scenes[1:]): a['end'] = b['start']
scenes[-1]['end'] = dur
v = np.concatenate(track); v = np.pad(v, (0, max(0, int(dur * SR) - len(v))))[:int(dur * SR)]
wavfile.write(OUT / 'voice.wav', SR, v); (OUT / 'tmp.wav').unlink()
(HERE / 'timeline.js').write_text('window.TL = ' + json.dumps({'duration': dur, 'fps': 30, 'width': 1080, 'height': 1920, 'scenes': scenes}, ensure_ascii=False, indent=1) + ';\n')
for s in scenes:
    print(f"--- {s['start']:.2f}-{s['end']:.2f}")
    for p in s['phrases']: print(f"  {p['t']:6.2f} {p['end']-p['t']:5.2f}s {p['syl']/(p['end']-p['t']):4.1f} syl/s  {p['text']}")
print('duration', dur)
