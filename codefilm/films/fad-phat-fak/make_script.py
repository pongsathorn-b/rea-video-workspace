#!/usr/bin/env python3
"""Writes script.json for fad-phat-fak: เช้าฟาดผัดฟักเย็นฟาดฟักผัด, timed to the user's Suno song (song.mp3).

Measured (scripts/beat/analyse.py + words.py + analyse_song.py): 135.8 BPM, bar 1.767 s, first downbeat 0.87 s, A#/B-flat major.
This take opens on the vocal (no intro), so clip time = song time. The clip ends on bar 53 (92.77 s), right after "Your turn, say it three times fast".
The vocal is a steady 8th-note chant (8 syllables = exactly one bar), so karaoke times come from the bar grid snapped to measured onsets.

Song map (song seconds; inferred from onsets + Whisper English word stamps + stem loudness, the user should listen to check):
   0.2-5.5   the line x3 (one bar each, light drums)
   5.5-9.4   "Can you say it three times fast?" (slow)
  13.2-14.3  "Easy-peasy, right?"
  16.9-27.6  call and response, no drums: What do I do? ฟาด / When? เช้า / What do I stir-fry? ฟัก / And at night? เย็น / ผัดฟัก... ฟักผัด... Careful!
  27.7-29.1  "Faster now! Go!"
  29.2-41.5  full drop (drums + bass): the line x6, one bar each
  41.6-43.3  "Gor Gai on the decks!"
  43.3-50.4  instrumental drop (the DJ), chopped ad-libs
  52.7-64.5  English verse (4 lines)
  64.5-69.7  beat stops: the stumble, then "ไม่ใช่!" (~68)
  69.8-78.6  the line x5, one per bar, drums back from 73.3
  78.6-88.4  the hook again (slower, held syllables)
  88.4-92.8  "Your turn, say it three times fast"
"""
import json, os

BPM = 135.8
BAR = 240 / BPM
STEP = BAR / 16
ORIGIN = 0.87
FPS, W, H = 30, 1080, 1920


def B(bar, step=0.0):
    return ORIGIN + (bar - 1) * BAR + step * STEP


CLIP1 = round(B(53), 3)
DURATION = CLIP1

here = os.path.dirname(os.path.abspath(__file__))
TIM = json.load(open(os.path.join(here, "song_timing.json")))
ONS = []
for t in TIM["onsets"]:                       # the onset detector doubles hard consonants: merge onsets closer than 95 ms
    if not ONS or t - ONS[-1] > 0.095:
        ONS.append(t)

WORDS = [  # 8 syllables, one per word
    dict(rom="Chao", th="เช้า", en="Morning", syl=[0], sep=" "),
    dict(rom="faat", th="ฟาด", en="Smash", syl=[1], sep=" "),
    dict(rom="phat", th="ผัด", en="Stir-fry", syl=[2], sep=" "),
    dict(rom="fak", th="ฟัก", en="Gourd", syl=[3], sep=", "),
    dict(rom="yen", th="เย็น", en="Evening", syl=[4], sep=" "),
    dict(rom="faat", th="ฟาด", en="Smash", syl=[5], sep=" "),
    dict(rom="fak", th="ฟัก", en="Gourd", syl=[6], sep=" "),
    dict(rom="phat", th="ผัด", en="Stir-fry", syl=[7], sep="!"),
]
LINE_TH = "เช้าฟาดผัดฟักเย็นฟาดฟักผัด"   # always joined, no spaces
LINE_ROM = "Chao faat phat fak, yen faat fak phat!"
LINE_EN = "(morning I smash stir-fried gourd, evening I smash gourd stir-fry)"
NSYL = 8


def grid_syl(s0):                             # 8th-note grid from the line's first syllable, each syllable snapped to a measured onset when one is near
    out = []
    for i in range(NSYL):
        t = s0 + i * BAR / 8
        near = min(ONS, key=lambda o: abs(o - t))
        out.append(round(near if abs(near - t) < 0.07 else t, 3))
    return out


def ons_syl(t0, t1):                          # first N onsets in the window (for the slow, held final hook)
    s = [t for t in ONS if t0 <= t < t1][:NSYL]
    while len(s) < NSYL:
        last = s[-1] if s else t0
        s.append(round(last + (t1 - last) / (NSYL + 1 - len(s)), 3))
    return s


lines, cards, chases, night = [], [], [], [[0.0, 0.0]]


def sub(t0, t1, lid, **kw):
    lines.append(dict(id=lid, t0=round(max(t0, 0), 3), t1=round(t1, 3), **kw))


def thai(t0, t1, lid, syl, sky=False, **kw):
    sub(t0, t1, lid, rom=LINE_ROM, th=LINE_TH, words=True, syl=syl, **kw)
    # the gag: the auntie chases the gourd until เย็น (5th syllable, evening), then the gourd turns and chases the auntie (ฟักผัด)
    chases.append([round(syl[0] - 0.02, 3), syl[4], round(syl[7] + 0.2, 3)])
    if sky:                                   # morning (day) until เย็น, then dusk
        night.append([round(syl[0] - 0.1, 3), 0.0])
        night.append([round(syl[4] - 0.05, 3), 0.55])


# ------------------------------------------------------------------ hook x3 (one bar each)
HOOK = [0.23, 0.23 + BAR, 0.23 + 2 * BAR]
for k, s0 in enumerate(HOOK):
    thai(s0 - 0.23 if k == 0 else s0 - 0.12, s0 + BAR - 0.12 if k < 2 else 5.5, f"H{k}", grid_syl(s0), sky=True,
         **(dict(en=LINE_EN) if k == 1 else {}))
sub(5.5, 9.45, "Q1", rom="Can you say it 3x fast?", size=24, cta=True)
sub(13.1, 14.7, "E1", rom="Easy-peasy, right?")
# ------------------------------------------------------------------ call and response (question time, answer time) from Whisper word stamps
CR = [  # q, answer, question text, rom, th, english, sky
    (16.86, 18.42, "What do I do?", "Faat", "ฟาด", None),
    (18.86, 19.48, "When?", "Chao", "เช้า", 0.0),
    (20.16, 22.30, "What do I stir-fry?", "Fak", "ฟัก", None),
    (22.74, 23.80, "And at night?", "Yen", "เย็น", 0.6),
]
for i, (q, a, qt, rom, th, sk) in enumerate(CR):
    nxt = CR[i + 1][0] if i + 1 < len(CR) else 24.62
    cards.append(dict(id=f"G{i}", t0=round(q - 0.12, 3), t1=round(nxt - 0.12, 3), q=qt, rom=rom, th=th, pop=a))
    if sk is not None:
        night.append([a, sk])
cards.append(dict(id="G4", t0=24.56, t1=27.55, q="Flip the gourd...", rom="Phat-fak ≠ Fak-phat", th="ผัดฟัก ≠ ฟักผัด", pop=24.95, alt="Careful!", altt=26.92, sz=0.62))
sub(27.62, 29.15, "Q3", rom="Faster now... GO!", size=26, cta=True)
# ------------------------------------------------------------------ the drop: the line x6, one bar each, full night
night.append([29.1, 1.0])
DROP0 = 29.22
for k in range(6):
    s0 = DROP0 + k * BAR
    thai(s0 - 0.12, s0 + BAR - 0.12, f"D{k}", grid_syl(s0), count=f"{k + 1}x")
sub(41.5, 43.3, "TAG", rom="Gor Gai on the decks!", size=26, cta=True)
chases.append([43.5, 47.0, 50.3])
# ------------------------------------------------------------------ the verse (English), acted out by the two
VERSE = [(55.0, 58.3, "Street food queen with a sizzling pan"), (58.3, 60.2, "Gourd in the wok, I'm the hungry man"),
         (60.2, 62.0, "Morning, evening, orders getting wild"), (62.0, 64.5, "Spatula spinning, my tongue got tied")]
for i, (a, b, txt) in enumerate(VERSE):
    sub(a, b, f"V{i}", rom=txt, size=18)
chases += [[55.0, 56.7, 58.3], [58.3, 60.0, 62.0], [62.0, 63.2, 64.45]]
# ------------------------------------------------------------------ the fail: the swapped line, the two crash into each other
FAIL = [64.6, 68.0]
sub(64.6, 68.0, "F1", rom="Chao faat fak phat...? Yen faat phat fak...?", th="ลิ้นพันกัน!", en="(swapped it!)", fail=True)
sub(68.0, 69.7, "N1", rom="NO!", th="ไม่ใช่!", size=30, cta=True)
# ------------------------------------------------------------------ the line x5, one bar each, drums back from bar 42
Z0 = 69.78
for k in range(5):
    s0 = Z0 + k * BAR
    thai(s0 - 0.12, s0 + BAR - 0.12, f"Z{k}", grid_syl(s0), count=f"{k + 1}x")
# ------------------------------------------------------------------ the hook again: slower, held syllables
for k, (w0, w1) in enumerate([(78.62, 83.4), (83.4, 85.45), (85.45, 88.4)]):
    thai(w0 - 0.04, w1 - 0.04, f"E{k}", ons_syl(w0, w1), sky=True)
sub(88.4, CLIP1 + 0.1, "END", rom="Your turn! Say it 3x fast", th=LINE_TH, size=22, cta=True)
chases.append([88.4, 90.0, 92.6])

# DJ poses (song = clip time)
POSES = [(0, 5.5, "idle", "happy"), (5.5, 9.45, "point", "happy"), (9.45, 13.1, "idle", "happy"), (13.1, 14.7, "shrug", "smug"),
         (14.7, 27.62, "idle", "happy"), (27.62, 29.22, "hype", "laugh")]
for k in range(6):
    POSES.append((DROP0 + k * BAR, DROP0 + (k + 1) * BAR, "hype" if k % 2 else "scratch", "laugh" if k % 2 else "smug"))
POSES += [(41.5, 43.3, "hype", "laugh"), (43.3, 46.8, "scratch", "smug"), (46.8, 50.4, "hype", "laugh"), (50.4, 55.0, "scratch", "smug"),
          (55.0, 64.6, "idle", "happy"), (64.6, 68.0, "fail", "fail"), (68.0, 69.78, "point", "shock")]
for k in range(5):
    POSES.append((Z0 + k * BAR, Z0 + (k + 1) * BAR, "hype" if k % 2 else "scratch", "laugh" if k % 2 else "smug"))
POSES += [(78.62, 85.45, "scratch", "smug"), (85.45, 88.4, "hype", "laugh"), (88.4, CLIP1 + 1, "point", "happy")]
poses = [[round(a, 3), round(b, 3), p, f] for a, b, p, f in sorted(POSES)]

SHOTS = [
    (0, 2.0, "S1_track"), (2.0, 3.77, "S2_low_big"), (3.77, 5.5, "S18_track"), (5.5, 9.45, "S3_dj_cta"), (9.45, 13.1, "S4_wide_push"),
    (13.1, 16.86, "S12_dj_tag"), (16.86, 19.48, "S5_big_face"), (19.48, 22.74, "S6_small_face"), (22.74, 24.56, "S7_two_faces"),
    (24.56, 27.62, "S19_tongues"), (27.62, DROP0, "S8_dj_go"),
    (DROP0, DROP0 + 2 * BAR, "S9_track"), (DROP0 + 2 * BAR, DROP0 + 4 * BAR, "S10_top"), (DROP0 + 4 * BAR, DROP0 + 5.5 * BAR, "S11_low_track"),
    (DROP0 + 5.5 * BAR, 41.5, "S23_track_fast"), (41.5, 43.3, "S12_dj_tag"), (43.3, 46.8, "S14_dj_hype"), (46.8, 50.4, "S15_orbit"),
    (50.4, 55.0, "S16_dj_scratch"), (55.0, 58.3, "S17_crane"), (58.3, 62.0, "S18_track"), (62.0, 64.6, "S19_tongues"),
    (64.6, 66.4, "S20_bonk"), (66.4, 68.0, "S21_fail_dj"), (68.0, Z0, "S22_dj_point"),
    (Z0, Z0 + 2 * BAR, "S23_track_fast"), (Z0 + 2 * BAR, Z0 + 4 * BAR, "S24_dj_hype"), (Z0 + 4 * BAR, 78.62, "S25_top_fast"),
    (78.62, 83.4, "S13_wide_night"), (83.4, 85.45, "S15_orbit"), (85.45, 88.4, "S14_dj_hype"), (88.4, CLIP1, "S26_your_turn"),
]
script = dict(bpm=BPM, bar=BAR, step=STEP, origin=ORIGIN, clip0=0.0, fps=FPS, width=W, height=H, duration=DURATION,
              shots=[dict(t0=round(a, 3), t1=round(b, 3), name=n) for a, b, n in SHOTS], words=WORDS, lines=lines, cards=cards,
              chases=sorted(chases), poses=poses, fail=FAIL, tongue=[0, 0],
              night=sorted([[round(a, 3), v] for a, v in night]),
              music=dict(drums=[[1, 4], [17, 36], [42, 59]], light=[[1, 4]], stop=[37, 41]),
              venv=TIM["env"], venv_fps=TIM["fps"])
json.dump(script, open(os.path.join(here, "script.json"), "w"), ensure_ascii=False, indent=1)
print(f"script.json: {DURATION}s, {len(lines)} lines, {len(cards)} cards, {len(chases)} chases")
for ln in lines:
    if ln.get("syl"):
        print(ln["id"], ln["syl"])
