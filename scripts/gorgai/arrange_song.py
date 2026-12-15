#!/usr/bin/env python3
"""Re-arrange a Suno take so the hook comes back often and the singer never stops (user, 2026-12-15).

Suno rarely sings the song we wrote: samlee-samruay sang the hook once after "Say it three times
fast. Go!", then 36 s of English rap and an instrumental drop with no hook at all. The user heard it
as "not catchy: the hook comes late and too rarely". This rebuilds every song of the channel template
(suno.md: Intro / Break / Call and Response / Build-Up / Drop + Verse / Spoken fail / Second Voice /
Hook / End) from the parts Suno did sing, on the song's own bar grid (the medley technique):

  intro hook + "Can you say it three times fast?"
  (call and response: dropped by default, user 2026-12-15 "it says Samlee and then never sings")
  ("Say it three times fast. Go!": dropped by default, Suno leaves silence around it)  ->  HOOK x3 (the cleanest full hook take, usually the last one)
  the last verse line ("Tried it three times fast and my tongue lost the fight")
  spoken fail -> second voice fix -> hook -> "Your turn!" -> end

dropped: the "Thai is easy" break, the drop, the rest of the verse. Every cut is on a bar line; where a
bar line falls inside a word, that sliver of the bar is filled from a clean instrumental bar at the same
place in the bar, so the groove never skips. Then close_gaps.py's cutter removes any remaining
stretch with no voice longer than 2.5 s.

Writes episodes/<slug>/song.mp3 and alignment.json (originals kept as song_full.mp3 /
alignment_full.json; reruns always start from them). run_episode.py runs it after the judge.

  python3 scripts/gorgai/arrange_song.py <slug> [--hook-reps 3] [--bpm 145] [--dry-run] [--out x.mp3]
"""
import argparse, json, os, re, shutil, subprocess, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from auto_script import dsp_analyse, _sections, _Aligner, _norm  # noqa: E402
import close_gaps as cg  # noqa: E402

SR, XF = cg.SR, cg.XF
EP = cg.EP


def placed(words):
    return [w for w in words if w.get("success") and w.get("start_s") is not None]


class Grid:
    def __init__(self, origin, bar):
        self.o, self.b = origin, bar

    def at(self, k):
        return self.o + k * self.b

    def floor(self, t):
        return int(np.floor((t - self.o) / self.b + 1e-6))

    def ceil(self, t):
        return int(np.ceil((t - self.o) / self.b - 1e-6))


def plan_sections(lyrics, words):
    """[(role, t0, t1)] in song order from the lyrics we sent and Suno's word timings."""
    secs = _sections(lyrics)
    lines, owner = [], []
    for si, (tag, ls) in enumerate(secs):
        for li, ln in enumerate(ls):
            lines.append(ln)
            owner.append((si, li))
    al = _Aligner(lines, words)
    spans = {}
    for i, (si, li) in enumerate(owner):
        sp = al.line(i)
        if sp:
            spans[(si, li)] = sp
    return secs, spans


def build_plan(secs, spans, reps, keep_cr=False, keep_go=False):
    """Choose the source spans (t0, t1, role) to keep, in output order."""
    tags = [t for t, _ in secs]

    def find(pred, start=0):
        return next((i for i in range(start, len(secs)) if pred(tags[i])), None)

    def span(si, lis=None):
        lis = range(len(secs[si][1])) if lis is None else lis
        sp = [spans[(si, li)] for li in lis if (si, li) in spans]
        return (min(s["t0"] for s in sp), max(s["t1"] for s in sp)) if sp else None

    i_intro = find(lambda t: t.startswith("intro"))
    i_cr = find(lambda t: t.startswith("call and response"))
    i_build = find(lambda t: t.startswith("build"))
    i_verse = find(lambda t: t.startswith("verse"))
    i_fail = find(lambda t: t.startswith("spoken") and ("confus" in t or "stumbl" in t), (i_verse or 0))
    i_hook = max((i for i, t in enumerate(tags) if t.startswith("hook")), default=None)
    if None in (i_intro, i_build, i_hook):
        raise SystemExit(f"lyrics do not follow the template (intro/build/hook): {tags}")

    # the hook block: the two hook lines, from the last [Hook] if both were sung, else the intro
    hook = None
    for si in (i_hook, i_intro):
        if (si, 0) in spans and (si, 1) in spans:
            hook = (spans[(si, 0)]["t0"], spans[(si, 1)]["t1"])
            break
    if not hook:
        raise SystemExit("no full sung hook (both lines) to repeat")

    plan = []
    intro = span(i_intro)
    if intro:
        plan.append((0.0, intro[1], "intro"))
    if keep_cr and i_cr is not None and span(i_cr):
        plan.append((*span(i_cr), "call-response"))
    go = span(i_build, [0]) if keep_go else None  # the intro already asks "Can you say it three times fast?"
    if go:
        plan.append((*go, "go"))
    for k in range(reps):
        plan.append((*hook, f"hook{k + 1}"))
    if i_verse is not None and secs[i_verse][1]:
        last = span(i_verse, [len(secs[i_verse][1]) - 1])
        if last:
            plan.append((*last, "verse-last"))
    tail_from = i_fail if i_fail is not None else i_hook
    tail = [span(si) for si in range(tail_from, len(secs)) if span(si)]
    if tail:
        plan.append((min(t[0] for t in tail), max(t[1] for t in tail), "fail-fix-hook-end"))
    merged = []  # sections that follow each other in the song stay one piece: no cut between them
    for t0, t1, role in plan:
        if merged and 0 <= t0 - merged[-1][1] < 1.0:
            merged[-1] = (merged[-1][0], t1, merged[-1][2] + "+" + role)
        else:
            merged.append((t0, t1, role))
    return merged, hook


def clean_bar(words, grid, dsp, total):
    """An instrumental bar with no word in it, to fill slivers of bars at the cuts: a drop bar
    (drums + bass, Suno's wordless drop) if there is one, else any bar with drums."""
    pw = placed(words)
    best = None
    for score, ranges in ((0, dsp.get("drop_ranges") or []), (1, dsp.get("drums_ranges") or [])):
        for a, b in ranges:
            for k in range(a, b + 1):
                t0, t1 = grid.at(k), grid.at(k + 1)
                if t1 > total or any(w["start_s"] < t1 + 0.05 and w["end_s"] > t0 - 0.05 for w in pw):
                    continue
                if best is None or score < best[0]:
                    best = (score, k)
    if best is None:
        raise SystemExit("no clean instrumental bar with drums to patch the cuts")
    return grid.at(best[1])


def pieces(t0, t1, words, grid, fill, first):
    """Bar-aligned source pieces for the sung span [t0, t1], patched where a bar line cuts a word."""
    pw = placed(words)
    out = []
    if first:
        a = 0.0
    else:
        k = grid.floor(t0 - 0.04)
        a = grid.at(k)
        prev = [w["end_s"] for w in pw if a - 0.02 < w["end_s"] <= t0 - 0.02 and w["start_s"] < t0 - 0.02]
        if prev:  # the bar starts inside an earlier word: fill up to just before our first word
            cut = min(t0 - 0.03, max(prev) + 0.02)
            out.append((fill + (a - grid.at(k)), fill + (cut - grid.at(k)), "fill"))
            a = cut
    k2 = grid.ceil(t1 + 0.04)
    b = grid.at(k2)
    nxt = [w["start_s"] for w in pw if t1 + 0.02 <= w["start_s"] < b]
    if nxt:  # the next word starts before the bar line: stop just before it, fill the rest of the bar
        cut = max(t1 + 0.02, min(nxt) - 0.03)
        out.append((a, cut, "src"))
        base = grid.at(k2 - 1)
        out.append((fill + (cut - base), fill + grid.b, "fill"))
    else:
        out.append((a, b, "src"))
    return out


def render(y, segs):
    out = None
    f = np.linspace(0, np.pi / 2, XF, dtype=np.float32)[:, None]
    for a, b, _ in segs:
        seg = y[int(round(a * SR)):int(round(b * SR))]
        if out is None:
            out = seg.copy()
            continue
        pre = y[max(0, int(round(a * SR)) - XF):int(round(a * SR))]
        if len(pre) < XF:
            pre = np.concatenate([np.zeros((XF - len(pre), 2), np.float32), pre])
        out = np.concatenate([out[:-XF], out[-XF:] * np.cos(f) + pre * np.sin(f), seg])
    return out


def moved_words(words, segs):
    out, off = [], 0.0
    for a, b, kind in segs:
        if kind == "src":
            for w in words:
                s = w.get("start_s")
                if s is not None and a <= s < b and w.get("success"):
                    w2 = dict(w)
                    w2["start_s"] = round(s - a + off, 3)
                    w2["end_s"] = round(min(w["end_s"], b) - a + off, 3)
                    out.append(w2)
        off += b - a
    return out


def hook_hits(words, line):
    chars = [(c, w["start_s"]) for w in words for c in str(w.get("word") or "") if w.get("start_s") is not None]
    keep = [(c, t) for c, t in chars if _norm(c)]
    s = "".join(c for c, _ in keep)
    n = _norm(line)
    return [round(float(keep[m.start()][1]), 1) for m in re.finditer(re.escape(n), s)] if n else []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--hook-reps", type=int, default=3)
    ap.add_argument("--keep-go", action="store_true", help='keep "Say it three times fast. Go!" (Suno leaves a gap around it)')
    ap.add_argument("--keep-cr", action="store_true", help="keep the spoken call-and-response (off: the user found 15 s of talk before the hook annoying; the film shows the glosses as cards over the hooks)")
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--max-gap", type=float, default=2.5)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", help="write the arranged mp3 here instead of the episode (preview)")
    a = ap.parse_args()

    d = os.path.join(EP, a.slug)
    song, full = os.path.join(d, "song.mp3"), os.path.join(d, "song_full.mp3")
    alp, alf = os.path.join(d, "alignment.json"), os.path.join(d, "alignment_full.json")
    src = full if os.path.exists(full) else song
    al = json.load(open(alf if os.path.exists(alf) else alp, encoding="utf-8"))
    words = al["words"]
    prompt = json.load(open(os.path.join(d, "suno_prompt.json"), encoding="utf-8"))
    cat = json.load(open(os.path.join(cg.ROOT, "gorgai", "catalogue.json"), encoding="utf-8"))
    ep = next(e for e in cat["episodes"] if e["slug"] == a.slug)

    takes = os.path.join(d, "suno_takes.json")
    hint = a.bpm or (json.load(open(takes)).get("bpm") if os.path.exists(takes) else None) or 135.0
    dsp = dsp_analyse(src, float(hint))
    grid = Grid(dsp["origin"], 240.0 / dsp["bpm"])
    y = cg.decode(src)
    total = len(y) / SR

    secs, spans = plan_sections(prompt["lyrics"], words)
    plan, hook = build_plan(secs, spans, a.hook_reps, a.keep_cr, a.keep_go)
    fill = clean_bar(words, grid, dsp, total)

    segs = []
    for i, (t0, t1, role) in enumerate(plan):
        ps = pieces(t0, t1, words, grid, fill, first=(i == 0))
        # contiguous with the previous piece: merge so nothing is cut that need not be
        for p in ps:
            if segs and segs[-1][2] == "src" and p[2] == "src" and abs(segs[-1][1] - p[0]) < 1e-6:
                segs[-1] = (segs[-1][0], p[1], "src")
            else:
                segs.append(p)
        print(f"  {role:18s} {t0:6.2f}-{t1:6.2f}  ->  " + " + ".join(f"{x:.2f}-{z:.2f}{'' if k == 'src' else '(fill)'}" for x, z, k in ps))

    y2 = render(y, segs)
    w2 = moved_words(words, segs)
    t2 = len(y2) / SR
    # what is still quiet inside the arranged song: whole bars out (the grid origin is unchanged)
    cuts, end = cg.plan_cuts(cg.vocal_spans(w2), t2, grid.b, grid.o, a.max_gap, 0, 1)
    y3 = cg.splice(y2, cuts, end)
    w3 = []
    for w in w2:
        s, e = cg.shift(w["start_s"], cuts), cg.shift(w["end_s"], cuts)
        if s is not None and e is not None and s <= len(y3) / SR:
            w3.append(dict(w, start_s=round(s, 3), end_s=round(e, 3)))
    t3 = len(y3) / SR

    hits = hook_hits(w3, ep["line_th"])
    gaps = [g1 - g0 for g0, g1 in cg.gaps(cg.vocal_spans(w3), t3)]
    print(f"bpm {dsp['bpm']}  bar {grid.b:.3f}  origin {grid.o:.3f}  fill bar @ {fill:.2f}s")
    print(f"song {total:.1f}s -> arranged {t2:.1f}s -> gaps closed {t3:.1f}s ({len(cuts)} cuts)")
    print(f"hook '{ep['line_th']}' sung at {hits}  ({len(hits)}x)   longest no-voice {max(gaps):.1f}s")
    if a.dry_run:
        return
    pcm = y3.astype(np.float32).tobytes()
    if a.out:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                        "-c:a", "libmp3lame", "-b:a", "256k", a.out], input=pcm, check=True)
        print(f"WROTE {a.out} (preview)")
        return
    if not os.path.exists(full):
        shutil.copy2(song, full)
    if not os.path.exists(alf):
        shutil.copy2(alp, alf)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "320k", song], input=pcm, check=True)
    al["words"] = w3
    al["arranged"] = {"segments": [[round(x, 3), round(z, 3), k] for x, z, k in segs],
                      "plan": [[round(t0, 3), round(t1, 3), r] for t0, t1, r in plan],
                      "gap_cuts": [[round(x, 3), round(z, 3)] for x, z in cuts], "end": round(end, 3),
                      "bpm": dsp["bpm"], "origin": grid.o, "hook_at": hits}
    json.dump(al, open(alp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"WROTE {song} + {alp}")


if __name__ == "__main__":
    main()
