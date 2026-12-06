#!/usr/bin/env python3
"""Writes script.json for giant-chase: ยักษ์ใหญ่ไล่ยักษ์เล็กยักษ์เล็กไล่ยักษ์ใหญ่, timed to the user's Suno song (song.mp3).

Measured (scripts/beat/analyse.py + words.py + analyse_song.py): 134.8 BPM, bar 1.780 s, first downbeat 0.74 s, B-flat minor.
This take opens on the vocal (no intro), so clip time = song time. The clip ends on bar 45 (79.06 s), after the fast x6 chant.

Song map (song bars; inferred from onsets + Whisper word stamps, the user should listen to check):
  0-3    0.1-6.6   the line x2 (2 bars each, rhythm on 16ths 0 1 6 8 10 12 16 22 24 26 from a pickup at 0.13)
  4-5    6.6-9.6   "Can you say it three times fast?"
  7-8   12.4-14.1  "Thai is easy, innit?"
  9-13  15.1-23.0  call and response: Giant? ยักษ์  Big? ใหญ่  Chase? ไล่  Small? เล็ก  ใหญ่... ไล่... Easy?   (light drums from bar 11)
  13-15 23.0-27.2  "Say it three times fast, go!"
  16-21 27.9-38.0  the line x3, same rhythm as the hook (light drums)
  21-22 38.2-39.5  "Gor Gai on the decks!"
  23-28 39.9-50.6  full drop (drums + bass): the line x3, 5 syllables a bar
  30-34 52.4-61.2  English verse (drums + bass from bar 31)
  35-38 61.3-68.3  bass out: the stumble (fail), "ไม่ใช่!" (~65.3) and the line once
  39-44 68.4-79.1  full beat: the line x6, one per bar (fast)
"""
import json, os

BPM = 134.8
BAR = 240 / BPM
STEP = BAR / 16
ORIGIN = 0.74
FPS, W, H = 30, 1080, 1920


def B(bar, step=0.0):
    return ORIGIN + (bar - 1) * BAR + step * STEP


CLIP1 = round(B(45), 3)
DURATION = CLIP1

here = os.path.dirname(os.path.abspath(__file__))
TIM = json.load(open(os.path.join(here, "song_timing.json")))
ONS = []
for t in TIM["onsets"]:                       # the onset detector doubles hard consonants: merge onsets closer than a 16th
    if not ONS or t - ONS[-1] > 0.095:
        ONS.append(t)

WORDS = [  # 10 syllables, one per word
    dict(rom="Yak", th="ยักษ์", en="Giant", syl=[0], sep=" "),
    dict(rom="yai", th="ใหญ่", en="Big", syl=[1], sep=" "),
    dict(rom="lai", th="ไล่", en="Chase", syl=[2], sep=" "),
    dict(rom="yak", th="ยักษ์", en="Giant", syl=[3], sep=" "),
    dict(rom="lek", th="เล็ก", en="Small", syl=[4], sep=", "),
    dict(rom="yak", th="ยักษ์", en="Giant", syl=[5], sep=" "),
    dict(rom="lek", th="เล็ก", en="Small", syl=[6], sep=" "),
    dict(rom="lai", th="ไล่", en="Chase", syl=[7], sep=" "),
    dict(rom="yak", th="ยักษ์", en="Giant", syl=[8], sep=" "),
    dict(rom="yai", th="ใหญ่", en="Big", syl=[9], sep="!"),
]
LINE_TH = "ยักษ์ใหญ่ไล่ยักษ์เล็กยักษ์เล็กไล่ยักษ์ใหญ่"   # always joined, no spaces
LINE_ROM = "Yak yai lai yak lek, yak lek lai yak yai!"
LINE_EN = "(the big giant chases the small giant, the small giant chases the big giant)"
NSYL = 10
TPL = [0, 1, 6, 8, 10, 12, 16, 22, 24, 26]   # the hook's rhythm in 16ths from the line's first syllable


def tpl_syl(s0):                              # hook rhythm from s0, each syllable snapped to a measured onset when one is near
    out = []
    for k in TPL:
        t = s0 + k * STEP
        near = min(ONS, key=lambda o: abs(o - t))
        out.append(round(near if abs(near - t) < 0.07 else t, 3))
    return out


RAW = TIM["onsets"]
FAST = [0.2, 2.0, 3.0, 3.9, 5.0, 5.8, 7.9, 11.0, 12.2, 14.0]   # the fast chant (bars 39-44): the same 16th steps every bar


def fast_syl(bar):
    out = []
    for k in FAST:
        t = B(bar, k)
        near = min(RAW, key=lambda o: abs(o - t))
        out.append(round(near if abs(near - t) < 0.06 else t, 3))
    return out


def ons_syl(t0, t1):                          # first N onsets in the window
    s = [t for t in ONS if t0 <= t < t1][:NSYL]
    while len(s) < NSYL:
        last = s[-1] if s else t0
        s.append(round(last + (t1 - last) / (NSYL + 1 - len(s)), 3))
    return s


lines, cards, chases = [], [], []


def sub(t0, t1, lid, **kw):
    lines.append(dict(id=lid, t0=round(max(t0, 0), 3), t1=round(t1, 3), **kw))


def thai(t0, t1, lid, syl, **kw):
    sub(t0, t1, lid, rom=LINE_ROM, th=LINE_TH, words=True, syl=syl, **kw)
    # the gag: big chases small until the 6th syllable (the second ยักษ์), then they turn and small chases big
    chases.append([round(syl[0] - 0.08, 3), syl[5], round(syl[9] + 0.3, 3)])


# ------------------------------------------------------------------ hook x2
thai(0.0, 3.6, "H1", tpl_syl(0.13))
thai(3.6, 6.75, "H2", tpl_syl(3.682), en=LINE_EN)
sub(6.75, 10.3, "Q1", rom="Can you say it 3x fast?", size=24, cta=True)
sub(12.2, 14.85, "E1", rom="Thai is easy, innit?")
# ------------------------------------------------------------------ call and response (question, answer) from Whisper word stamps
GLOSS = [(15.06, 16.12, 0), (17.18, 17.9, 1), (19.0, 20.13, 2), (20.5, 20.94, 4)]
for i, (q, a, w) in enumerate(GLOSS):
    nxt = GLOSS[i + 1][0] if i + 1 < len(GLOSS) else 21.3
    wd = WORDS[w]
    cards.append(dict(id=f"G{i}", t0=round(q - 0.12, 3), t1=round(nxt - 0.12, 3), q=wd["en"] + "?", rom=wd["rom"].capitalize(),
                      th=wd["th"], pop=a, who={0: "both", 1: "big", 2: "both", 4: "small"}[w]))
cards.append(dict(id="G4", t0=21.18, t1=23.0, q="Big? Chase?", rom="Yai ≠ Lai", th="ใหญ่ ≠ ไล่", pop=21.44, easy=22.55, who="both"))
sub(23.0, 26.65, "Q2", rom="Say it 3x fast...", size=22)
sub(26.65, 27.8, "Q3", rom="GO!", size=40, cta=True)
# ------------------------------------------------------------------ build-up: the line x3
for k, s0 in enumerate([27.877, 31.437, 34.997]):
    thai(s0 - 0.1, s0 + 3.45 if k < 2 else 38.05, f"B{k}", tpl_syl(s0), count=f"{k + 1}x")
sub(38.05, B(23) - 0.05, "TAG", rom="Gor Gai on the decks!", size=26, cta=True)
# ------------------------------------------------------------------ the drop: the line x3, 2 bars each
for k in range(3):
    t0, t1 = B(23 + 2 * k) - 0.05, B(25 + 2 * k) - 0.05
    thai(t0, t1, f"D{k}", ons_syl(t0, t1))
# ------------------------------------------------------------------ the verse (English), acted out by the giants
VERSE = [(53.2, 55.2, "Big giant stomping down the soi tonight"), (55.2, 56.8, "Little giant turns around, now he wants a fight"),
         (56.8, 59.05, "Big chase small, small chase big, round and round they go"), (59.05, 61.2, "Said it three times fast and my tongue lost the fight")]
for i, (a, b, txt) in enumerate(VERSE):
    sub(a, b, f"V{i}", rom=txt, size=18)
chases.append([53.35, 56.85, 59.1])
# ------------------------------------------------------------------ the fail: the stumble, the giants crash into each other
FAIL = [61.26, 65.2]
sub(61.26, 65.2, "F1", rom="Yak lai yai yak lek...?", th="ลิ้นพันกัน!", en="(tongue-tied!)", fail=True)
sub(65.2, 65.62, "N1", rom="NO!", th="ไม่ใช่!", size=30, cta=True)
thai(65.62, B(39) - 0.05, "R1", ons_syl(65.65, B(39) - 0.05))
# ------------------------------------------------------------------ the final chant: the line x6, one per bar, then "Your turn!"
for k in range(5):
    t0, t1 = B(39 + k) - 0.05, B(40 + k) - 0.05
    thai(t0, t1, f"C{k}", fast_syl(39 + k), count=f"{k + 1}x")
sub(B(44) - 0.05, CLIP1 + 0.1, "END", rom="Your turn! Say it 3x fast", th=LINE_TH, size=22, cta=True)
chases.append([round(B(44), 3), round(B(44, 8), 3), round(B(45) - 0.05, 3)])

# DJ poses (song = clip time)
POSES = [(0, 6.75, "idle", "happy"), (6.75, 10.3, "point", "happy"), (10.3, 12.2, "idle", "happy"), (12.2, 14.85, "shrug", "smug"),
         (14.85, 23.0, "idle", "happy"), (23.0, 26.65, "point", "smug"), (26.65, 27.8, "hype", "laugh")]
for k in range(3):
    POSES.append((27.8 + k * 3.56, 27.8 + (k + 1) * 3.56, "scratch", "smug"))
POSES.append((38.48, B(23), "hype", "laugh"))
for k in range(3):
    POSES.append((B(23 + 2 * k), B(25 + 2 * k), "hype" if k % 2 else "scratch", "laugh" if k % 2 else "smug"))
POSES += [(B(29), B(31), "scratch", "smug"), (B(31), 61.26, "idle", "happy"), (61.26, 65.2, "fail", "fail"), (65.2, B(39), "point", "shock")]
for k in range(5):
    POSES.append((B(39 + k), B(40 + k), "hype" if k % 2 else "scratch", "laugh" if k % 2 else "smug"))
POSES.append((B(44), CLIP1 + 1, "point", "happy"))
poses = [[round(a, 3), round(b, 3), p, f] for a, b, p, f in POSES]

SHOTS = [
    (0, 3.6, "S1_track"), (3.6, 6.75, "S2_low_big"), (6.75, 10.3, "S3_dj_cta"), (10.3, 14.85, "S4_wide_push"),
    (14.85, 18.55, "S5_big_face"), (18.55, 21.18, "S6_small_face"), (21.18, 23.0, "S7_two_faces"), (23.0, 27.8, "S8_dj_go"),
    (27.8, 31.35, "S9_track"), (31.35, 34.9, "S10_top"), (34.9, 38.05, "S11_low_track"), (38.05, B(23), "S12_dj_tag"),
    (B(23), B(25), "S13_wide_night"), (B(25), B(27), "S14_dj_hype"), (B(27), B(29), "S15_orbit"), (B(29), 53.2, "S16_dj_scratch"),
    (53.2, 56.8, "S17_crane"), (56.8, 59.05, "S18_track"), (59.05, 61.26, "S19_tongues"),
    (61.26, 63.1, "S20_bonk"), (63.1, 65.2, "S21_fail_dj"), (65.2, B(39), "S22_dj_point"),
    (B(39), B(41), "S23_track_fast"), (B(41), B(43), "S24_dj_hype"), (B(43), B(44), "S25_top_fast"), (B(44), CLIP1, "S26_your_turn"),
]
script = dict(bpm=BPM, bar=BAR, step=STEP, origin=ORIGIN, clip0=0.0, fps=FPS, width=W, height=H, duration=DURATION,
              shots=[dict(t0=round(a, 3), t1=round(b, 3), name=n) for a, b, n in SHOTS], words=WORDS, lines=lines, cards=cards,
              chases=sorted(chases), poses=poses, fail=FAIL, tongue=[59.1, 61.26],
              night=[[0, 0.25], [B(23) - 0.1, 0.25], [B(23), 1.0]],
              music=dict(drums=[[11, 22], [23, 29], [31, 52]], light=[[11, 22]], stop=[30, 30]),
              venv=TIM["env"], venv_fps=TIM["fps"])
json.dump(script, open(os.path.join(here, "script.json"), "w"), ensure_ascii=False, indent=1)
print(f"script.json: {DURATION}s, {len(lines)} lines, {len(cards)} cards, {len(chases)} chases")
for ln in lines:
    if ln.get("syl"):
        print(ln["id"], ln["syl"])
