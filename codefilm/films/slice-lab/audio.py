#!/usr/bin/env python3
"""Soundtrack for slice-lab, one material at a time, synthesised from numbers only (numpy). No samples, no stock music.

  node engine/render.mjs films/slice-lab --events --query obj=stone --prefix stone   -> out/stone_events.json
  python3 films/slice-lab/audio.py films/slice-lab/out/stone_events.json films/slice-lab/out/stone.wav

Every object names a sound profile in objects.js (`sound: 'stone'`). A profile is four synthesis recipes:
  cut    the knife going through the material (one per slice)
  chop   a lengthwise cut (deeper, the knife hits the board)
  land   one cube landing (very short: there are thousands)
  bed    the "pour" texture under many landings: band of noise + optional grains
plus the music mood (kitchen groove / space pad) and the room (small kitchen / long space tail).
"""
import json, os, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'objects'))
from sounds import *   # noqa: E402,F403  material profiles (PROFILES) and synthesis helpers, shared with infinite-slice

EV = json.load(open(sys.argv[1]))
OUTWAV = sys.argv[2]
DUR = EV['duration']
N = int(DUR * SR) + SR
rng = np.random.default_rng(7)

P = PROFILES.get(EV['sound'], P_crisp)()
print('sound profile:', EV['sound'])

# ---------------------------------------------------------------- place the cues
sfx = np.zeros(N); bed = np.zeros(N)
CUT = [P['cut'](np.random.default_rng(10 + i)) for i in range(8)]
CHOP = [P['chop'](np.random.default_rng(50 + i)) for i in range(6)]
LAND = [P['land'](np.random.default_rng(100 + i)) for i in range(16)]

def strokes(times, kern, g0, gap0):   # faster strokes -> each one quieter, so a fast run stays at an even loudness
    times = np.array(times)
    if not len(times): return
    gaps = np.diff(np.concatenate([[times[0] - 0.5], times]))
    for k, (t, gp) in enumerate(zip(times, gaps)):
        add(sfx, kern[k % len(kern)], t, g0 * min(1.0, (gp / gap0) ** 0.5))
strokes(EV['slices'], CUT, 0.55, 0.05)
strokes(EV['dice'], CHOP, 0.7, 0.06)

lands = np.array(EV['lands'])
if len(lands):
    g = 0.5 * (100 / max(len(lands), 100)) ** 0.35
    for k, t in enumerate(lands):
        add(sfx, LAND[k % len(LAND)], t + 0.002 * rng.standard_normal(), g * (0.5 + rng.random()))
    hist = np.zeros(N)
    np.add.at(hist, np.minimum((lands * SR).astype(int), N - 1), 1.0)
    rate = np.clip(fftconvolve(hist, np.hanning(int(0.08 * SR)), mode='same'), 0, None)
    rate /= rate.max() + 1e-9
    lo, hi, lvl = P['bed']
    bed += bp(rng.standard_normal(N), lo, hi) * rate ** 0.7 * lvl
    if P.get('grains'):          # sparse extra grains so the pour has texture (gravel, shards, ice)
        for t in rng.choice(lands, size=min(len(lands), 2500), replace=False):
            add(bed, LAND[rng.integers(len(LAND))], t + 0.01 * rng.standard_normal(), 0.06 * rng.random())
    if P.get('rumble'):
        bed += lp(rng.standard_normal(N), 120) * rate ** 0.5 * P['rumble'] * 3
tt = np.arange(N) / SR
if P.get('wind'):                # slow cosmic wind under the whole clip
    w = bp(rng.standard_normal(N), 200, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * tt) * np.sin(2 * np.pi * 0.07 * tt + 1))
    bed += w * 0.05

# a soft bell when the heap settles
if len(lands):
    t = T(3.0)
    bell = modes(t, [880, 1760, 2640, 3700], [1.4, 0.7, 0.45, 0.3], [1, 0.5, 0.25, 0.12]) * env(t, 0.002, 10)
    add(sfx, bell * 0.12, lands[-1] + 0.15)

# ---------------------------------------------------------------- music
mus = np.zeros(N)
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]     # Am F C G
if P.get('music') == 'space':    # slow pad, glassy arpeggio, a soft heartbeat kick; 96 BPM
    beat = 60 / 96; bar = 4 * beat
    for b in range(int(DUR / bar) + 1):
        ch = chords[b % 4]; t0 = b * bar
        t = T(bar + 1.5)
        pad = sum(np.sin(2 * np.pi * mtof(m - 12) * t * d) for m in ch for d in (0.996, 1.004))
        pad *= np.minimum(1, t / 0.8) * np.minimum(1, (t[-1] - t) / 1.0) * 0.022
        add(mus, lp(pad, 1400), t0)
        for e in range(8):
            m = ch[[0, 2, 3, 1, 2, 3, 1, 2][e]] + 12
            t = T(1.0)
            add(mus, (sine(mtof(m), t) + 0.25 * sine(mtof(m) * 3, t)) * env(t, 0.003, 0.35) * 0.03, t0 + e * beat / 2)
        for q in (0, 2):
            t = T(0.3)
            add(mus, sine(45 + 40 * np.exp(-t / 0.04), t) * env(t, 0.002, 0.12) * 0.16, t0 + q * beat)
else:                            # kitchen groove: A minor 148 BPM, as in carrot-slice
    beat = 60 / 148; bar = 4 * beat
    for b in range(int(DUR / bar) + 1):
        ch = chords[(b // 2) % 4]; t0 = b * bar
        t = T(bar + 0.4)
        pad = sum(np.sin(2 * np.pi * mtof(m) * t * d) for m in ch for d in (0.997, 1.003))
        pad *= np.minimum(1, t / 0.4) * np.minimum(1, (t[-1] - t) / 0.4) * 0.025
        add(mus, lp(pad, 1800), t0)
        for e in range(8):
            m = ch[[0, 1, 2, 3, 2, 1, 2, 3][e]] + 12
            t = T(0.5)
            add(mus, (sine(mtof(m), t) + 0.3 * sine(2 * mtof(m), t)) * env(t, 0.002, 0.18) * 0.05, t0 + e * beat / 2)
        for q in range(4):
            tb = t0 + q * beat
            if q in (0, 2):
                t = T(0.25)
                add(mus, sine(50 + 70 * np.exp(-t / 0.03), t) * env(t, 0.001, 0.09) * 0.22, tb)
            for h in (0, 0.5):
                t = T(0.05)
                add(mus, hp(rng.standard_normal(len(t)), 7000) * env(t, 0.0005, 0.012) * (0.035 if h else 0.05), tb + h * beat)
mus *= np.clip(np.minimum(tt / 0.3, (DUR - tt) / 1.2), 0, 1)

# ---------------------------------------------------------------- mix
tail = P.get('room', 0.08)       # seconds of reverb decay: kitchen ~0.08, space ~0.8
nr = int(min(3.0, tail * 4 + 0.2) * SR)
room = np.exp(-np.arange(nr) / SR / tail) * rng.standard_normal(nr)
room /= np.sqrt((room ** 2).sum())
wet = fftconvolve(sfx, room, mode='full')[:N] * (0.25 if tail < 0.2 else 0.35)
mix = mus * 0.7 + sfx + wet + bed
mix = mix[: int(DUR * SR)]
mix = np.tanh(mix / (np.percentile(np.abs(mix), 99.9) * 1.1)) * 0.9
st = np.stack([mix, np.concatenate([[0] * 24, mix[:-24]])], axis=1)
os.makedirs(os.path.dirname(os.path.abspath(OUTWAV)), exist_ok=True)
wavfile.write(OUTWAV, SR, (st * 32767).astype(np.int16))
print('wrote', OUTWAV, f'{DUR:.1f}s')
