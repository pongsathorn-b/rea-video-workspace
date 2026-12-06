#!/usr/bin/env python3
"""Beat & sound analysis of a reference video: what the music does, bar by bar.

    python3 scripts/beat/analyse.py refs/<id>/ref.mp4 -o out/<id>/beat [--breakdown out/<id>/breakdown.json]

Open-source tools it stands on (install: scripts/beat/setup.sh):
  - Demucs   (github.com/facebookresearch/demucs)  splits the mix into drums / bass / vocals / other
  - beat_this (github.com/CPJKU/beat_this)          beats and downbeats (bar lines)
  - librosa  (github.com/librosa/librosa)           onsets, pYIN pitch, chroma (key, chords)
  - faster-whisper (github.com/SYSTRAN/faster-whisper)  transcript (optional, --words)

Writes <out>/beat.md (read this) and <out>/beat.json. Stems stay in <out>/stems/ (gitignored under out/).
"""
import argparse, json, os, subprocess, sys
import numpy as np

NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
FLAT = {'C#': 'Db', 'D#': 'Eb', 'F#': 'Gb', 'G#': 'Ab', 'A#': 'Bb'}
STEPS = "1 e + a 2 e + a 3 e + a 4 e + a"


def sh(*a):
    subprocess.run(a, check=True)


def separate(src, out):
    mix = os.path.join(out, "mix.wav")
    stems = os.path.join(out, "stems", "htdemucs", "mix")
    if not os.path.exists(mix):
        sh("ffmpeg", "-loglevel", "error", "-y", "-i", src, "-ac", "2", "-ar", "44100", mix)
    if not os.path.exists(os.path.join(stems, "drums.wav")):
        sh(sys.executable, "-m", "demucs", "-n", "htdemucs", "-o", os.path.join(out, "stems"), mix)
    return mix, {k: os.path.join(stems, k + ".wav") for k in ["drums", "bass", "vocals", "other"]}


def beats(mix, drums):
    from beat_this.inference import File2Beats
    f2b = File2Beats(checkpoint_path="final0", device="cpu", dbn=False)
    b_mix, d_mix = f2b(mix)
    b_dr, d_dr = f2b(drums)
    # Fit the grid on the drum stem when the drums play long enough: its beats are the cleanest.
    # Tempo: line fit of beat times against their index, dropping beats that sit off the grid (tracker glitches).
    # Bar phase: circular mean of the downbeats modulo one bar (a stray half-bar downbeat cannot drag it).
    use_dr = len(b_dr) >= 16
    b, d = (b_dr, d_dr) if use_dr else (b_mix, d_mix)
    ibi = np.diff(b); med = np.median(ibi)
    beat = float(ibi[(ibi > med * 0.8) & (ibi < med * 1.2)].mean())  # mean, not median: beat_this snaps to 20 ms frames
    for _ in range(3):
        idx = np.round((b - b[0]) / beat)
        resid = b - (b[0] + idx * beat)
        keep = np.abs(resid - np.median(resid)) < beat * 0.2
        beat, c0 = np.polyfit(idx[keep], b[keep], 1)
    bar = 4 * beat
    ang = 2 * np.pi * (d % bar) / bar
    origin = (np.angle(np.mean(np.exp(1j * ang))) % (2 * np.pi)) / (2 * np.pi) * bar
    return dict(beats_mix=b_mix, downbeats_mix=d_mix, beats_drums=b_dr, downbeats_drums=d_dr,
                bar=float(bar), origin=float(origin), bpm=float(240 / bar),
                drums_first_downbeat=float(d_dr[0]) if len(d_dr) else None)


def bar_map(st, sr, origin, bar, dur):
    rows = []
    n = int(np.ceil((dur - origin) / bar))
    for i in range(-1 if origin > 0.05 else 0, n):
        a, b = max(0.0, origin + i * bar), min(dur, origin + (i + 1) * bar)
        r = {}
        for k, y in st.items():
            x = y[int(a * sr):int(b * sr)]
            r[k] = float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)) if len(x) else -99.0
        rows.append(dict(bar=i + 1, start=round(a, 2), **{k: round(v, 1) for k, v in r.items()}))
    return rows


def drum_grid(y, sr, starts, bar):
    import librosa
    hop = 64
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop))
    f = librosa.fft_frequencies(sr=sr, n_fft=1024)
    fps = sr / hop
    sub = 96
    out = {}
    for name, (lo, hi) in {"kick": (40, 120), "snare/clap": (1500, 4000), "hats": (7000, 11000)}.items():
        e = np.log1p(S[(f >= lo) & (f < hi)].sum(0))
        on = np.maximum(0, np.diff(e, prepend=e[0]))
        prof = np.zeros(sub)
        for start in starts:
            for s in range(sub):
                i = int((start + s * bar / sub) * fps)
                prof[s] += on[max(0, i - 2):i + 3].max()
        prof /= prof.max() + 1e-9
        out[name] = dict(steps=[round(float(np.roll(prof, 3)[k * 6:k * 6 + 6].max()), 2) for k in range(16)],
                         sub=[round(float(v), 3) for v in prof])
    # swing: where the 2nd 16th of each 8th falls, as % of the 8th (50 = straight, 66 = triplet shuffle).
    # Energy-weighted centre of the hat onsets between 35 % and 85 % of each 8th, all 8ths pooled.
    h = np.array(out["hats"]["sub"]); w = []; x = []
    for k in range(8):
        for j in range(sub // 8):
            f = j / (sub // 8)
            if 0.35 <= f <= 0.85:
                w.append(h[k * (sub // 8) + j]); x.append(f)
    w = np.array(w) - min(w)
    out["swing_pct"] = round(float((w * np.array(x)).sum() / (w.sum() + 1e-9)) * 100)
    return out


def glyph(v):
    return "█" if v > 0.7 else "▓" if v > 0.45 else "░" if v > 0.25 else "·"


def bass_notes(y, sr):
    import librosa
    f0, vf, _ = librosa.pyin(y, fmin=30, fmax=250, sr=sr, frame_length=4096, hop_length=512)
    tt = librosa.times_like(f0, sr=sr, hop_length=512)
    notes, cur = [], None
    for t, v, p in zip(tt, vf, f0):
        m = librosa.hz_to_note(p, unicode=False) if v and p == p else None
        if m != (cur[0] if cur else None):
            if cur and t - cur[1] > 0.08:
                notes.append(dict(note=cur[0], start=round(float(cur[1]), 2), dur=round(float(t - cur[1]), 2)))
            cur = (m, t) if m else None
    return notes


def key_and_chords(y, sr, origin, bar, dur):
    import librosa
    ch = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512)
    ct = librosa.times_like(ch, sr=sr, hop_length=512)
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    mi = np.array([6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    c = ch.mean(1)
    keys = sorted([(np.corrcoef(np.roll(maj, k), c)[0, 1], NOTES[k] + " major") for k in range(12)] +
                  [(np.corrcoef(np.roll(mi, k), c)[0, 1], NOTES[k] + " minor") for k in range(12)])[::-1]
    tmpl = {}
    for k in range(12):
        for q, iv in [("", [0, 4, 7]), ("m", [0, 3, 7]), ("7", [0, 4, 7, 10]), ("m7", [0, 3, 7, 10]), ("maj7", [0, 4, 7, 11])]:
            v = np.zeros(12); v[[(k + i) % 12 for i in iv]] = 1; tmpl[NOTES[k] + q] = v / np.linalg.norm(v)
    chords = []
    i = 0
    while origin + i * bar / 2 < dur:
        a = origin + i * bar / 2; m = (ct >= a) & (ct < a + bar / 2); i += 1
        if m.sum() < 3:
            continue
        v = ch[:, m].mean(1); v = v / (np.linalg.norm(v) + 1e-9)
        chords.append(dict(t=round(float(a), 2), chord=max(tmpl, key=lambda k: tmpl[k] @ v)))
    return [dict(key=k, score=round(float(s), 2)) for s, k in keys[:4]], chords


def syllables(y, sr, origin, bar):
    import librosa, scipy.signal as sg
    b16 = bar / 16
    hop = 110
    yb = sg.sosfilt(sg.butter(4, [250, 3000], 'band', fs=sr, output='sos'), y)
    env = sg.savgol_filter(librosa.feature.rms(y=yb, frame_length=1024, hop_length=hop)[0], 9, 2)
    fps = sr / hop
    pk, _ = sg.find_peaks(env, distance=int(0.09 * fps), prominence=env.max() * 0.06)
    ons = []
    for p in pk:
        i = p
        while i > 0 and env[i] > env[p] * 0.5:
            i -= 1
        ons.append(i / fps)
    f0, vf, _ = librosa.pyin(y, fmin=80, fmax=800, sr=sr, frame_length=2048, hop_length=256)
    tt = librosa.times_like(f0, sr=sr, hop_length=256)
    out = []
    for t in ons:
        m = (tt >= t) & (tt < t + 0.12) & vf
        note = librosa.hz_to_note(np.nanmedian(f0[m]), unicode=False) if m.sum() >= 2 else None
        g = (t - origin) / b16
        out.append(dict(t=round(float(t), 3), step=int(round(g)), off_ms=round(float((g - round(g)) * b16 * 1000)), note=note))
    return out


def pos(t, origin, bar):
    beat = bar / 4; b = (t - origin) / beat; k = round(b)
    return int(k // 4) + 1, k % 4 + 1, round((b - k) * beat * 1000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--breakdown", help="rea-video breakdown.json: adds cut and SFX timing vs the beat")
    ap.add_argument("--phrase", type=int, default=4, help="bars per phrase in the vocal table")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import librosa
    mix, stems = separate(a.src, a.out)
    print("beats…", file=sys.stderr)
    bt = beats(mix, stems["drums"])
    sr = 22050
    st = {k: librosa.load(p, sr=sr, mono=True)[0] for k, p in stems.items()}
    dur = len(st["drums"]) / sr
    bar, origin = bt["bar"], bt["origin"]
    rows = bar_map(st, sr, origin, bar, dur)
    loud = max(r["drums"] for r in rows)
    drum_bars = [r for r in rows if r["drums"] > loud - 6 and r["start"] + bar <= dur]  # full-groove bars only
    grid = drum_grid(st["drums"], sr, [r["start"] for r in drum_bars], bar) if len(drum_bars) >= 2 else None
    print("bass, key, vocals…", file=sys.stderr)
    bass = bass_notes(st["bass"], sr)
    keys, chords = key_and_chords(st["other"] + st["bass"], sr, origin, bar, dur)
    syl = syllables(st["vocals"], sr, origin, bar)
    cuts, sfx = [], []
    if a.breakdown and os.path.exists(a.breakdown):
        bd = json.load(open(a.breakdown))
        cuts = [s.get("start") for s in bd.get("shots", [])[1:] if s.get("start") is not None]
        sx = bd.get("audio", {}).get("sfx") or []
        for e in (sx.get("events", []) if isinstance(sx, dict) else sx):
            t = e.get("t", e.get("time", e.get("start")))
            if t is not None:
                sfx.append(float(t))

    res = dict(bpm=round(bt["bpm"], 2), bar_s=round(bar, 4), grid_origin_s=round(origin, 3),
               drums_first_downbeat=bt["drums_first_downbeat"], keys=keys, bar_map=rows, drum_grid=grid,
               bass_notes=bass, chords=chords, syllables=syl, cuts=cuts, sfx=sfx)
    json.dump(res, open(os.path.join(a.out, "beat.json"), "w"), indent=1)

    L = [f"# Beat analysis: {os.path.basename(a.src)}", "",
         f"- **Tempo {bt['bpm']:.1f} BPM**, 4/4, bar {bar:.3f} s, 16th {bar / 16 * 1000:.0f} ms (beat_this downbeats, line fit"
         f"{' on the drum stem' if len(bt['downbeats_drums']) >= 6 else ' on the mix'}). Grid origin {origin:.2f} s.",
         f"- **Key** (Krumhansl on chroma of bass+other): " + ", ".join(f"{k['key']} {k['score']}" for k in keys[:3]),
         "", "## Arrangement, bar by bar (RMS dB per Demucs stem, # = playing)", "",
         "| bar | start | drums | bass | vocals | other |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['bar']} | {r['start']:.1f} | " + " | ".join(f"{r[k]:.0f}{' #' if r[k] > -35 else ''}" for k in ["drums", "bass", "vocals", "other"]) + " |")
    if grid:
        L += ["", f"## Drum pattern (16 steps, average over {len(drum_bars)} drum bars)", "", "```"]
        for n in ["kick", "snare/clap", "hats"]:
            L.append(f"{n:11s} " + " ".join(glyph(v) for v in grid[n]["steps"]) + "   " + " ".join(f"{v:.2f}" for v in grid[n]["steps"]))
        L += [f"{'':11s} {STEPS}", "```", f"Swing: the off-16th hat sits at ~{grid['swing_pct']}% of each 8th (50 = straight, 66 = triplet shuffle)."]
    L += ["", "## Bass notes (pYIN on the bass stem)", "", ", ".join(f"{n['note']} @{n['start']}s ({n['dur']}s)" for n in bass) or "(none)",
          "", "## Chords per half bar (chroma templates, rough)", "", " ".join(f"{c['t']}:{c['chord']}" for c in chords)]
    L += ["", f"## Vocal syllables per {a.phrase}-bar phrase", "", "| bars | start | syll/s | median off 16th grid | on 8ths | pitches |", "|---|---|---|---|---|---|"]
    ph = bar * a.phrase
    k = 0
    while origin + k * ph < dur:
        s0, s1 = origin + k * ph, origin + (k + 1) * ph
        ss = [s for s in syl if s0 <= s["t"] < s1]
        if ss:
            off = np.median([abs(s["off_ms"]) for s in ss]); on8 = np.mean([s["step"] % 2 == 0 for s in ss]) * 100
            notes = " ".join(s["note"] or "·" for s in ss)
            L.append(f"| {k * a.phrase + 1}-{(k + 1) * a.phrase} | {s0:.1f} | {len(ss) / ph:.1f} | {off:.0f} ms | {on8:.0f}% | {notes} |")
        k += 1
    L.append(f"\nRandom timing would sit ~{bar / 64 * 1000:.0f} ms off the 16th grid on average.")
    if cuts or sfx:
        L += ["", "## Picture and SFX vs the beat", "", "| event | time | bar.beat | off beat |", "|---|---|---|---|"]
        for name, ts in [("cut", cuts), ("sfx", sfx)]:
            for t in ts:
                b, be, ms = pos(t, origin, bar)
                L.append(f"| {name} | {t:.2f} | {b}.{be} | {ms:+d} ms |")
    open(os.path.join(a.out, "beat.md"), "w").write("\n".join(L) + "\n")
    print(os.path.join(a.out, "beat.md"))


if __name__ == "__main__":
    main()
