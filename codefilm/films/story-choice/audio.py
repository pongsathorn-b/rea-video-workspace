#!/usr/bin/env python3
"""Soundtrack for a story-choice episode: rain, heartbeat, a dark pad, thunder and cut whooshes,
all synthesised here (no samples, no library music).  Reads the same shot list as the picture.

    node render.mjs --episode night-flood --events      # -> out/events.json
    python3 audio.py --episode night-flood              # -> out/audio.wav  (-14 LUFS)

The cue list comes from the renderer so every hit lands on a cut, not next to it.
"""
import argparse, json, math
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

HERE = Path(__file__).resolve().parent
SR = 48000
ap = argparse.ArgumentParser()
ap.add_argument('--episode', default='night-flood')
A = ap.parse_args()

EP = json.loads((HERE / 'episodes' / f'{A.episode}.json').read_text())
EV = json.loads((HERE / 'out' / 'events.json').read_text())
DUR = EP['duration']
N = int(round(DUR * SR))
rng = np.random.default_rng(5)
L = np.zeros(N); R = np.zeros(N)          # two mono buses, panned on the way in
t_of = lambda d: np.arange(int(d * SR)) / SR
flt = lambda x, f, k, o=2: sosfilt(butter(o, f, k, fs=SR, output='sos'), x)
sec = lambda d: np.arange(int(d * SR)) / SR


def put(t, x, g=1.0, pan=0.0):
    """Mix a mono clip into the stereo field at time t (seconds)."""
    i = int(round(t * SR))
    if i < 0:
        x = x[-i:]; i = 0
    x = x[:N - i]
    if not len(x):
        return
    a = (pan + 1) * math.pi / 4
    L[i:i + len(x)] += x * g * math.cos(a)
    R[i:i + len(x)] += x * g * math.sin(a)


def env(d, a=0.01, r=0.3):
    t = sec(d)
    return np.minimum(1, t / max(a, 1e-4)) * np.minimum(1, np.maximum(0, (d - t) / max(r, 1e-4)))


# ---------------------------------------------------------------- rain bed
def rain(d, bright=1.0):
    x = rng.standard_normal(int(d * SR))
    x = flt(x, [380, 7200], 'bandpass', 1) * 0.5 + flt(x, 5200, 'highpass') * 0.55 * bright
    # gusts: slow random amplitude, so it breathes instead of hissing flat
    t = sec(d)
    g = 0.55 + 0.45 * np.sin(2 * np.pi * 0.07 * t + 1.1) * np.sin(2 * np.pi * 0.023 * t)
    return x * g * 0.35


put(3.0, rain(DUR - 3.0), 0.42, -0.15)
put(3.0, rain(DUR - 3.0), 0.40, 0.15)          # second, decorrelated copy -> wide stereo rain
# a short rain pre-roll under the two title cards
put(0.0, rain(3.0), 0.26, 0.0)

# ---------------------------------------------------------------- thunder
def thunder(d=3.2):
    t = sec(d)
    body = np.sin(2 * np.pi * (34 * t + 6 * (1 - np.exp(-t * 3)))) * np.exp(-t / 0.9)
    rumble = flt(rng.standard_normal(len(t)), 160, 'lowpass') * np.exp(-t / 1.1) * 1.6
    crack = flt(rng.standard_normal(len(t)), 1800, 'highpass') * np.exp(-t / 0.05) * 0.5
    return np.tanh((body * 0.8 + rumble + crack) * 1.2)


for c in EV['cues']:
    if c['k'] == 'thunder':
        put(c['t'], thunder(), 0.55, rng.uniform(-0.35, 0.35))

# ---------------------------------------------------------------- heartbeat
def thump(f=52, d=0.28):
    t = sec(d)
    return np.sin(2 * np.pi * (f * t - 14 * t * t)) * np.exp(-t / 0.06) + 0.3 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.03)


t = 6.0
while t < 22.4:                                   # 66 -> 104 BPM as the panic rises
    bpm = 66 + (t - 6) / 16.4 * 40
    put(t, thump(), 0.5, -0.05); put(t + 0.16, thump(46, 0.24), 0.32, 0.05)
    t += 60 / bpm

# ---------------------------------------------------------------- pad + sub
def pad(freqs, d, detune=0.004):
    t = sec(d)
    x = np.zeros(len(t))
    for f in freqs:
        for k in (-1, 0, 1):
            x += np.sin(2 * np.pi * f * (1 + k * detune) * t + k) / (3 * len(freqs))
    return x * env(d, 1.2, 1.8)


def chord(name):
    return {'Am': [110.0, 130.81, 164.81], 'F': [87.31, 130.81, 174.61],
            'Dm': [73.42, 110.0, 146.83], 'E': [82.41, 123.47, 164.81]}[name]


for t0, name, g in [(3.0, 'Am', 0.30), (7.6, 'F', 0.30), (12.0, 'Dm', 0.32), (15.6, 'E', 0.34), (19.8, 'Am', 0.4),
                    (24.2, 'F', 0.34), (28.8, 'Dm', 0.34), (33.2, 'E', 0.36), (37.6, 'Am', 0.4), (42.4, 'F', 0.3)]:
    d = min(4.6, DUR - t0)
    put(t0, pad(chord(name), d), g, -0.1)
    put(t0, pad(chord(name), d, 0.007), g * 0.85, 0.12)
# sub pulse on the beat from the reveal onward
t = 19.8
while t < DUR - 1:
    x = np.sin(2 * np.pi * 41.2 * sec(0.7)) * np.exp(-sec(0.7) / 0.22) * env(0.7, 0.005, 0.2)
    put(t, x, 0.5, 0.0)
    t += 60 / 92

# ---------------------------------------------------------------- cues from the picture
def whoosh(d=0.5):
    x = flt(flt(rng.standard_normal(int(d * SR)), 420, 'highpass'), 3600, 'lowpass')
    t = sec(d)
    return x * (t / d) ** 1.6 * np.minimum(1, (d - t) / 0.06) * 0.55


def sting(d=1.6):
    x = np.sin(2 * np.pi * (58 * sec(d) + 8 * (1 - np.exp(-sec(d) * 5)))) * np.exp(-sec(d) / 0.5)
    n = flt(rng.standard_normal(int(d * SR)), 900, 'lowpass') * np.exp(-sec(d) / 0.25) * 0.5
    return np.tanh((x + n) * 1.4)


def riser(d=1.4):
    t = sec(d)
    return (np.sin(2 * np.pi * (220 + 700 * (t / d) ** 2) * t) * 0.3 + flt(rng.standard_normal(len(t)), 2200, 'highpass') * 0.35) * (t / d) ** 2


def impact(d=2.2):
    t = sec(d)
    body = np.sin(2 * np.pi * (44 * t + 10 * (1 - np.exp(-t * 9)))) * np.exp(-t / 0.5)
    tail = flt(rng.standard_normal(len(t)), 700, 'lowpass') * np.exp(-t / 0.6) * 0.5
    return np.tanh((body + tail) * 1.5)


def shimmer(d=2.0):
    t = sec(d)
    return sum(np.sin(2 * np.pi * f * t) / (i + 2) for i, f in enumerate((880, 1174.7, 1568, 2093))) * env(d, 0.05, 1.2) * 0.12


def tick(d=0.03):
    return flt(rng.standard_normal(int(d * SR)), 3000, 'highpass') * np.exp(-sec(d) / 0.004) * 0.3


for c in EV['cues']:
    k, t0 = c['k'], c['t']
    if k == 'whoosh':
        put(t0 - 0.12, whoosh(), 0.5, rng.uniform(-0.4, 0.4))
    elif k == 'sting':
        put(t0, sting(), 0.7, 0.0)
    elif k == 'riser':
        put(t0 - 1.35, riser(), 0.55, 0.1)
    elif k == 'impact':
        put(t0, impact(), 0.75, 0.0)
    elif k == 'battery':
        for i in range(3):                     # low-battery beeps
            put(t0 + 0.15 + i * 0.26, tick(0.05) + np.sin(2 * np.pi * 1450 * sec(0.05)) * np.exp(-sec(0.05) / 0.01) * 0.2, 0.5, 0.0)
    elif k == 'shimmer':
        put(t0, shimmer(), 0.5, 0.0)

# ---------------------------------------------------------------- mix + loudness
mix = np.stack([L, R], 1)
mix = np.tanh(mix * 1.1)                        # gentle bus saturation
peak = np.abs(mix).max()
if peak > 0:
    mix /= peak / 0.94
# -14 LUFS integrated (BS.1770 style: K-weighting + gated mean square)
def k_weight(x):
    y = sosfilt(butter(2, 1500, 'highpass', fs=SR, output='sos'), x, axis=0)
    return sosfilt(butter(2, 38, 'highpass', fs=SR, output='sos'), y, axis=0)


w = k_weight(mix)
blk, hop = int(0.4 * SR), int(0.1 * SR)
ms = np.array([np.mean(w[i:i + blk] ** 2) for i in range(0, len(w) - blk, hop)])
ms = ms[ms > 0]
lufs = -0.691 + 10 * np.log10(np.mean(ms))
mix *= 10 ** ((-14.0 - lufs) / 20)
# soft ceiling: keep the loudness target without squaring off the peaks
mix = np.tanh(mix / 0.89) * 0.89

out = HERE / 'out'; out.mkdir(exist_ok=True)
wavfile.write(out / 'audio.wav', SR, (mix * 32767).astype(np.int16))
print(f'audio -> {out / "audio.wav"}  {DUR}s  measured {lufs:.1f} LUFS -> normalised to -14')
