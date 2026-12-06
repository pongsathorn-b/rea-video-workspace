#!/usr/bin/env python3
"""Soundtrack for an infinite-slice episode, synthesised from numbers only (numpy). No samples, no stock music.

  node engine/render.mjs films/infinite-slice --events --query "obj=moon&preset=daily&seed=7" --prefix ep
  python3 films/infinite-slice/audio.py films/infinite-slice/out/ep_events.json films/infinite-slice/out/ep.wav

The material's sound (cut, chop, cube landing, pour bed) comes from codefilm/objects/sounds.py (`sound` in objects.js).
Rounds: a whoosh as each new round starts, a bell when the last heap settles.
Music: kitchen groove (food, materials) or space pad (planets, gems), transposed by the episode seed so days differ.
Loudness is normalised afterwards (-14 LUFS) by scripts/daily/build-episode.sh.
"""
import json, os, sys
import numpy as np
from scipy.signal import fftconvolve
from scipy.io import wavfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'objects'))
from sounds import (PROFILES, SR, bp, lp, hp, T, env, sine, modes, add,
                    sfx_metal_clang, sfx_blade_shatter, sfx_plasma_ignite, sfx_reveal_gasp, sfx_crowd_cheer)   # noqa: E402

EV = json.load(open(sys.argv[1]))
OUTWAV = sys.argv[2]
DUR = EV['duration']
N = int(DUR * SR) + SR
SEED = int(EV.get('seed', 1))
rng = np.random.default_rng(7 + SEED)
P = PROFILES.get(EV['sound'], PROFILES['crisp'])()
print('sound profile:', EV['sound'], ' seed:', SEED)

CUT = [P['cut'](np.random.default_rng(10 + i)) for i in range(8)]
CHOP = [P['chop'](np.random.default_rng(50 + i)) for i in range(6)]
LAND = [P['land'](np.random.default_rng(100 + i)) for i in range(16)]
sfx = np.zeros(N); bed = np.zeros(N)

def strokes(times, kern, g0, gap0):   # faster strokes -> each one quieter, so a fast run stays at an even loudness
    times = np.array(times)
    if not len(times): return
    gaps = np.diff(np.concatenate([[times[0] - 0.5], times]))
    for k, (t, gp) in enumerate(zip(times, gaps)):
        add(sfx, kern[k % len(kern)], t, g0 * min(1.0, (gp / gap0) ** 0.5))

last_land = DUR - 3
for ri, R in enumerate(EV['rounds']):
    strokes(R['slices'], CUT, 0.55, 0.05)
    strokes(R.get('layers', []), CUT, 0.45, 0.05)     # flat side cuts: the same blade sound, a little softer
    strokes(R['dice'], CHOP, 0.7, 0.06)
    lands = np.array(R['lands'])
    if len(lands):
        last_land = lands[-1]
        # fewer, larger cubes: every landing heard; thousands: shorter grains, quieter each
        g = 0.5 if len(lands) < 100 else 0.5 * (100 / len(lands)) ** 0.35
        kern = LAND if len(lands) < 3000 else [k[: int(0.02 * SR)] for k in LAND]
        for k, t in enumerate(lands):
            add(sfx, kern[k % len(kern)], t + 0.002 * rng.standard_normal(), g * (0.5 + rng.random()))
        hist = np.zeros(N)
        np.add.at(hist, np.minimum((lands * SR).astype(int), N - 1), 1.0)
        rate = np.clip(fftconvolve(hist, np.hanning(int(0.08 * SR)), mode='same'), 0, None)
        rate /= rate.max() + 1e-9
        lo, hi, lvl = P['bed']
        lvl *= 0.4 if (R['exact'] and R['cube'] > 0.05) else 1.0     # big cubes: the toks carry it; small: the pour does
        bed += bp(rng.standard_normal(N), lo, hi) * rate ** 0.7 * lvl
        if P.get('grains'):
            for t in rng.choice(lands, size=min(len(lands), 2500), replace=False):
                add(bed, LAND[rng.integers(len(LAND))], t + 0.01 * rng.standard_normal(), 0.06 * rng.random())
        if P.get('rumble'):
            bed += lp(rng.standard_normal(N), 120) * rate ** 0.5 * P['rumble'] * 3
    if ri > 0:                       # new round: a short whoosh as the whole object is back on the board
        t = T(0.45)
        add(sfx, bp(rng.standard_normal(len(t)), 500, 4000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.25, R['start'] - 0.2)

tt = np.arange(N) / SR
if P.get('wind'):
    bed += bp(rng.standard_normal(N), 200, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * tt) * np.sin(2 * np.pi * 0.07 * tt + 1)) * 0.05
t = T(3.0)                           # a soft bell when the last heap settles
add(sfx, modes(t, [880, 1760, 2640, 3700], [1.4, 0.7, 0.45, 0.3], [1, 0.5, 0.25, 0.12]) * env(t, 0.002, 10) * 0.12, last_land + 0.15)

# story SFX (unbreakable clangs, blade shatter, plasma ignite, reveal gasp, crowd cheer)
story = EV.get('story') or {}
for ct in story.get('clangs', []):
    add(sfx, sfx_metal_clang(rng), float(ct), 0.75)
if story.get('shatter') is not None:
    add(sfx, sfx_blade_shatter(rng), float(story['shatter']), 0.85)
if story.get('plasma') is not None:
    add(sfx, sfx_plasma_ignite(rng), float(story['plasma']), 0.8)
if story.get('gasp') is not None:
    add(sfx, sfx_reveal_gasp(rng), float(story['gasp']), 0.7)
if story.get('cheer') is not None:
    add(bed, sfx_crowd_cheer(rng), float(story['cheer']), 0.45)

# ---------------------------------------------------------------- music (transposed by the seed: A, C, D or E minor)
mus = np.zeros(N)
shift = [0, 3, 5, 7][SEED % 4] - (12 if SEED % 4 >= 2 else 0)
mtof = lambda m: 440 * 2 ** ((m + shift - 69) / 12)
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]     # i VI III VII
if P.get('music') == 'space':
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
else:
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
mus *= np.clip(np.minimum(tt / 0.3, 1 - (tt - last_land) / max(0.5, DUR - last_land)), 0, 1)

# ---------------------------------------------------------------- mix
tail = P.get('room', 0.08)
nr = int(min(3.0, tail * 4 + 0.2) * SR)
room = np.exp(-np.arange(nr) / SR / tail) * rng.standard_normal(nr)
room /= np.sqrt((room ** 2).sum())
wet = fftconvolve(sfx, room, mode='full')[:N] * (0.25 if tail < 0.2 else 0.35)
mix = (mus * 0.8 + sfx + wet + bed)[: int(DUR * SR)]
if not np.isfinite(mix).all(): raise SystemExit('audio has NaN/inf')
mix = np.tanh(mix / (np.percentile(np.abs(mix), 99.9) * 1.1)) * 0.9
st = np.stack([mix, np.concatenate([[0] * 24, mix[:-24]])], axis=1)
os.makedirs(os.path.dirname(os.path.abspath(OUTWAV)), exist_ok=True)
wavfile.write(OUTWAV, SR, (st * 32767).astype(np.int16))
print('wrote', OUTWAV, f'{DUR:.1f}s')
