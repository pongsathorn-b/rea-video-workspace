#!/usr/bin/env python3
"""Seamless medley of several channel songs (Suno, same key, ~same BPM), joined on one bar grid.
Technique (first used for codefilm/films/twister-medley, approved by the user 2026-12-14):
  1. MEASURE every song from its audio, never from old scripts (tatee-palm is 136.0 BPM, its script said 135.2):
     BPM = the tempo whose beat grid best fits the kick (low-band onset), downbeat = the strongest of the 4 beats; key from chroma.
  2. MAP the subtitle lines of each song to bar numbers (bars <config>) and pick segments [a, b) in whole bars:
     hooks, chants, drops. Leave out stretches the user finds repetitive (e.g. a drop full of "three times fast!" ad-libs).
  3. BUILD: resample each song to one target BPM (speed change < 0.5 %, no time-stretch artefacts) so source bar n lands on
     the medley grid; each segment's pickup (the vocal that starts before bar a) is found from the AUDIO (first frame louder
     than a quarter of the segment level; subtitle times run early and a file can open with silence), the outgoing segment is
     cut exactly there with a 30 ms equal-power overlap, every segment is level-matched, a code-made noise riser goes over the
     bar before chosen joins (into a full beat after a drumless break), then loudnorm -14 LUFS.
     Order segments so the incoming pickup fits in the outgoing tail (the gap between its last sung line and bar b): `bars` prints both.
  4. CHECK: beat-to-beat intervals across every join (should stay within a few ms of one beat) and the level at each join.
     You cannot listen: send the MP3 and ask the user to check each join by time.
Usage (needs numpy, soundfile, librosa: e.g. a venv with `pip install librosa soundfile`):
  medley.py measure <audio>...                 BPM, downbeat, key of each file
  medley.py bars <config.json>                 each song's subtitle lines as bar numbers, + outgoing tail / incoming pickup per segment
  medley.py build <config.json>                -> <dir>/medley.wav, song.mp3, medley.json (segment times for the film)
  medley.py check <config.json>                beat continuity and level at every join
Config (paths relative to the config file):
  {"target_bpm": 135.5, "songs": {"key": {"file": "...mp3", "bpm": 136.0, "downbeat": 0.904, "script": "...script.json"}},
   "segments": [["key", a, b_or_null, pickup_guess_bars, "label"], ...], "riser_joins": [1]}"""
import json, os, subprocess, sys
import numpy as np

SR = 48000
XF = 0.03


def _lib():
    import librosa, soundfile
    return librosa, soundfile


def measure(path):
    librosa, _ = _lib()
    sr, hop = 22050, 128
    y, _ = librosa.load(path, sr=sr)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop)); fr = librosa.fft_frequencies(sr=sr, n_fft=2048)
    env = np.maximum(0, np.diff(S[fr < 150].sum(0), prepend=0)); T = len(env) * hop / sr
    best = None
    for bpm in np.arange(120, 150, 0.02):
        beat = 60 / bpm; g = np.arange(0, T - 1, beat); ph = np.linspace(0, beat, 60, endpoint=False)
        sc = np.array([env[np.round((g + p) * sr / hop).astype(int)].sum() for p in ph]); i = sc.argmax()
        if best is None or sc[i] > best[0]: best = (sc[i], bpm, ph[i])
    _, bpm, p = best; beat = 60 / bpm; B = 4 * beat; g = np.arange(0, T - B, B)
    bs = [env[np.round((g + p + i * beat) * sr / hop).astype(int)].sum() for i in range(4)]
    down = p + int(np.argmax(bs)) * beat
    maj = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]); mi = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    N = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    c = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(y[:sr * 90]), sr=sr).mean(1)
    key = max(((np.corrcoef(np.roll(pr, i), c)[0, 1], N[i] + m) for pr, m in ((maj, ''), (mi, 'm')) for i in range(12)))[1]
    return dict(bpm=round(float(bpm), 2), downbeat=round(float(down), 3), key=key, beat_strengths=[round(float(x / max(bs)), 2) for x in bs])


def load_cfg(path):
    cfg = json.load(open(path)); base = os.path.dirname(os.path.abspath(path))
    for s in cfg["songs"].values():
        s["file"] = os.path.join(base, s["file"])
        if s.get("script"): s["script"] = os.path.join(base, s["script"])
    cfg["_dir"] = base
    return cfg


def bars(cfg):
    for k, s in cfg["songs"].items():
        B = 240 / s["bpm"]; O = s["downbeat"]
        if not s.get("script"): continue
        sc = json.load(open(s["script"])); c0 = sc.get("clip0", 0) or 0
        print(f"== {k}  ({s['bpm']} BPM, bar {B:.4f}s, downbeat {O}s)")
        print("  " + "  ".join(f"{l['id']}@{(l['t0'] + c0 - O) / B:.2f}-{(l['t1'] + c0 - O) / B:.2f}" for l in sc["lines"] if not l.get("cue")))


class Medley:
    def __init__(self, cfg):
        self.cfg, self.T = cfg, cfg["target_bpm"]; self.BM = 240 / self.T; self.cache = {}

    def song(self, k):
        librosa, _ = _lib()
        if k not in self.cache:
            s = self.cfg["songs"][k]; r = self.T / s["bpm"]
            y, _ = librosa.load(s["file"], sr=SR, mono=False)
            if y.ndim == 1: y = np.stack([y, y])
            y = librosa.resample(y, orig_sr=SR, target_sr=int(round(SR / r)), res_type="soxr_hq")
            self.cache[k] = (y, s["downbeat"] / r)
        return self.cache[k]

    def onset_q(self, k, a, q):
        y, O = self.song(k); BM = self.BM; m = y.mean(0)
        s0 = max(0.0, O + (a - q) * BM); s1 = O + (a + 0.1) * BM
        w = m[int(s0 * SR): int(s1 * SR)]; ref = np.median(np.abs(m[int((O + a * BM) * SR): int((O + (a + 2) * BM) * SR)]))
        fr = int(0.01 * SR); lv = np.array([np.sqrt(np.mean(w[i:i + fr] ** 2)) for i in range(0, max(1, len(w) - fr), fr)])
        thr = 0.25 * ref * 1.25; hit = int(np.argmax(lv > thr)) if (lv > thr).any() else 0
        return max(0.0, (O + a * BM - (s0 + hit * 0.01 - 0.03)) / BM)

    @staticmethod
    def riser(n):
        t = np.arange(n) / SR; k = t / t[-1]; noise = np.random.default_rng(3).standard_normal(n)
        sw = np.zeros(n); lp = 0.0; a = np.exp(-2 * np.pi * (300 + 7000 * k ** 2) / SR)
        for i in range(n): lp = a[i] * lp + (1 - a[i]) * noise[i]; sw[i] = noise[i] - lp
        return np.stack([sw, sw]) * (k ** 2.2) * 0.06

    def build(self):
        _, sf = _lib(); BM = self.BM; xf = int(XF * SR)
        segs = [list(s) for s in self.cfg["segments"]]
        for i, s in enumerate(segs):
            if i: s[3] = self.onset_q(s[0], s[1], s[3])
            print(f"  pickup {s[3]:5.3f} bars  {s[4]}")
        out, plan, pos = [], [], 0.0
        for i, (k, a, b, q, label) in enumerate(segs):
            y, O = self.song(k)
            s = O + (a - q) * BM if i else max(0.0, O + (a - q) * BM)
            e = O + b * BM if b is not None else y.shape[1] / SR
            if b is not None: e -= (segs[i + 1][3] if i + 1 < len(segs) else 0) * BM; e += XF
            g = y[:, int(s * SR): int(e * SR)].copy(); g *= 0.12 / max(np.sqrt(np.mean(g ** 2)), 1e-6)
            if i: g[:, :xf] *= np.sin(np.linspace(0, np.pi / 2, xf))
            if b is not None: g[:, -xf:] *= np.cos(np.linspace(0, np.pi / 2, xf))
            else: fo = int(2.0 * SR); g[:, -fo:] *= np.linspace(1, 0, fo)
            if i == 0: pos = (O + a * BM - s) / BM                       # the medley starts with the first segment's pickup
            m0 = (pos - q) * BM if i else 0.0
            plan.append(dict(song=k, label=label, src_bars=[a, b], t0=round(m0, 3), t1=round(m0 + g.shape[1] / SR - (XF if b is not None else 0), 3), bar_a_at=round(pos * BM, 3)))
            out.append((int(round(m0 * SR)), g))
            if b is not None: pos += b - a
        mix = np.zeros((2, max(o + g.shape[1] for o, g in out)))
        for o, g in out: mix[:, o:o + g.shape[1]] += g
        for j in self.cfg.get("riser_joins", []):
            e = int(plan[j]["bar_a_at"] * SR); n = int(BM * SR); mix[:, e - n:e] += self.riser(n)
        mix /= max(1.0, np.abs(mix).max() / 0.95)
        d = self.cfg["_dir"]; raw = os.path.join(d, "medley_raw.wav"); sf.write(raw, mix.T, SR)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1:LRA=11", "-ar", "48000", os.path.join(d, "medley.wav")], check=True)
        os.remove(raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(d, "medley.wav"), "-b:a", "256k", os.path.join(d, "song.mp3")], check=True)
        json.dump(dict(bpm=self.T, bar=round(BM, 5), segments=plan, duration=round(mix.shape[1] / SR, 3)), open(os.path.join(d, "medley.json"), "w"), indent=1)
        for p in plan: print(f'{p["t0"]:7.2f}-{p["t1"]:7.2f}  {p["label"]}')
        print("duration", round(mix.shape[1] / SR, 2), "s ->", os.path.join(d, "song.mp3"))


def check(cfg):
    librosa, _ = _lib(); d = cfg["_dir"]; m = json.load(open(os.path.join(d, "medley.json"))); sr = 22050
    y, _ = librosa.load(os.path.join(d, "medley.wav"), sr=sr)
    oe = librosa.onset.onset_strength(y=y, sr=sr, hop_length=256)
    _, beats = librosa.beat.beat_track(onset_envelope=oe, sr=sr, hop_length=256, start_bpm=m["bpm"], tightness=400, units="time")
    exp = 60 / m["bpm"]; r = librosa.feature.rms(y=y, frame_length=1024, hop_length=441)[0]; t = np.arange(len(r)) * 441 / sr
    bad = 0
    for s in m["segments"][1:]:
        j = s["t0"]; i = np.searchsorted(beats, j); dev = (np.diff(beats[max(0, i - 3):i + 4]) - exp) * 1000
        lv = r[(t > j - 0.3) & (t < j + 0.3)].min() / np.median(r[(t > j - 3) & (t < j + 3)])
        flag = "  <-- check" if np.abs(dev).max() > 40 or lv < 0.25 else ""; bad += bool(flag)
        print(f"join {j:7.2f} {s['label'][:30]:30s} beat dev(ms) {' '.join(f'{x:+.0f}' for x in dev)}  min level {lv:.2f}{flag}")
    print("OK" if not bad else f"{bad} join(s) to look at (a low level can be the song's own staccato: look at the level curve)")


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "measure":
        for p in args: print(p, measure(p))
    elif cmd == "bars": bars(load_cfg(args[0]))
    elif cmd == "build": Medley(load_cfg(args[0])).build()
    elif cmd == "check": check(load_cfg(args[0]))
    else: sys.exit(__doc__)
