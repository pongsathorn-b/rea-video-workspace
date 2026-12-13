#!/usr/bin/env python3
"""Build the FULL-SONG film of an episode: the whole Suno song (not the 78 s Reel cut), animated as a chain of rounds that never repeats.

  python3 scripts/gorgai/full_script.py tatee-palm --full-slug tatee-palm-full

Writes episodes/<full-slug>/ : song.mp3 (copy), song_timing.json (DSP of the whole file), script.json (theme palm-saga, S.rounds),
audio.wav (whole song, -14 LUFS). Render it with:  node engine/render.mjs films/gorgai-auto --query ep=<full-slug> ... (see run notes in OPERATIONS.md).

How the timing is found (nothing listens to the audio):
  * sung stretches Suno aligned (hook, call-and-response, verse, tongue-tied bit, "Your turn") use Suno's real word times;
  * stretches Suno did not align (the build-up chants, the party hooks) use the vocal onsets found by DSP, taken in windows of 2 bars:
    12 onsets = the 12 syllables of the twister. These are ESTIMATES: the animation follows the vocal rhythm, but the words under it are assumed.
"""
import argparse
import json
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_script as A
from common import EPISODES_DIR, load_json, save_json

TWIST_N = 12


def pick12(onsets, a, b):
    """12 syllable times inside [a, b): the vocal onsets, resampled to 12 if there are 8..30, evenly spread if too few."""
    o = [x for x in onsets if a <= x < b]
    if len(o) >= 8:
        idx = np.linspace(0, len(o) - 1, TWIST_N)
        t = [float(np.interp(i, range(len(o)), o)) for i in idx] if len(o) != TWIST_N else o
    else:
        t = list(np.linspace(a + 0.15, b - 0.9, TWIST_N))
    out = []
    for x in t:
        x = round(float(x), 3)
        if out and x < out[-1] + 0.09:
            x = round(out[-1] + 0.09, 3)
        out.append(x)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--full-slug", default=None)
    a = ap.parse_args()
    full = a.full_slug or a.slug + "-full"
    src, dst = os.path.join(EPISODES_DIR, a.slug), os.path.join(EPISODES_DIR, full)
    os.makedirs(dst, exist_ok=True)
    song = os.path.join(dst, "song.mp3")
    shutil.copy(os.path.join(src, "song.mp3"), song)
    shutil.copy(os.path.join(src, "alignment.json"), os.path.join(dst, "alignment.json"))
    base = load_json(os.path.join(src, "script.json"))

    dur = float(A.subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", song], capture_output=True, text=True).stdout)
    A.MAX_SEC = dur + 1
    d = A.dsp_analyse(song, bpm_hint=base["bpm"])
    save_json(os.path.join(dst, "song_timing.json"), {"fps": A.FPS, "bpm": d["bpm"], "bar": d["bar"], "origin": d["origin"], "duration_raw": d["duration_raw"],
                                                       "env": d["env"], "onsets": d["onsets"], "drums_ranges": d["drums_ranges"], "drop_ranges": d["drop_ranges"]})
    on = d["onsets"]
    BAR, ORG = base["bar"], base["origin"]
    DUR = round(dur, 3)
    lines = {l["id"]: l for l in base["lines"]}
    TD = base["drop_t"]
    F0, F1 = base["fail"]
    tmpl = lines["H1"]

    # ---- rounds
    rounds = []

    def rnd(t0, t1, kind="fall", sy=None, n=1, st=("somer",), cam="side", ci=0, inten=0.0):
        r = {"t0": round(t0, 3), "t1": round(t1, 3), "kind": kind, "n": n, "st": list(st), "cam": cam, "ci": ci, "int": round(inten, 2)}
        if sy is not None:
            r["sy"] = [round(x, 3) for x in sy]
        rounds.append(r)

    def spread(a, b):
        return list(np.linspace(a, b, TWIST_N))

    # hook (Suno-aligned syllables)
    rnd(lines["H1"]["t0"], lines["H1"]["t1"], sy=lines["H1"]["syl"], st=("somer",), cam="side", ci=0)
    rnd(lines["H2"]["t0"], lines["H2"]["t1"], sy=lines["H2"]["syl"], st=("spin",), cam="chase", ci=1)
    rnd(lines["Q1"]["t0"], lines["Q1"]["t1"], kind="ready", cam="ready")
    rnd(lines["X0"]["t0"], lines["X0"]["t1"], sy=spread(lines["X0"]["t0"] + 0.25, lines["X0"]["t1"] - 1.2), n=2, st=("cart", "somer"), cam="wide", ci=2, inten=0.1)
    rnd(lines["E1"]["t0"], lines["E1"]["t1"], kind="bonk", cam="bonk")
    rnd(lines["X1"]["t0"], lines["X1"]["t1"], sy=spread(lines["X1"]["t0"] + 0.2, lines["X1"]["t1"] - 1.1), n=2, st=("spin", "cart"), cam="orbit", ci=3, inten=0.2)
    # (cards G0..G5 + trap card play their own one-word demos, built in index.html)
    rnd(lines["Q2"]["t0"] - 0.9, lines["Q3"]["t1"], kind="ready", cam="ready")

    # build-up chants: one every 2 bars, a wilder cast and camera each time
    S0 = ORG + 16 * BAR
    chants = []
    ST = [("somer", "spin", "cart"), ("cart", "spin", "somer"), ("spin", "somer", "cart"), ("cart", "cart", "spin"), ("spin", "spin", "somer"), ("somer", "cart", "spin"), ("spin", "spin", "spin")]
    CAMS_N = ["wide", "orbit", "top"]
    k = 0
    while S0 + 2 * BAR * k + 2.2 < TD - 1.4:
        s = S0 + 2 * BAR * k
        sy = pick12(on, s - 0.1, s + 2 * BAR - 0.2)
        n = 2 if k < 2 else 3
        t0 = lines["Q3"]["t1"] if k == 0 else s - 0.35
        t1 = min(s + 2 * BAR - 0.35, TD - 1.6)
        rnd(t0, t1, sy=sy, n=n, st=ST[k % 7][:n], cam=CAMS_N[k % 3], ci=4 + k, inten=0.3 + 0.7 * k / 6)
        chants.append((f"C{k}", sy, s))
        k += 1

    # drop verse: four one-off beats
    D = [lines[f"D{i}"] for i in range(4)]
    rnd(D[0]["t0"], D[0]["t1"], kind="climb", cam="climb")
    sy1 = list(np.linspace(D[1]["t0"] + 0.07, D[1]["t0"] + 1.17, TWIST_N))
    rnd(D[1]["t0"], D[1]["t1"], sy=sy1, st=("spin",), cam="chase", ci=3, inten=1.0)
    rnd(D[2]["t0"], D[2]["t1"], kind="tongue", cam="tongue")
    rnd(D[3]["t0"], D[3]["t1"], kind="ghosts", cam="ghosts")
    rnd(D[3]["t1"], F0, kind="ready", cam="ready")

    # party: five hook rounds after the tongue-tied bit, all three Tatees, fastest styles
    P0 = ORG + 38 * BAR
    parties = []
    for j in range(5):
        s = P0 + 2 * BAR * j
        sy = pick12(on, s - 0.1, s + 2 * BAR - 0.2)
        t0 = F1 if j == 0 else s - 0.35
        t1 = s + 2 * BAR - 0.35
        rnd(t0, t1, sy=sy, n=3, st=ST[(j + 2) % 7], cam=CAMS_N[(j + 1) % 3], ci=11 + j, inten=1.0)
        parties.append((f"P{j}", sy, s))
    end_party = P0 + 2 * BAR * 5 - 0.35
    q4 = lines.get("F1")
    qm0 = ORG + 48 * BAR                      # the "?!" bar
    rnd(end_party, qm0 + 1.6, kind="tongue", cam="tongue")
    fin0 = round(qm0 + 1.6, 3)
    rnd(fin0, fin0 + 1.9, kind="ready", cam="ready")
    FIN = round(fin0 + 1.9, 3)
    rnd(FIN, DUR, kind="dance", n=3, cam="dance")
    rounds.sort(key=lambda r: r["t0"])

    # ---- on-screen lines
    out = []

    def L(**kw):
        out.append(kw)

    for i in ("H1", "H2", "Q1", "X0", "E1", "X1", "Q2", "Q3"):
        out.append(lines[i])
    for cid, sy, s in chants:
        e = dict(tmpl); e.update(id=cid, t0=round(s - 0.15, 3), t1=round(s + 2 * BAR - 0.35, 3), syl=sy)
        e.pop("cue", None)
        out.append(e)
    for i in ("D0", "D1", "D2", "D3", "F1"):
        out.append(lines[i])
    for cid, sy, s in parties:
        e = dict(tmpl); e.update(id=cid, t0=round(s - 0.15, 3) if cid != "P0" else round(F1 + 0.05, 3), t1=round(s + 2 * BAR - 0.35, 3), syl=sy)
        out.append(e)
    L(id="X30", t0=round(lines["Q3"]["t1"] + 0.0, 3), t1=round(S0 - 0.15, 3), rom="Say it 3x fast!", size=24, cta=True, cue=True)
    L(id="X31", t0=round(chants[-1][2] + 2 * BAR - 0.3, 3), t1=round(D[0]["t0"] - 0.05, 3), rom="Here comes the drop...", size=24, cta=True, cue=True)
    L(id="X32", t0=round(D[3]["t1"] + 0.05, 3), t1=round(F0 - 0.05, 3), rom="Wait... did he just say that?", size=22, cue=True)
    L(id="Q4", t0=round(end_party + 0.05, 3), t1=round(fin0 - 0.05, 3), rom="Wait... what?!", size=34, cta=True)
    L(id="END", t0=round(fin0 + 0.05, 3), t1=round(FIN + 5.2, 3), rom="Your turn! Say it 3x fast", th=base["line_th"], size=22, cta=True)
    L(id="X20", t0=round(FIN + 5.3, 3), t1=round(FIN + 8.3, 3), rom="Comment your try!", size=22, cta=True, cue=True)
    L(id="X21", t0=round(FIN + 8.4, 3), t1=round(DUR, 3), rom="Tag a friend who can say it!", size=20, cta=True, cue=True)
    out.sort(key=lambda l: l["t0"])

    # ---- shots/poses for the DJ: keep the base pattern going to the end of the song
    def extend(rows, mk):
        rows = [list(r) if isinstance(r, list) else dict(r) for r in rows]
        t = rows[-1][1] if isinstance(rows[-1], list) else rows[-1]["t1"]
        i = 0
        while t < DUR + 0.1:
            src_row = rows[i % len(rows)]
            rows.append(mk(src_row, t, t + 2 * BAR / 2))
            t += BAR * 2 / 2
            i += 1
        return rows

    shots = extend(base["shots"], lambda r, a_, b_: {"t0": round(a_, 3), "t1": round(b_, 3), "name": r["name"]})
    poses = extend(base["poses"], lambda r, a_, b_: [round(a_, 3), round(b_, 3), r[2], r[3]])

    s = dict(base)
    s.update(slug=full, theme="palm-saga", duration=DUR, clip0=0.0, lines=out, rounds=rounds, finale=FIN, fw=[[round(F1 + 0.1, 3), DUR]],
             shots=shots, poses=poses, venv=d["env"], venv_fps=A.FPS, full=True)
    s["music"] = {"drums": d["drums_ranges"], "drop": d["drop_ranges"]}
    save_json(os.path.join(dst, "script.json"), s)
    A.render_audio_wav(song, 0.0, DUR, os.path.join(dst, "audio.wav"))
    print(f"{full}: {DUR}s, {len(rounds)} rounds, {len(out)} lines, finale at {FIN}")
    for r in rounds:
        print(f"  {r['t0']:7.2f}-{r['t1']:7.2f} {r['kind']:6s} n={r['n']} {','.join(r['st']):18s} cam={r['cam']}")


if __name__ == "__main__":
    main()
