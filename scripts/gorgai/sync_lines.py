#!/usr/bin/env python3
"""Rebuild the twister subtitles of an episode from what Suno says was SUNG, syllable by syllable.

Why: auto_script.py maps the lyrics we SENT onto the audio. Suno often sings a line more often than the lyrics ask
(police-bars: line 1, line 1 again, line 2 in the hook), and the onset-based karaoke times drifted up to 0.43 s from
Suno's own word times. Viewers notice text that is early, late or missing.

What this does (Korean, where one Hangul letter = one syllable; Thai episodes with a catalogue `syllables` list
(["ตา","ตี่",...], joined = line_th) get the same treatment from Suno's character times; Thai episodes without one are
left as auto_script wrote them):
  1. Takes the per-word spans from alignment.json and splits each word evenly over its letters -> one start time per syllable.
  2. Finds every occurrence of line 1 / line 2 in that letter stream (exact letters, no long gaps).
  3. Rewrites the hook (H*) and chant (C*) lines from those occurrences, with the 13 real syllable times for the karaoke highlight.
  4. Never invents text for a stretch where Suno reports no sung words (they stay empty; the report lists them).
  5. Shows the English verse (not the twister) under the drop lines, and stops cards from overlapping.

Usage: python3 scripts/gorgai/sync_lines.py <slug>        (run after auto_script.py; run_episode.py does it)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, find_cat, lang_of, load_json, save_json

HANGUL = re.compile(r"[가-힣]")
THAI = re.compile(r"[\u0e01-\u0e5b]")
MAX_GAP = 0.8      # seconds between two letters of the same sung line
LEAD = 0.06        # subtitle appears this long before its first syllable


def letter_stream(words, pat=HANGUL):
    out = []
    for w in words:
        if w.get("start_s") is None:
            continue
        letters = pat.findall(w.get("word", ""))
        if not letters:
            continue
        a, b = float(w["start_s"]), float(w.get("end_s") if w.get("end_s") is not None else w["start_s"])
        for i, ch in enumerate(letters):
            out.append((ch, a + (b - a) * i / len(letters), a + (b - a) * (i + 1) / len(letters)))
    return out


def find_occurrences(stream, lines, starts=None):
    """lines: {key: letters}; starts: {key: indices of the letters that begin a syllable} (default: every letter).
    Returns time-ordered [(key, [syllable starts], t_end)]."""
    occ, i = [], 0
    while i < len(stream):
        hit = None
        for key, letters in lines.items():
            n = len(letters)
            seg = stream[i:i + n]
            if len(seg) == n and "".join(s[0] for s in seg) == letters and all(seg[j + 1][1] - seg[j][2] < MAX_GAP for j in range(n - 1)):
                idx = (starts or {}).get(key) or range(n)
                hit = (key, [round(seg[j][1], 3) for j in idx], round(seg[-1][2], 3), n)
                break
        if hit:
            occ.append(hit[:3]); i += hit[3]
        else:
            i += 1
    return occ


def main(slug):
    ep_dir = os.path.join(EPISODES_DIR, slug)
    path = os.path.join(ep_dir, "script.json")
    s = load_json(path)
    ep = find_cat(slug)
    ko = bool(HANGUL.search(ep["line_th"]))
    pat = HANGUL if ko else THAI
    if not ko and not ep.get("syllables"):
        print(f"{slug}: no Hangul and no catalogue `syllables`, subtitles left as auto_script wrote them")
        return
    al = load_json(os.path.join(ep_dir, "alignment.json"), {}) or {}
    words = al.get("words") or []
    if not words:
        raise SystemExit(f"{slug}: no alignment.json (run judge_song.py first); cannot sync subtitles")

    l1 = "".join(pat.findall(ep["line_th"]))
    l2 = "".join(pat.findall(ep.get("line2_th") or "")) or None
    targets = {"l1": l1}
    if l2:
        targets["l2"] = l2
    starts = None
    if not ko:   # first letter of every syllable inside l1
        sy = [len("".join(pat.findall(x))) for x in ep["syllables"]]
        assert "".join("".join(pat.findall(x)) for x in ep["syllables"]) == l1, "catalogue `syllables` must join to line_th"
        starts = {"l1": [sum(sy[:i]) for i in range(len(sy))]}
    clip0 = s.get("clip0", 0.0)
    dur = s["duration"]
    occ = [(k, [round(x - clip0, 3) for x in sy], round(te - clip0, 3)) for k, sy, te in find_occurrences(letter_stream(words, pat), targets, starts)]
    occ = [o for o in occ if o[1][0] >= -0.05 and o[1][0] < dur]

    by = {l["id"]: l for l in s["lines"]}
    q1 = by.get("Q1", {}).get("t0", 1e9)
    go_t = (by.get("Q2") or {}).get("t1", by.get("Q2", {}).get("t0", 1e9))
    drop = s.get("drop_t") or 1e9
    keep = [l for l in s["lines"] if not re.fullmatch(r"[HC]\d+", l["id"])]

    new, hi, ci = [], 0, 0
    for n, (k, sy, te) in enumerate(occ):
        t0 = max(0.0, sy[0] - LEAD)
        nxt = occ[n + 1][1][0] - LEAD if n + 1 < len(occ) else te + 0.4
        t1 = round(min(te + 0.4, nxt, dur), 3)
        zone = "H" if sy[0] < q1 else "C" if go_t <= sy[0] < drop else None
        if zone is None:
            continue
        if zone == "H":
            hi += 1; lid = f"H{hi}"; extra = {"en": ep["line_en"] if k == "l1" else ep.get("line2_en")}
        else:
            lid = f"C{ci}"; extra = {"count": f"{ci // 2 + 1}x", "en": ep["line_en"] if k == "l1" else ep.get("line2_en")}; ci += 1
        if k == "l1":
            d = dict(id=lid, t0=round(t0, 3), t1=t1, rom=ep["line_rom"], th=ep["line_th"], words=True, syl=sy, **extra)
        else:
            d = dict(id=lid, t0=round(t0, 3), t1=t1, rom=ep["line2_rom"], th=ep["line2_th"], **extra)
        new.append({kk: v for kk, v in d.items() if v is not None})

    # drop lines carry the English verse, not the twister
    verse = ep.get("verse") or []
    ds = [l for l in keep if re.fullmatch(r"D\d+", l["id"])]
    for i, l in enumerate(ds):
        for kk in ("th", "words", "syl", "count", "en"):
            l.pop(kk, None)
        if i < len(verse):
            l["rom"], l["size"] = verse[i], 17
    keep = [l for l in keep if not re.fullmatch(r"D\d+", l["id"]) or l in ds[:len(verse)]]

    # spoken English lines: start them on the first sung letter of their phrase (Suno word times)
    flat = [(ch.lower(), a + (b - a) * i / max(len(w["word"]), 1)) for w in words if w.get("start_s") is not None
            for a, b in [(float(w["start_s"]), float(w["end_s"] if w.get("end_s") is not None else w["start_s"]))]
            for i, ch in enumerate(w["word"]) if ch.isascii() and ch.isalpha()]
    text = "".join(c for c, _ in flat)
    phrases = {"Q1": "canyousayit", "E1": re.sub(r"[^a-z]", "", lang_of(ep)["easy"].lower()), "Q2": "sayitthreetimesfast", "END": "yourturn"}
    notes = []
    for lid, ph in phrases.items():
        l = next((x for x in keep if x["id"] == lid), None)
        hits = [m.start() for m in re.finditer(ph, text)]
        if l is None or not hits:
            continue
        j = min(hits, key=lambda h: abs(flat[h][1] - clip0 - l["t0"]))   # the occurrence nearest to where auto_script put it
        t = round(flat[j][1] - clip0 - 0.08, 3)
        if t > dur - 1.5 or t < 0:   # that sung phrase is outside this clip: keep the time auto_script chose
            continue
        if abs(l["t0"] - t) > 0.15:
            notes.append(f"{lid}: {l['t0']:.2f} -> {t:.2f}")
            l["t0"] = max(0.0, t)

    s["lines"] = sorted(keep + new, key=lambda l: l["t0"])
    # a line never runs into the next one
    for a, b in zip(s["lines"], s["lines"][1:]):
        if a["t1"] > b["t0"]:
            a["t1"] = round(b["t0"], 3)

    # cards never overlap
    cards = sorted(s.get("cards", []), key=lambda c: c["t0"])
    for a, b in zip(cards, cards[1:]):
        if a["t1"] > b["t0"]:
            a["t1"] = round(b["t0"], 3)
    s["cards"] = cards

    # Silent stretches (no sung text, no card) get cue captions that are true whatever is sung there:
    # the trap question, the trap words, the challenge. Never lyrics, so they cannot be out of sync.
    trap = ep["trap"]
    cues = [dict(rom=ep["line_en"].strip("()"), size=17), dict(rom=trap["q"]), dict(rom=trap["rom"], th=trap["th"]), dict(rom="Say it 3x fast!", size=24, cta=True), dict(rom="Comment your try!", size=22, cta=True)]
    busy = sorted([(l["t0"], l["t1"]) for l in s["lines"]] + [(c["t0"], c["t1"]) for c in cards])
    gaps, t = [], 0.0
    for a, b in busy:
        if a - t >= 2.2:
            gaps.append((t, a))
        t = max(t, b)
    if dur - t >= 2.2:
        gaps.append((t, dur))
    n = 0
    for gi, (a, b) in enumerate(gaps):
        a += 0.15; b -= 0.1
        k = max(1, int((b - a) // 3.4))       # cues of 2.5-4 s
        w = (b - a) / k
        for i in range(k):
            c = dict(cues[(gi * 2 + i) % len(cues)]); c.update(id=f"X{n + i}", t0=round(a + i * w, 3), t1=round(a + (i + 1) * w - 0.05, 3), cue=True)
            s["lines"].append(c)
        n += k
    s["lines"].sort(key=lambda l: l["t0"])
    s["lines_synced"] = "sung words from Suno alignment (sync_lines.py)"
    save_json(path, s)

    print(f"{slug}: {len(new)} twister lines from {len(occ)} sung occurrences")
    if notes:
        print("  retimed to the sung phrase: " + "; ".join(notes))
    for l in s["lines"]:
        if re.fullmatch(r"[HC]\d+", l["id"]):
            print(f"  {l['id']:<4} {l['t0']:6.2f}-{l['t1']:6.2f}  {'l1' if l.get('words') else 'l2'}  syllables {l['syl'][0]:.2f}..{l['syl'][-1]:.2f}" if l.get("words") else f"  {l['id']:<4} {l['t0']:6.2f}-{l['t1']:6.2f}  l2")
    shown = sorted((l["t0"], l["t1"]) for l in s["lines"])
    gaps, t = [], 0.0
    for a, b in shown:
        if a - t > 3.0:
            gaps.append((round(t, 1), round(a, 1)))
        t = max(t, b)
    if dur - t > 3.0:
        gaps.append((round(t, 1), round(dur, 1)))
    print("  stretches with no sung subtitle (filled with cue captions X*): " + (", ".join(f"{a}-{b}s" for a, b in gaps) or "none"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
