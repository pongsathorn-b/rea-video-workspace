#!/usr/bin/env python3
"""Soundtrack for carrot-slice, synthesised from numbers only (numpy). No samples, no stock music.

Cues come from the film itself: `node engine/render.mjs films/carrot-slice --events` writes out/events.json
(every knife impact and every cube landing, from the same formulas that draw the picture).

  music   A minor, 148 BPM: soft pad + plucked arpeggio + light kick/hat (the reference uses a stock bed at ~148 BPM in A minor)
  knife   each slice = crisp crunch (band-passed noise) + board knock; lengthwise cuts are deeper
  cubes   big cubes: one wooden "tok" each, pitched by size; small cubes: a tick per landing + a sugar-pour noise bed
  reset   a short whoosh at the start of every round, a soft bell when the last heap settles
"""
import json, os, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
SR = 48000
EV = json.load(open(os.path.join(OUT, 'events.json')))
CFG = json.load(open(os.path.join(HERE, 'rounds.json')))
DUR = sum(r['dur'] for r in CFG['rounds'])
N = int(DUR * SR) + SR
rng = np.random.default_rng(7)

def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, order=2):
    return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, order=2):
    return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x)
def env(n, a, d):            # attack / exponential decay, in seconds
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def add(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0: return
    j = min(len(buf), i + len(x))
    buf[i:j] += g * x[: j - i]

# ---------------------------------------------------------------- one-shot kernels (a few variants each)
def crunch(seed):
    r = np.random.default_rng(seed); n = int(0.06 * SR)
    noise = bp(r.standard_normal(n), 1800, 7500) * env(n, 0.0008, 0.012)
    crisp = hp(r.standard_normal(n), 6000) * env(n, 0.0003, 0.004) * 0.6
    t = np.arange(n) / SR
    knock = np.sin(2 * np.pi * (170 + 40 * r.random()) * t) * env(n, 0.001, 0.035) * 0.8
    return noise + crisp + knock
def dice_chop(seed):
    r = np.random.default_rng(seed); n = int(0.12 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (115 + 20 * r.random()) * t) * env(n, 0.001, 0.06)
    wood = bp(r.standard_normal(n), 400, 2400) * env(n, 0.0008, 0.02) * 0.8
    edge = bp(r.standard_normal(n), 2500, 8000) * env(n, 0.0005, 0.01) * 0.6
    return body + wood + edge
def tok(size, seed):          # a cube of edge `size` (scene units) landing on wood / other cubes
    r = np.random.default_rng(seed); n = int(0.08 * SR)
    t = np.arange(n) / SR
    f = np.clip(95 / max(size, 0.005), 300, 5200) * (0.9 + 0.2 * r.random())
    tone = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.7 * t)) * env(n, 0.0004, 0.008 + 0.06 * min(size, 0.3))
    click = hp(r.standard_normal(n), 3000) * env(n, 0.0002, 0.002) * 0.5
    return tone + click
CR = [crunch(i) for i in range(8)]
DC = [dice_chop(100 + i) for i in range(6)]

sfx = np.zeros(N); bed = np.zeros(N)

for ri, R in enumerate(EV):
    # knife: when strokes get faster than ~20/s they merge into a buzz, so each hit gets quieter (constant loudness)
    sl = np.array(R['slices'])
    gaps = np.diff(np.concatenate([[sl[0] - 0.5], sl])) if len(sl) else []
    for k, (t, gp) in enumerate(zip(sl, gaps)):
        add(sfx, CR[k % len(CR)], t, 0.55 * min(1.0, (gp / 0.05) ** 0.5))
    dc = np.array(R['dice'])
    gaps = np.diff(np.concatenate([[dc[0] - 0.5], dc]))
    for k, (t, gp) in enumerate(zip(dc, gaps)):
        add(sfx, DC[k % len(DC)], t, 0.7 * min(1.0, (gp / 0.06) ** 0.5))

    # cubes landing
    lands = np.array(R['lands']); size = R['cube']
    if len(lands):
        if len(lands) < 3000:
            kern = [tok(size, 1000 * ri + i) for i in range(10)]
            g = 0.5 if len(lands) < 100 else 0.5 * (100 / len(lands)) ** 0.35
            for k, t in enumerate(lands):
                add(sfx, kern[k % 10], t + 0.002 * rng.standard_normal(), g * (0.7 + 0.6 * rng.random()))
        else:
            kern = [tok(size, 1000 * ri + i)[: int(0.02 * SR)] for i in range(12)]
            g = 0.5 * (100 / len(lands)) ** 0.35
            for k, t in enumerate(lands):
                add(sfx, kern[k % 12], t, g * (0.5 + rng.random()))
        # sugar-pour bed: noise shaped by the landing rate (the film shows far more cubes than are drawn)
        hist = np.zeros(N)
        np.add.at(hist, np.minimum((lands * SR).astype(int), N - 1), 1.0)
        rate = fftconvolve(hist, np.hanning(int(0.08 * SR)), mode='same')
        rate = np.clip(rate, 0, None); rate /= rate.max() + 1e-9
        level = {True: 0.05, False: 0.22}[R['exact'] and size > 0.05]
        bed += bp(rng.standard_normal(N), 1500, 9000) * rate ** 0.7 * level

    # round reset whoosh (from round 2 on) and a bell when the heap settles
    if ri > 0:
        n = int(0.45 * SR); t = np.arange(n) / SR
        w = bp(rng.standard_normal(n), 500, 4000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.25
        add(sfx, w, R['start'] - 0.2)
    if ri == len(EV) - 1:
        n = int(3.0 * SR); t = np.arange(n) / SR
        bell = sum(a * np.sin(2 * np.pi * 880 * m * t) * np.exp(-t / (1.4 / m)) for a, m in [(1, 1), (0.5, 2.0), (0.25, 3.0), (0.12, 4.2)])
        add(sfx, bell * env(n, 0.002, 10) * 0.12, lands[-1] + 0.15)

# ---------------------------------------------------------------- music: A minor, 148 BPM
BPM = 148; beat = 60 / BPM
mus = np.zeros(N)
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]     # Am  F  C  G
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
bar = 4 * beat
nbars = int(DUR / bar) + 1
for b in range(nbars):
    ch = chords[(b // 2) % 4]; t0 = b * bar
    # pad (two bars per chord, retriggered softly every bar)
    n = int(bar * SR) + int(0.4 * SR); t = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * mtof(m) * t * d) for m in ch for d in (0.997, 1.003))
    pad *= np.minimum(1, t / 0.4) * np.minimum(1, (n / SR - t) / 0.4) * 0.025
    add(mus, lp(pad, 1800), t0)
    # plucked arpeggio, eighth notes
    for e in range(8):
        m = ch[[0, 1, 2, 3, 2, 1, 2, 3][e]] + 12
        n = int(0.5 * SR); t = np.arange(n) / SR
        f = mtof(m)
        p = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * env(n, 0.002, 0.18) * 0.05
        add(mus, p, t0 + e * beat / 2)
    # kick on 1 and 3, hats on eighths
    for q in range(4):
        tb = t0 + q * beat
        if q in (0, 2):
            n = int(0.25 * SR); t = np.arange(n) / SR
            add(mus, np.sin(2 * np.pi * (50 + 70 * np.exp(-t / 0.03)) * t) * env(n, 0.001, 0.09) * 0.22, tb)
        for h in (0, 0.5):
            n = int(0.05 * SR)
            add(mus, hp(rng.standard_normal(n), 7000) * env(n, 0.0005, 0.012) * (0.035 if h else 0.05), tb + h * beat)
# fade the bed out at the end, starting once the last heap settles
fade_t0 = EV[-1]['lands'][-1] if EV[-1]['lands'] else DUR - 3
tt = np.arange(N) / SR
mus *= np.clip(1 - (tt - fade_t0) / (DUR - fade_t0), 0, 1)

# ---------------------------------------------------------------- mix
room = np.exp(-np.arange(int(0.35 * SR)) / SR / 0.08) * rng.standard_normal(int(0.35 * SR))
room /= np.sqrt((room ** 2).sum())
wet = fftconvolve(sfx, room, mode='full')[:N] * 0.25
mix = mus * 0.9 + sfx + wet + bed
mix = mix[: int(DUR * SR)]
mix = np.tanh(mix / (np.percentile(np.abs(mix), 99.9) * 1.1)) * 0.9      # soft limiter
st = np.stack([mix, np.concatenate([[0] * 24, mix[:-24]])], axis=1)      # tiny Haas widening
os.makedirs(OUT, exist_ok=True)
wavfile.write(os.path.join(OUT, 'audio.wav'), SR, (st * 32767).astype(np.int16))
print('wrote', os.path.join(OUT, 'audio.wav'), f'{DUR:.1f}s')
