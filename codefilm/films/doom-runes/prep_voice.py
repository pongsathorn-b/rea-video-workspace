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
SR, TEMPO, MAX_PAUSE, GAP, LEAD, TAIL = 48000, 1.2, 0.17, 0.32, 0.25, 2.8

# (subtitle, syllables spoken)
SCRIPT = [
  [('*ปมแค้นของ Doom*', 4), ('ใน *Avengers: Doomsday*', 6), ('ถูกปักไว้บนเสื้อของ', 6), ('*Robert Downey Jr.*', 6),
   ('เกือบ *5 เดือน*ก่อนหนังฉาย', 7), ('แต่มันถูกเขียนเป็น*รหัสลับ!*', 8)],
  [('เดือนมิถุนายน ที่ลอนดอน', 8), ('มีการแจกกาแฟชื่อ|*Dom Latveria*', 10), ('บนถุงมีชื่อ*ภาษาอังกฤษ*', 8), ('คู่กับ*อักษรรูน*ประหลาด', 7),
   ('นั่นแหละคือ*กุญแจ*', 5), ('หลักการเดียวกับ|*ศิลาโรเซตตา*เลย', 10)],
  [('แต่กุญแจมี*ไม่ครบ*ทุกตัว', 8), ('บนเสื้อมีคำ *3 ตัวอักษร*', 8), ('ขึ้นต้นด้วย *T*', 4), ('ลงท้ายด้วย *E*', 4),
   ('ตรงกลางเลยน่าจะเป็น *H*', 7), ('ได้คำว่า *THE!*', 4)],
  [('วิชาถอดรหัสแบบนี้|เก่ากว่า*พันปี*', 11), ('*อัลคินดี*|นักปราชญ์แห่งแบกแดด', 8), ('สอนให้นับว่าตัวไหน|*โผล่บ่อยที่สุด*', 10),
   ('อย่างภาษาอังกฤษคือตัว *E*', 8), ('แต่บนเสื้อตัวนี้|ดันเป็นตัว *O*', 9), ('เพราะข้อความมัน*สั้นเกินไป*', 7)],
  [('พอถอดออกมา', 4), ('กระเป๋าสองข้างเขียนว่า', 6), ('*ความยุติธรรม*', 4), ('กับ *การแก้แค้น*', 4), ('ปกเสื้อแปลว่า', 4),
   ('*ไม่มีอะไรรับประกัน|วันพรุ่งนี้*', 10)],
  [('ส่วนแขนเสื้อแปลว่า', 5), ('*ผู้ชนะได้ทุกอย่างไป*', 7), ('ซึ่งคำว่า “ผู้ชนะ”|หรือ *Victor*', 9), ('ก็คือ*ชื่อจริงของ Doom!*', 6)],
  [('แต่ที่เด็ดสุดอยู่บน*รองเท้า*', 8), ('ใครยังไม่ดูหนัง|*หยุดตรงนี้ก่อน!*', 9), ('คำนั้นคือ *Valeria*', 6), ('ตอนนั้นหลายคนเดาว่า|เป็น*ลูกสาวของ Reed*', 11),
   ('แต่ในหนัง เธอคือ|*ภรรยาที่ตายไปของ Doom*', 13), ('และเป็น*ต้นเหตุ*ของ|การแก้แค้นทั้งหมด', 10)],
  [('แต่ยังเหลืออีก*หนึ่งคำ*', 6), ('ปักอยู่ตรง*หัวใจ*', 5), ('รู้แค่ว่ามีตัว *L* กับตัว *O*', 9), ('และยังไม่มีคำตอบ|ที่ยืนยันได้', 10),
   ('คุณคิดว่า Doom เขียนอะไรไว้|*ตรงหัวใจ*ครับ?', 12)],
]


# boundaries found by time-warping a second, slower reading of the same phrases onto the narration: (scene, phrase) -> seconds
FIX = {(0, 1): 1.60, (0, 2): 3.93, (0, 3): 5.29, (0, 4): 7.05, (0, 5): 8.29, (2, 5): 8.68, (3, 5): 8.80}
HOLD = {(6, 2): 1.1}                      # silence added before a phrase: time to leave before the spoiler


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
    st = [FIX.get((i, k), v) for k, v in enumerate(align(x, phrases))]
    for (a, k), h in HOLD.items():
        if a == i:
            c = int((st[k] - .03) * SR); x = np.concatenate([x[:c], np.zeros(int(h * SR), np.float32), x[c:]]); st = st[:k] + [v + h for v in st[k:]]
    d = len(x) / SR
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
