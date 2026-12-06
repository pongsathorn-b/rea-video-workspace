#!/usr/bin/env python3
"""Writes script.json for bowl-flip: ชามเขียวคว่ำเช้าชามขาวคว่ำค่ำ, timed to the user's Suno song (song.mp3).

Measured (scripts/beat/analyse.py + words.py + analyse_song.py): 135.0 BPM, bar 1.778 s, first downbeat 0.22 s, B-flat.
Suno added a 7 s instrumental intro, so the clip starts on song bar 5 (7.33 s), where the hook begins, and ends on bar 34 (58.89 s),
where the drums drop out. All times below are SONG seconds; script.json stores clip seconds (song - CLIP0).

Song map (song bars, all times inferred from onsets + Whisper word stamps; the user should listen to check):
  5-7    7.3-12.7  the line x3, one bar each (8 onsets per bar: steps 2 4 6 8 11 12 14 + next downbeat)
  8-9   12.7-16.2  "Can you say it three times fast?"
  11    18.2-19.6  "Thai is easy, innit?"
  12-16 20.6-27.8  call and response: Bowl? ชาม  Green? เขียว  Flip it over? คว่ำ  Morning? เช้า  White? ขาว  Night? ค่ำ  คว่ำ ค่ำ Easy?
                   full drums + bass land on bar 13 (21.55): Suno put the drop under the glossary
  16-18 26.9-32.2  drums out; Suno's stutter "say, say, say, say... three times fast" -> the fail; "Go!" ~31.8
  19-24 32.2-42.9  the line x6 (Suno sang it six times, one per bar), full beat
  25-26 42.9-46.4  bass out, "Can you say it three times?"
  27-30 46.4-53.5  the line twice at half speed (8 onsets per 2 bars, on quarter notes)
  31-33 53.5-58.9  instrumental groove -> DJ solo, "Your turn!"
"""
import json, os

BPM = 135.0
BAR = 240 / BPM
STEP = BAR / 16
ORIGIN = 0.22
FPS, W, H = 30, 1080, 1920


def B(bar, step=0.0):
    return ORIGIN + (bar - 1) * BAR + step * STEP


CLIP0 = round(B(5), 3)                  # 7.33: the first bar of the hook
CLIP1 = round(B(34), 3)                 # 58.89: the drums drop out
DURATION = round(CLIP1 - CLIP0, 3)

here = os.path.dirname(os.path.abspath(__file__))
TIM = json.load(open(os.path.join(here, "song_timing.json")))
ONS = TIM["onsets"]

WORDS = [  # 8 syllables, one per word
    dict(rom="Chaam", th="ชาม", en="Bowl", syl=[0], sep=" "),
    dict(rom="khiao", th="เขียว", en="Green", syl=[1], sep=" "),
    dict(rom="khwam", th="คว่ำ", en="Flip it over", syl=[2], sep=" "),
    dict(rom="chao", th="เช้า", en="Morning", syl=[3], sep=", "),
    dict(rom="chaam", th="ชาม", en="Bowl", syl=[4], sep=" "),
    dict(rom="khao", th="ขาว", en="White", syl=[5], sep=" "),
    dict(rom="khwam", th="คว่ำ", en="Flip it over", syl=[6], sep=" "),
    dict(rom="kham", th="ค่ำ", en="Night", syl=[7], sep="!"),
]
LINE_TH = "ชามเขียวคว่ำเช้าชามขาวคว่ำค่ำ"         # always joined, no spaces
LINE_ROM = "Chaam khiao khwam chao, chaam khao khwam kham!"
LINE_EN = "(the green bowl is turned over in the morning, the white bowl at night)"
NSYL = 8


def nsyl(t0, t1):
    s = [t for t in ONS if t0 <= t < t1][:NSYL]
    while len(s) < NSYL:
        last = s[-1] if s else t0
        s.append(round(last + (t1 - last) / (NSYL + 1 - len(s)), 3))
    return s


lines, cards, flips, night = [], [], [], [[0.0, 0]]


def c(t):  # song -> clip time
    return round(t - CLIP0, 3)


def sub(t0, t1, lid, **kw):
    lines.append(dict(id=lid, t0=c(max(t0, CLIP0)), t1=c(t1), **kw))


def thai(t0, t1, lid, win, **kw):
    syl = nsyl(*win)
    sub(t0, t1, lid, rom=LINE_ROM, th=LINE_TH, words=True, syl=[c(s) for s in syl], **kw)
    # the gag: the green bowl flips on the first คว่ำ, the white one on the second; the sky goes morning -> night on เช้า / ค่ำ
    flips.append(dict(t=c(syl[2]), bowl="green"))
    flips.append(dict(t=c(syl[6]), bowl="white"))
    night.append([c(syl[3]), 0])
    night.append([c(syl[7]), 1])


# ------------------------------------------------------------------ hook x3
thai(CLIP0, 9.22, "H1", (7.4, 9.22))
thai(9.22, 11.0, "H2", (9.22, 11.0), en=LINE_EN)
thai(11.0, 12.85, "H3", (11.0, 12.85))
sub(12.85, 16.2, "Q1", rom="Can you say it 3x fast?", size=24, cta=True)
sub(17.95, 20.45, "E1", rom="Thai is easy, innit?")
# ------------------------------------------------------------------ call and response (question, answer) from Whisper word stamps
GLOSS = [(20.62, 21.04, 0), (21.58, 22.00, 1), (22.84, 23.72, 2), (24.12, 24.66, 3), (25.06, 25.56, 5), (25.88, 26.42, 7)]
for i, (q, a, w) in enumerate(GLOSS):
    nxt = GLOSS[i + 1][0] if i + 1 < len(GLOSS) else 26.72
    wd = WORDS[w]
    cards.append(dict(id=f"G{i}", t0=c(q - 0.12), t1=c(nxt - 0.12), q=wd["en"] + "?", rom=wd["rom"].capitalize(), th=wd["th"], pop=c(a)))
flips.append(dict(t=c(23.72), bowl="green"))                       # "คว่ำ" (flip it over)
night += [[c(24.66), 0], [c(26.42), 1]]                             # "เช้า" -> morning, "ค่ำ" -> night
cards.append(dict(id="G6", t0=c(26.72), t1=c(28.0), q="Flip? Night?", rom="Khwam ≠ Kham", th="คว่ำ ≠ ค่ำ", pop=c(27.25), easy=c(27.75)))
flips.append(dict(t=c(26.84), bowl="white"))
# ------------------------------------------------------------------ the fail: the stutter, bowls go wild
sub(28.0, 30.4, "F1", rom="Say, say, say, say...?", th="ลิ้นพันกัน!", en="(tongue-tied!)", fail=True)
flips += [dict(t=c(28.1), bowl="both", turns=3), dict(t=c(29.6), bowl="both", turns=3)]
night += [[c(28.1), 0.5], [c(29.6), 0]]
sub(30.4, 31.75, "Q2", rom="...three times fast!")
sub(31.75, 32.3, "Q3", rom="GO!", size=40, cta=True)
# ------------------------------------------------------------------ the line x6, one per bar
for k in range(6):
    t0, t1 = B(19 + k) - 0.05, B(20 + k) - 0.05
    thai(t0, t1, f"C{k}", (t0, t1), count=f"{k + 1}x")
sub(43.9, 46.44, "Q4", rom="Can you say it 3x fast?", size=24, cta=True)
# ------------------------------------------------------------------ the line twice, half speed
for k in range(2):
    t0, t1 = B(27 + 2 * k) - 0.05, B(29 + 2 * k) - 0.05
    thai(t0, t1, f"S{k}", (t0, t1), count="SLOW")
# ------------------------------------------------------------------ instrumental: DJ solo, then the call to action
sub(B(32, 8), CLIP1 + 0.1, "END", rom="Your turn! Say it 3x fast", th=LINE_TH, size=22, cta=True)
night.append([c(B(31)), 1])

# DJ poses (clip time spans)
POSES = [
    (CLIP0, B(8), "idle", "happy"), (B(8), B(10), "point", "happy"), (B(10), B(11), "idle", "happy"), (B(11), B(12), "shrug", "smug"),
    (B(12), 28.0, "idle", "happy"), (28.0, 30.4, "fail", "fail"), (30.4, B(19), "point", "shock"),
]
for k in range(6):
    POSES.append((B(19 + k), B(20 + k), "hype" if k % 2 else "scratch", "laugh" if k % 2 else "smug"))
POSES += [(B(25), B(27), "point", "happy"), (B(27), B(31), "idle", "happy"), (B(31), B(32, 8), "scratch", "smug"), (B(32, 8), CLIP1 + 1, "point", "happy")]
poses = [[c(a), c(b), p, f] for a, b, p, f in POSES]

SHOTS = [
    (CLIP0, B(6), "S1_bowls"),
    (B(6), B(7), "S2_dj"),
    (B(7), B(8), "S3_wide"),
    (B(8), B(10), "S4_dj_cta"),
    (B(10), B(13), "S5_two_shot"),
    (B(13), B(15), "S6_gloss_low"),
    (B(15), B(16), "S7_bowls_night"),
    (B(16), B(17), "S8_trap_bowls"),
    (B(17), B(18), "S9_fail_dj"),
    (B(18), B(19), "S10_go"),
    (B(19), B(21), "S11_orbit_stall"),
    (B(21), B(23), "S12_dj_hype"),
    (B(23), B(25), "S13_crane"),
    (B(25), B(27), "S14_dj_cta"),
    (B(27), B(29), "S15_auntie_slow"),
    (B(29), B(31), "S16_two_shot_slow"),
    (B(31), B(32, 8), "S17_dj_solo"),
    (B(32, 8), CLIP1, "S18_your_turn"),
]
script = dict(bpm=BPM, bar=BAR, step=STEP, origin=round(ORIGIN - CLIP0, 4), clip0=CLIP0, fps=FPS, width=W, height=H, duration=DURATION,
              shots=[dict(t0=c(a), t1=c(b), name=n) for a, b, n in SHOTS], words=WORDS, lines=lines, cards=cards,
              flips=sorted(flips, key=lambda f: f["t"]), night=sorted(night), poses=poses,
              fail=[c(28.0), c(30.4)],
              music=dict(drums=[[12, 15], [19, 33]], light=[[12, 12]], stop=[16, 18]),
              venv=TIM["env"][int(CLIP0 * TIM["fps"]):], venv_fps=TIM["fps"])
json.dump(script, open(os.path.join(here, "script.json"), "w"), ensure_ascii=False, indent=1)
print(f"script.json: {DURATION}s (song {CLIP0}-{CLIP1}), {len(lines)} lines, {len(cards)} cards, {len(flips)} flips")
for ln in lines:
    if ln.get("syl"):
        print(ln["id"], [round(s + CLIP0, 2) for s in ln["syl"]])
