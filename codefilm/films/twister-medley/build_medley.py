"""Medley of the channel's six best Thai tongue-twister songs (all Suno, B-flat, ~135 BPM), joined on the bar grid.
Tempo and downbeat of every song were measured from the kick drum (low-band onset folded on the bar), not taken from the
old scripts (tatee is really 136.0, not 135.2). Each song is resampled to TARGET BPM (<0.5 % speed change), so source bar n
lands on the medley grid. A segment = source bars [a, b); its pickup (vocal start before bar a, q bars) is played over the
end of the previous segment, which is cut where that pickup starts: phrases are chosen so the outgoing line has ended there.
Writes medley.wav (-14 LUFS) and medley.json (where each segment sits, for the film).
Run: <venv with numpy, soundfile, librosa> python build_medley.py"""
import json, os, subprocess
import numpy as np, soundfile as sf, librosa
D = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(D, "..")
SR, TARGET = 48000, 135.5
SONGS = {   # file, measured bpm, measured downbeat (s)
    "tatee":   ("gorgai-auto/episodes/tatee-palm-full/song.mp3", 136.0, 0.904),
    "clam":    ("gorgai-auto/episodes/clam-bear/song.mp3", 135.76, 0.405),
    "bowl":    ("bowl-flip/song.mp3", 135.0, 0.244),
    "soldier": ("soldier-cement-suno/song.mp3", 135.18, 0.843),
    "giant":   ("giant-chase/song.mp3", 134.82, 0.742),
    "taro":    ("gorgai-auto/episodes/taro-yam/song.mp3", 135.32, 0.85),
}
SEGS = [   # song, a, b (source bars), q = pickup bars before a (refined by onset_q), label
    ("tatee", 0, 6, 0.512, "tatee hook x2 + can you say"),          # q = whole intro before bar 0 (song starts at 0 s)
    ("soldier", 20, 26, 0.48, "soldier chant x3"),                  # the chant, not the drop: the drop is all "three times fast!" ad-libs
    ("clam", 0, 5, 0.229, "clam hook (2 lines)"),
    ("clam", 27, 33, 0.30, "clam chant x3"),
    ("taro", 20, 28, 0.18, "taro chant x3"),
    ("bowl", 18, 24, 0.04, "bowl rapid chant x6"),
    ("giant", 21, 28, 0.04, "giant: Gor Gai on the decks + drop"),
    ("tatee", 37, None, 0.20, "tatee finale: stumble, party, your turn"),
]
BM = 240 / TARGET
cache = {}
def song(k):
    if k not in cache:
        f, bpm, O = SONGS[k]
        y, sr = librosa.load(os.path.join(F, f), sr=SR, mono=False)
        r = TARGET / bpm                                      # play r x faster: resample to SR/r and treat as SR
        y = librosa.resample(y, orig_sr=SR, target_sr=int(round(SR / r)), res_type="soxr_hq")
        cache[k] = (y, O / r)                                 # downbeat moves with the speed change
    return cache[k]
def onset_q(k, a, q):
    """The pickups above come from subtitle times, which run early (clam's file opens with 0.36 s of silence and its first
    word lands on the downbeat). Move the cut to where sound really starts: first frame in [a - q, a + 0.1] louder than
    25 % of the segment's median level, minus 30 ms."""
    y, O = song(k); m = y.mean(0); s0 = max(0.0, O + (a - q) * BM); s1 = O + (a + 0.1) * BM
    w = m[int(s0 * SR): int(s1 * SR)]; ref = np.median(np.abs(m[int((O + a * BM) * SR): int((O + (a + 2) * BM) * SR)]))
    fr = int(0.01 * SR); lv = np.array([np.sqrt(np.mean(w[i:i + fr] ** 2)) for i in range(0, max(1, len(w) - fr), fr)])
    hit = np.argmax(lv > 0.25 * ref * 1.25) if (lv > 0.25 * ref * 1.25).any() else 0
    t = s0 + hit * 0.01 - 0.03
    return max(0.0, (O + a * BM - t) / BM)
RISER = {1}   # joins (index of the incoming segment) that get a code-made noise riser over the bar before (tatee break -> clam)
def riser(n):
    t = np.arange(n) / SR; k = t / t[-1]; noise = np.random.default_rng(3).standard_normal(n)
    sw = np.zeros(n); lp = 0.0; a = np.exp(-2 * np.pi * (300 + 7000 * k ** 2) / SR)   # one-pole low-pass opening up
    for i in range(n): lp = a[i] * lp + (1 - a[i]) * noise[i]; sw[i] = noise[i] - lp     # high-passed rising hiss
    return np.stack([sw, sw]) * (k ** 2.2) * 0.06
SEGS = [(k, a, b, (q if i == 0 else onset_q(k, a, q)), lab) for i, (k, a, b, q, lab) in enumerate(SEGS)]
for k, a, b, q, lab in SEGS: print(f"  pickup {q:5.3f} bars  {lab}")
out, plan, pos = [], [], 0.0      # pos = medley bar where the current segment's bar a sits
XF = int(0.03 * SR)   # equal-power overlap at every join (outgoing runs XF past the cut)
for i, (k, a, b, q, label) in enumerate(SEGS):
    y, O = song(k)
    s = O + (a - q) * BM if i else 0.0
    e = O + b * BM if b is not None else y.shape[1] / SR
    nq = SEGS[i + 1][3] if i + 1 < len(SEGS) else 0.0
    if b is not None: e -= nq * BM; e += XF / SR               # stop where the next pickup starts (+ the overlap)
    seg = y[:, int(s * SR): int(e * SR)].copy()
    rms = np.sqrt(np.mean(seg ** 2)); seg *= 0.12 / max(rms, 1e-6)   # level-match the songs
    if i: seg[:, :XF] *= np.sin(np.linspace(0, np.pi / 2, XF))
    if b is not None: seg[:, -XF:] *= np.cos(np.linspace(0, np.pi / 2, XF))
    else: fo = int(2.0 * SR); seg[:, -fo:] *= np.linspace(1, 0, fo)
    m0 = (pos - q) * BM if i else 0.0
    plan.append(dict(song=k, label=label, src_bars=[a, b], t0=round(m0, 3), t1=round(m0 + seg.shape[1] / SR - (XF / SR if b is not None else 0), 3), bar_a_at=round(pos * BM, 3)))
    out.append((int(round(m0 * SR)), seg))
    if b is not None: pos += b - a
    if i == 0: pos = (b - a) + 0.512                           # bar 0 of the medley grid = tatee bar 0 at 0.512 bars in
mix = np.zeros((2, max(o + g.shape[1] for o, g in out)))
for o, g in out: mix[:, o:o + g.shape[1]] += g
for j in RISER:
    e = int(plan[j]["bar_a_at"] * SR); n = int(BM * SR); mix[:, e - n:e] += riser(n)
mix /= max(1.0, np.abs(mix).max() / 0.95)
raw = os.path.join(D, "medley_raw.wav"); sf.write(raw, mix.T, SR)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1:LRA=11", "-ar", "48000", os.path.join(D, "medley.wav")], check=True)
os.remove(raw)
json.dump(dict(bpm=TARGET, bar=round(BM, 5), segments=plan, duration=round(mix.shape[1] / SR, 3)), open(os.path.join(D, "medley.json"), "w"), indent=1)
for p in plan: print(f'{p["t0"]:7.2f}-{p["t1"]:7.2f}  {p["label"]}')
print("duration", round(mix.shape[1] / SR, 2), "s")
