#!/usr/bin/env python3
"""Close the stretches where nobody sings (user rule, 2026-12-15: "the singer must never stop").

Suno likes an instrumental drop (samlee-samruay: 14.6 s with no voice at 41.8-56.4 s) and a long
instrumental tail. This cuts whole bars out of every vocal-free stretch longer than --max-gap,
on the song's own bar grid, so the groove never skips (the medley technique), and keeps --keep
bars of music in the gap. The tail after the last sung word is cut to --tail bars.

It rewrites episodes/<slug>/song.mp3 (the original is kept as song_full.mp3) and shifts the
word timings in alignment.json to match, so auto_script.py times the film to the edited song.
Run it after judge_song.py and before auto_script.py (run_episode.py does).

  python3 scripts/gorgai/close_gaps.py <slug> [--max-gap 3.6] [--keep 1] [--tail 1] [--dry-run]
"""
import argparse, json, os, shutil, subprocess, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from auto_script import dsp_analyse  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EP = os.path.join(ROOT, "codefilm", "films", "gorgai-auto", "episodes")
SR = 48000
XF = int(0.03 * SR)  # 30 ms equal-power crossfade at each join


def vocal_spans(words):
    """[(start, end)] of the sung words, sorted; drops unplaced words."""
    w = sorted((float(x["start_s"]), float(x["end_s"])) for x in words
               if x.get("success") and x.get("start_s") is not None)
    return w


def gaps(spans, end):
    out, prev = [], 0.0
    for s, e in spans + [(end, end)]:
        if s - prev > 0:
            out.append((prev, s))
        prev = max(prev, e)
    return out


def plan_cuts(spans, total, bar, origin, max_gap, keep, tail):
    """Cuts [a, b) on bar lines. Inner gaps keep `keep` bars; the tail keeps `tail` bars + 0.4 s."""
    cuts = []
    last_end = max(e for _, e in spans)
    for g0, g1 in gaps(spans, total)[:-1]:
        if g1 - g0 <= max_gap:
            continue
        # first bar line at least a quarter bar after the last word (let the word ring out)
        k = np.ceil((g0 + 0.25 * bar - origin) / bar)
        a = origin + k * bar
        n = int(np.floor((g1 - 0.15 - a) / bar)) - keep  # whole bars that fit before the next word, minus kept bars
        n -= n % 2  # whole 2-bar phrases, so the 4-bar phrasing of the song survives the cut
        if n >= 2:
            cuts.append((a, a + n * bar))
    k = np.ceil((last_end + 0.1 - origin) / bar) + tail
    end = min(total, origin + k * bar + 0.4)
    return cuts, end


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def splice(y, cuts, end):
    keep, t = [], 0.0
    for a, b in cuts:
        keep.append((t, a))
        t = b
    keep.append((t, end))
    out = None
    for a, b in keep:
        seg = y[int(a * SR):int(b * SR)]
        if out is None:
            out = seg
            continue
        f = np.linspace(0, np.pi / 2, XF, dtype=np.float32)[:, None]
        # the incoming bar starts XF early so its downbeat lands exactly on the bar line
        pre = y[max(0, int(a * SR) - XF):int(a * SR)]
        mix = out[-XF:] * np.cos(f) + pre * np.sin(f)
        out = np.concatenate([out[:-XF], mix, seg])
    n = int(0.25 * SR)
    out[-n:] *= np.linspace(1, 0, n, dtype=np.float32)[:, None]
    return out


def shift(t, cuts):
    d = 0.0
    for a, b in cuts:
        if t >= b:
            d += b - a
        elif t >= a:
            return None  # inside a removed stretch (should not happen: cuts hold no words)
    return t - d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--max-gap", type=float, default=3.6, help="longest allowed vocal-free stretch, s (2 bars at 135)")
    ap.add_argument("--keep", type=int, default=1, help="bars of music kept inside a closed gap")
    ap.add_argument("--tail", type=int, default=1, help="bars kept after the last sung word")
    ap.add_argument("--bpm", type=float, help="tempo hint (default: suno_takes.json bpm, else 135)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    d = os.path.join(EP, a.slug)
    full = os.path.join(d, "song_full.mp3")
    song = os.path.join(d, "song.mp3")
    src = full if os.path.exists(full) else song  # idempotent: always cut from the original
    al_path = os.path.join(d, "alignment.json")
    al_full = os.path.join(d, "alignment_full.json")
    al = json.load(open(al_full if os.path.exists(al_full) else al_path))

    takes = os.path.join(d, "suno_takes.json")
    hint = a.bpm or (json.load(open(takes)).get("bpm") if os.path.exists(takes) else None) or 135.0
    dsp = dsp_analyse(src, float(hint))
    bar, origin = 240.0 / dsp["bpm"], dsp["origin"]
    y = decode(src)
    total = len(y) / SR
    spans = vocal_spans(al["words"])
    cuts, end = plan_cuts(spans, total, bar, origin, a.max_gap, a.keep, a.tail)

    print(f"bpm {dsp['bpm']:.1f}  bar {bar:.3f}s  origin {origin:.3f}s  song {total:.1f}s")
    for g0, g1 in gaps(spans, total):
        if g1 - g0 > a.max_gap:
            print(f"  no voice {g0:6.1f}-{g1:6.1f}  ({g1 - g0:4.1f}s)")
    for c0, c1 in cuts:
        print(f"  cut {c0:6.2f}-{c1:6.2f}  ({(c1 - c0) / bar:.0f} bars)")
    new_len = end - sum(c1 - c0 for c0, c1 in cuts)
    print(f"  tail cut at {end:.2f}s  ->  edited song {new_len:.1f}s")
    if a.dry_run:
        return

    if not os.path.exists(full):
        shutil.copy2(song, full)
    if not os.path.exists(al_full):
        shutil.copy2(al_path, al_full)
    out = splice(y, cuts, end)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "320k", song], input=out.tobytes(), check=True)

    words = []
    for w in al["words"]:
        w = dict(w)
        if w.get("start_s") is not None:
            s, e = shift(float(w["start_s"]), cuts), shift(float(w["end_s"]), cuts)
            if s is None or e is None or s > new_len:
                continue
            w["start_s"], w["end_s"] = round(s, 3), round(e, 3)
        words.append(w)
    al["words"] = words
    al["gaps_closed"] = {"cuts": [[round(c0, 3), round(c1, 3)] for c0, c1 in cuts], "end": round(end, 3),
                         "max_gap": a.max_gap, "bar": round(bar, 4), "origin": round(origin, 4)}
    json.dump(al, open(al_path, "w"), ensure_ascii=False, indent=1)

    left = [g1 - g0 for g0, g1 in gaps(vocal_spans(words), new_len)]
    print(f"WROTE {song}  longest stretch with no voice now {max(left):.1f}s")


if __name__ == "__main__":
    main()
