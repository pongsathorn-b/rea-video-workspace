#!/usr/bin/env python3
"""Writes script.json, the one timeline index.html reads, measured from the Suno song (song.mp3, the first 62.94 s).

The song: 135.2 BPM, bar 1.775 s, first downbeat 0.82 s, B-flat minor (scripts/beat/analyse.py on song.mp3).
Song bar n starts at B(n) = 0.82 + (n - 1) * 1.775. Times of the words come from Whisper word stamps on the Demucs
vocal stem (English words) and from song_timing.json (vocal onsets: one per Thai syllable, written by analyse_song.py).

Song map used for the clip (bars are song bars):
   0.00- 6.3  hook x2, no drums           ทหารถือปืนแบกปูนไปโบกตึก (pickup 0.24 s, 9 syllables each)
   6.3 -11.3  "Can you say it three times fast?"
  11.47       light drums in;  12.6-14.4 "Thai is easy, innit?"
  15.4 -28.0  call and response: Soldier? ทหาร ... Building? ตึก, then ปืน ปูน Easy?
  28.0 -30.2  Suno's own stutter (E-e-e... B-b-b...), drums stop at bar 17 (29.22)
  30.2 -34.8  "Say it three times fast... Go!"
  35.6 -46.3  the line x3 (one per 2 bars, 9 onsets each); bar 21 (36.32) one bar of drums + bass; drums back at bar 25
  47.0 -50.5  "Three times fast!" build
  50.52       DROP (bar 29): the line again (51.0-53.7), "Three times fast!" (56.2), the line (58.1-60.8)
  62.94       bar 36: the beat stops -> the clip ends here
"""
import json, os

BPM = 135.2
BAR = 240 / BPM
STEP = BAR / 16
ORIGIN = 0.82
FPS, W, H = 30, 1080, 1920
END_BAR = 36
DURATION = round(ORIGIN + (END_BAR - 1) * BAR, 3)          # 62.94


def B(bar, step=0.0):
    return round(ORIGIN + (bar - 1) * BAR + step * STEP, 4)


here = os.path.dirname(os.path.abspath(__file__))
TIM = json.load(open(os.path.join(here, "song_timing.json")))
ONS = TIM["onsets"]

WORDS = [  # word -> syllable indexes, for the karaoke highlight and the gloss cards
    dict(rom="Tha-haan", th="ทหาร", en="Soldier", syl=[0, 1]),
    dict(rom="thue", th="ถือ", en="Hold", syl=[2]),
    dict(rom="puen", th="ปืน", en="Gun", syl=[3]),
    dict(rom="baek", th="แบก", en="Carry", syl=[4]),
    dict(rom="puun", th="ปูน", en="Cement", syl=[5]),
    dict(rom="pai", th="ไป", en="Go", syl=[6]),
    dict(rom="bok", th="โบก", en="Plaster", syl=[7]),
    dict(rom="tuek", th="ตึก", en="Building", syl=[8]),
]
LINE_ROM = "Tha-haan thue puen, baek puun pai bok tuek!"
LINE_TH = "ทหารถือปืนแบกปูนไปโบกตึก"            # always written joined, no spaces
LINE_EN = "(a soldier holds a gun, carries cement to plaster a building)"


def nine(t0, t1):
    """The 9 syllable times of a sung Thai line: the first 9 vocal onsets in [t0, t1), padded evenly if fewer."""
    s = [t for t in ONS if t0 <= t < t1][:9]
    while len(s) < 9:
        last = s[-1] if s else t0
        s.append(round(last + (t1 - last) / (10 - len(s)), 3))
    return s


lines, cards, sing = [], [], []


def sub(t0, t1, lid, **kw):
    lines.append(dict(id=lid, t0=round(t0, 3), t1=round(t1, 3), **kw))


def thai(t0, t1, lid, win, **kw):
    sub(t0, t1, lid, rom=LINE_ROM, th=LINE_TH, words=True, syl=nine(*win), **kw)


# ------------------------------------------------------------------ subtitles and cards
thai(0.0, 3.55, "H1", (0.15, 3.3))
thai(3.55, 6.35, "H2", (3.6, 6.4), en=LINE_EN)
sub(6.35, 11.3, "Q1", rom="Can you say it 3x fast?", size=24, cta=True)
sub(12.45, 14.95, "E1", rom="Thai is easy, innit?")
# call and response: (question time, answer time) from Whisper word stamps
GLOSS = [(15.40, 16.90), (17.12, 18.10), (18.80, 19.56), (20.20, 20.96), (21.48, 22.16), (22.62, 22.95), (23.68, 24.40), (25.30, 26.00)]
for i, ((q, a), wd) in enumerate(zip(GLOSS, WORDS)):
    nxt = GLOSS[i + 1][0] if i + 1 < len(GLOSS) else 26.40
    cards.append(dict(id=f"G{i}", t0=round(q - 0.12, 3), t1=round(nxt - 0.12, 3), q=wd["en"] + "?", rom=wd["rom"], th=wd["th"], pop=a))
    sing += [[q - 0.15, a - 0.1, "nok"], [a - 0.1, nxt - 0.15, "bam"]]
cards.append(dict(id="G8", t0=26.28, t1=28.0, q="Gun? Cement?", rom="Puen ≠ Puun", th="ปืน ≠ ปูน", pop=26.85, easy=27.6))
sing += [[26.28, 28.0, "bam"]]
sub(28.0, 30.2, "F1", rom="Tha-ha-ha... b-b-b-b...?", th="ลิ้นพันกัน!", en="(tongue-tied!)", fail=True)
sub(30.2, 33.55, "Q2", rom="Say it three times fast...")
sub(33.55, 35.5, "Q3", rom="GO!", size=40, cta=True)
for k, (t0, t1) in enumerate([(35.5, 39.15), (39.15, 42.7), (42.7, 46.4)]):
    thai(t0, t1, f"C{k}", (t0, t1), count=f"{k + 1}x")
sub(46.97, 50.4, "B1", rom="Three times fast!", size=26, cta=True)
thai(50.52, 55.85, "D1", (50.9, 54.0), count="DROP")
sub(55.85, 57.62, "D2", rom="Three times fast!", size=26, cta=True)
thai(57.62, 61.1, "D3", (57.9, 61.0))
sub(61.1, DURATION + 0.1, "END", rom="Your turn! Say it 3x fast", th=LINE_TH, size=22, cta=True)

# who sings when (mouths follow the vocal loudness of the song while their span is on)
sing = [[0, 6.35, "nok"], [6.35, 15.2, "bam"]] + sing + [[28.0, 30.2, "nok"], [30.2, 35.5, "bam"], [35.5, DURATION + 1, "both"]]

# ------------------------------------------------------------------ the soldier's plaster strokes
# beats 2 and 4 while the chant gets going (bars 25-28), then every beat in the drop until the wall is done (32 patches)
STROKES = [B(b, st) for b in range(25, 29) for st in (4, 12)]
STROKES += [B(b, st) for b in range(29, 35) for st in (0, 4, 8, 12)]
STROKES = STROKES[:32]

# ------------------------------------------------------------------ shots: cuts on bar lines (S2 cuts between the two hook lines)
SHOTS = [
    (0.0, 3.55, "S1_soldier_track"),
    (3.55, B(4), "S2_reveal"),
    (B(4), B(7), "S3_bam_cta"),
    (B(7), B(13), "S4_two_shot"),
    (B(13), B(16), "S5_gloss_low"),
    (B(16), B(18), "S6_fail_closeup"),
    (B(18), B(21), "S7_bam_challenge"),
    (B(21), B(23), "S8_chant_march"),
    (B(23), B(25), "S9_chant_hosts"),
    (B(25), B(27), "S10_chant_wall"),
    (B(27), B(29), "S11_build"),
    (B(29), B(32), "S12_drop_orbit"),
    (B(32), B(34), "S13_drop_dance"),
    (B(34), DURATION, "S14_outro"),
]
script = dict(bpm=BPM, bar=BAR, step=STEP, origin=ORIGIN, fps=FPS, width=W, height=H, duration=DURATION,
              shots=[dict(t0=round(a, 4), t1=round(b, 4), name=n) for a, b, n in SHOTS],
              words=WORDS, lines=lines, cards=cards, sing=[[round(a, 3), round(b, 3), w] for a, b, w in sing],
              strokes=[round(s, 4) for s in STROKES],
              # song bars with drums (groove of the hosts): light kit 7-10, full 11-16, one hit bar 21, back from 25, drop 29-35
              music=dict(drums=[[7, 16], [21, 21], [25, 35]], light=[[7, 10]], drop=[29, 35], stop=[17, 20]),
              venv=TIM["env"], venv_fps=TIM["fps"])
json.dump(script, open(os.path.join(here, "script.json"), "w"), ensure_ascii=False, indent=1)
print(f"script.json: {DURATION}s, {len(lines)} lines, {len(cards)} cards, {len(STROKES)} strokes")
for ln in lines:
    if ln.get("syl"):
        print(ln["id"], ln["syl"])
