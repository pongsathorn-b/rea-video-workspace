#!/usr/bin/env python3
"""Writes script.json: the one timeline that index.html (subtitles, mouths, shots, gags) and audio.py (voice, music, SFX) both read.

Song: 134 BPM 4/4, B-flat minor, UK 2-step garage (recipe measured on case 003, see cases/003-*/README.md section 2).
Bars are 1-indexed; T(bar, step) is the time of a 16th-note step inside a bar.
"""
import json, os, re

BPM = 134
BAR = 240 / BPM
STEP = BAR / 16
FPS, W, H = 30, 1080, 1920
BARS = 26
DURATION = round(BARS * BAR + 0.15, 3)


def T(bar, step=0.0):
    return round((bar - 1) * BAR + step * STEP, 4)


# B-flat minor pentatonic (Bb Db Eb F Ab) as MIDI notes
Bb3, Db4, Eb4, F4, Ab4, F3, Ab3, Db3, Eb3, Bb2 = 58, 61, 63, 65, 68, 53, 56, 49, 51, 46

# The line: ทหาร ถือ ปืน แบก ปูน ไป โบก ตึก  (9 syllables). Tone -> melody note on the pentatonic, contour from the tone.
#   rom, onset, vowel, coda, tone, note
LINE = [
    ("Tha", "th", "a", "", "high", Ab4),
    ("haan", "h", "aa", "n", "rising", F4),
    ("thue", "th", "ue", "", "rising", Eb4),
    ("puen", "p", "ue", "n", "mid", F4),
    ("baek", "b", "ae", "k", "low", Db4),
    ("puun", "p", "uu", "n", "mid", F4),
    ("pai", "p", "ai", "", "mid", Eb4),
    ("bok", "b", "o", "k", "low", Db4),
    ("tuek", "t", "ue", "k", "low", Bb3),
]
# 2-step-ish placement in one bar (start step, length in steps)
LINE_RHYTHM = [(0, 1), (1, 3), (4, 2), (6, 2), (8, 2), (10, 2), (12, 1), (13, 1), (14, 2)]
WORDS = [  # word -> syllable indexes, for subtitle highlight and the gloss cards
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
LINE_TH = "ทหารถือปืน แบกปูนไปโบกตึก"
LINE_EN = "(a soldier holds a gun, carries cement to plaster a building)"

TONE = {  # semitone offsets at start / end of the syllable around its note
    "mid": (0, 0), "low": (0, -1.5), "falling": (2.5, -2.5), "high": (-0.5, 1.5), "rising": (-1.5, 3),
}

syl, lines, cards, sfx = [], [], [], []


def add_syl(t, dur, who, rom, on, v, coda, tone, note, acc=0.8, line=None, word=None, jitter=0.0):
    a, b = TONE[tone]
    syl.append(dict(t=round(t + jitter, 4), dur=round(dur, 4), who=who, rom=rom, on=on, v=v, coda=coda,
                    n0=note + a, n1=note + b, acc=acc, line=line, word=word))


def thai_line(bar, who, line_id, scale=1.0, step0=0, notes_shift=0, acc=0.85):
    for i, ((rom, on, v, coda, tone, note), (st, ln)) in enumerate(zip(LINE, LINE_RHYTHM)):
        w = next(k for k, wd in enumerate(WORDS) if i in wd["syl"])
        add_syl(T(bar, step0 + st * scale), ln * scale * STEP * 0.92, who, rom, on, v, coda, tone, note + notes_shift,
                acc=acc, line=line_id, word=w)


VOW = [("ee", "i"), ("ea", "i"), ("ai", "ai"), ("ay", "ai"), ("oo", "uu"), ("ou", "a"), ("ow", "a"), ("oi", "oi"), ("igh", "ai"),
       ("a", "a"), ("e", "e"), ("i", "i"), ("o", "o"), ("u", "a"), ("y", "i")]
ONS = {"th": "th", "sh": "ch", "ch": "ch", "b": "b", "p": "p", "t": "t", "d": "d", "k": "k", "c": "k", "g": "k", "q": "k",
       "s": "s", "z": "s", "f": "s", "h": "h", "m": "m", "n": "n", "l": "l", "r": "l", "w": "w", "y": "y", "j": "ch", "v": "b", "x": "k"}


def eng_syllables(text):
    """Very rough English -> pseudo syllables (onset, vowel, coda) for the babble voice. Commas/periods become rests."""
    out = []
    for tok in re.findall(r"[A-Za-z']+|[,.!?…]", text):
        if tok in ",.!?…":
            out.append(None); continue
        w = tok.lower().replace("'", "")
        groups = list(re.finditer(r"igh|[aeiouy]+", w))
        if len(groups) > 1 and w.endswith("e") and groups[-1].group() == "e" and groups[-1].start() == len(w) - 1:
            groups = groups[:-1]  # silent e
        if not groups:
            groups = [re.match(r".", w)]
        prev = 0
        for gi, g in enumerate(groups):
            cons = w[prev:g.start()]
            on = ""
            for k in ("th", "sh", "ch"):
                if cons.startswith(k): on = ONS[k]; break
            else:
                on = ONS.get(cons[:1], "") if cons else ""
            vg = g.group()
            v = next((vv for kk, vv in VOW if vg.startswith(kk)), "a")
            nxt = groups[gi + 1].start() if gi + 1 < len(groups) else len(w)
            tail = w[g.end():nxt] if gi + 1 == len(groups) else ""
            coda = "n" if tail[:1] in ("n", "m") else ("k" if tail[:1] in ("k", "t", "p", "d", "g", "c", "x") else ("s" if tail[:1] in ("s", "z") else ""))
            out.append((tok if gi == 0 else "", on, v, coda))
            prev = g.end()
    return out


def eng(text, who, bar, step0, steps, base, style="talk", line=None, every=None):
    """Lay an English line on the 16th grid inside `steps` steps. style talk = speech contour; rap = near monotone."""
    ss = eng_syllables(text)
    n = sum(1 for s in ss if s)
    rests = sum(1 for s in ss if s is None)
    per = every or max(1.0, min(2.0, (steps - rests) / max(n, 1)))
    st, k = step0, 0
    shape = [0, 2, 3, 2, 0, -2, 0, 3, 5, 3, 0, -2]
    for s in ss:
        if s is None:
            st += 1 if per < 1.5 else 2; continue
        rom, on, v, coda = s
        if style == "rap":
            nn = base + (3 if k % 8 == 6 else 0) + (-2 if k % 4 == 3 else 0)
            tone = "mid"
        else:
            nn = base + shape[k % len(shape)] * 0.5
            tone = "mid"
        add_syl(T(bar, st), per * STEP * 0.9, who, rom, on, v, coda, tone, nn, acc=0.7 if style == "talk" else 0.8, line=line)
        st += per; k += 1
    return st


def sub(t0, t1, kind, line_id, **kw):
    lines.append(dict(id=line_id, t0=round(t0, 4), t1=round(t1, 4), kind=kind, **kw))


# ------------------------------------------------------------------ the script, bar by bar
# Bars 1-2: the hook, the line sung slowly (half speed) by Nok over pads, no drums.
thai_line(1, "nok", "L1", scale=2.0)
sub(0.0, T(3), "line", "L1", rom=LINE_ROM, th=LINE_TH, words=True)
# Bar 3: Bam "Thai is easy, innit?"
eng("Thai is easy, innit?", "bam", 3, 2, 12, F3 + 7, line="L2")
sub(T(3), T(4), "line", "L2", rom="Thai is easy, innit?")
# Bars 4-7: gloss cards, one word per half bar. Nok asks in English on beat 1, Bam answers the Thai word on beat 2.
for i, wd in enumerate(WORDS):
    bar, half = 4 + i // 2, (i % 2) * 8
    lid = f"G{i}"
    eng(wd["en"] + "?", "nok", bar, half, 3, Eb4, line=lid)
    st = half + 4
    for j, si in enumerate(wd["syl"]):
        rom, on, v, coda, tone, note = LINE[si]
        add_syl(T(bar, st + j * 1.5), (1.4 if len(wd["syl"]) > 1 else 3) * STEP, "bam", rom, on, v, coda, tone, note - 12 + 12, acc=0.9, line=lid)
    cards.append(dict(id=lid, t0=T(bar, half), t1=T(bar, half + 8), q=wd["en"] + "?", rom=wd["rom"], th=wd["th"], pop=T(bar, half + 4)))
    sfx.append(dict(t=T(bar, half), kind="pop", gain=0.5))
    sfx.append(dict(t=T(bar, half + 4), kind="blip", gain=0.45, note=72 + (i % 4) * 2))
# Bar 8: the trap: puen vs puun
add_syl(T(8, 0), 3 * STEP, "bam", "puen", "p", "ue", "n", "mid", F4, acc=1.0, line="G8")
add_syl(T(8, 4), 3 * STEP, "bam", "puun", "p", "uu", "n", "mid", F4, acc=1.0, line="G8")
eng("Easy?", "nok", 8, 10, 4, Ab4, line="G8")
cards.append(dict(id="G8", t0=T(8), t1=T(9), q="Gun? Cement?", rom="Puen ≠ Puun", th="ปืน ≠ ปูน", pop=T(8, 4)))
sfx += [dict(t=T(8, 0), kind="pop", gain=0.55), dict(t=T(8, 4), kind="blip", gain=0.5, note=79), dict(t=T(8, 10), kind="blip", gain=0.4, note=84)]
# Bar 9: the challenge
eng("Say it three times fast. Go!", "bam", 9, 2, 12, F3 + 7, line="L3")
sub(T(9), T(10), "line", "L3", rom="Say it three times fast. Go!")
# Bars 10-12: chant x3 (both)
for k in range(3):
    thai_line(10 + k, "both", f"C{k}", acc=0.85 + 0.05 * k)
    sub(T(10 + k), T(11 + k), "line", f"C{k}", rom=LINE_ROM, th=LINE_TH, words=True, count=f"{k + 1}x")
# Bars 13-16: DROP. Nok raps the story verse (near monotone F3, on 16ths)
VERSE = ["Soldier on the job with a rifle in his hand,",
         "bag of cement on his shoulder, understand?",
         "up to the building, gotta plaster it right,",
         "tried it in Thai and my tongue lost the fight."]
for i, v in enumerate(VERSE):
    eng(v, "nok", 13 + i, 0, 15, F3, style="rap", line=f"V{i}")
    sub(T(13 + i), T(14 + i), "line", f"V{i}", rom=v)
# Bar 17: STOP (drums, bass, pads out). Only the voice.
eng("Nah, I've got this. One more go!", "nok", 17, 1, 14, Ab3 + 2, line="L4")
sub(T(17), T(18), "line", "L4", rom="Nah, I've got this. One more go!")
# Bar 18: re-drop, the line with its meaning (both)
thai_line(18, "both", "L5", acc=0.95)
sub(T(18), T(19), "line", "L5", rom=LINE_ROM, en=LINE_EN, th=LINE_TH, words=True)
# Bar 19: Bam "Ngai mak, chai mai?" (so easy, right?)
for st, (rom, on, v, coda, tone, note) in zip([0, 2, 6, 8], [("Ngai", "ng", "aai", "", "falling", F4), ("mak", "m", "aa", "k", "falling", Eb4),
                                                             ("chai", "ch", "ai", "", "falling", F4), ("mai?", "m", "ai", "", "rising", Eb4)]):
    add_syl(T(19, st), 1.8 * STEP, "bam", rom, on, v, coda, tone, note, acc=0.9, line="L6")
sub(T(19), T(20), "line", "L6", rom="Ngai mak, chai mai?", en="(so easy, right?)", th="ง่ายมาก ใช่ไหม?")
# Bars 20-21: THE FAIL. Nok swaps puen/puun, flat tones, off the grid (late, hesitating).
FAIL = [("Tha", "th", "a", "", 0, 0.06), ("haan", "h", "aa", "n", 1, 0.08), ("thue", "th", "ue", "", 5, 0.11),
        ("PUUN", "p", "uu", "n", 6.6, 0.13), ("baek", "b", "ae", "k", 11, 0.07), ("PUEN", "p", "ue", "n", 12.7, 0.12),
        ("pai", "p", "ai", "", 18.5, 0.15), ("bok", "b", "o", "k", 21.6, 0.1), ("tuek?", "t", "ue", "k", 25, 0.0)]
for rom, on, v, coda, st, jit in FAIL:
    add_syl(T(20, st), 1.6 * STEP, "nok", rom, on, v, coda, "rising" if rom.endswith("?") else "mid", F4 - 2 + (0.6 if st % 3 else -0.4),
            acc=0.55, line="L7", jitter=jit)
sub(T(20), T(22), "line", "L7", rom="Tha-haan thue PUUN… baek PUEN…? pai bok… tuek?", th="ทหารถือปูน… แบกปืน…?", fail=True)
sfx.append(dict(t=T(21, 8), kind="fail", gain=0.7))
# Bars 22-23: Bam corrects. "Mai chai!" then the clean line.
add_syl(T(22, 0), 1.7 * STEP, "bam", "Mai", "m", "ai", "", "falling", Ab4 - 12 + 12, acc=1.0, line="L8")
add_syl(T(22, 2), 2.5 * STEP, "bam", "chai!", "ch", "ai", "", "falling", F4, acc=1.0, line="L8")
eng("Listen:", "bam", 22, 8, 4, F3 + 7, line="L8")
thai_line(23, "bam", "L8", acc=1.0)
sub(T(22), T(24), "line", "L8", rom="Mai chai! (no!) " + LINE_ROM, th="ไม่ใช่! " + LINE_TH, words=True, words_from=T(23))
# Bar 24: outro "Thai is easy, chai mai?"
eng("Thai is easy,", "nok", 24, 0, 7, Eb4)
add_syl(T(24, 8), 2 * STEP, "nok", "chai", "ch", "ai", "", "falling", F4, acc=0.9, line="L9")
add_syl(T(24, 11), 3.5 * STEP, "nok", "mai?", "m", "ai", "", "rising", Eb4, acc=0.9, line="L9")
sub(T(24), T(25), "line", "L9", rom="Thai is easy, chai mai?")
# Bar 25: Bam laughs "555" (ha ha ha in Thai internet slang), last line loops back to the hook
for k in range(3):
    add_syl(T(25, 4 + k * 2), 1.5 * STEP, "bam", "ha", "h", "a", "", "falling", F4 - k * 2, acc=0.8, line="L10")
sub(T(25), DURATION, "line", "L10", rom="555", en="(Thai for hahaha)")

for s in syl:  # word index used for karaoke highlight on Thai lines
    pass

# sound effects tied to picture
sfx.append(dict(t=T(12, 12), kind="riser_end", gain=0.6))
sfx.append(dict(t=T(17, 0), kind="tapestop", gain=0.8))
for b in range(13, 17):            # trowel scrapes during the verse, on the 8ths 2 and 4 (the plaster strokes the picture shows)
    for st in (4, 12):
        sfx.append(dict(t=T(b, st), kind="scrape", gain=0.35))
for ln in lines:                   # small pop on every subtitle change (as in the reference)
    sfx.append(dict(t=ln["t0"], kind="tick", gain=0.25))

# shots: (start, end, name). Cuts sit on bar lines, except the drop cut one beat early (new angle + drums land together).
SHOTS = [
    (0.0, T(9), "S1_wide_dolly"),
    (T(9), T(12, 12), "S2_two_shot"),
    (T(12, 12), T(17), "S3_soldier_orbit"),
    (T(17), T(20), "S4_two_shot"),
    (T(20), T(22), "S5_fail_closeup"),
    (T(22), T(24), "S6_correction_closeup"),
    (T(24), DURATION, "S7_outro_pullback"),
]
script = dict(bpm=BPM, bar=BAR, step=STEP, fps=FPS, width=W, height=H, bars=BARS, duration=DURATION,
              shots=[dict(t0=round(a, 4), t1=round(b, 4), name=n) for a, b, n in SHOTS],
              words=WORDS, lines=lines, cards=cards, syllables=sorted(syl, key=lambda s: s["t"]), sfx=sorted(sfx, key=lambda s: s["t"]),
              music=dict(drums=[[13, 16], [18, 24]], bass=[[13, 16], [18, 25]], pads=[[1, 16], [18, 26]], stop_bar=17,
                         fill_bar=12, end_bar=26))
here = os.path.dirname(os.path.abspath(__file__))
json.dump(script, open(os.path.join(here, "script.json"), "w"), ensure_ascii=False, indent=1)
print(f"script.json: {DURATION}s, {len(syl)} syllables, {len(lines)} lines, {len(cards)} cards, {len(sfx)} sfx")
