#!/usr/bin/env python3
"""Soundtrack for wizard-castle, synthesised from numbers only (numpy). No samples, no stock music.

Cues come from the film: `node engine/render.mjs films/wizard-castle --events` writes out/events.json
(block placements binned at 20 per second, build stages, camera cuts, the times windows light up).

  music   an original waltz in D minor, 120 BPM in 3/4 (1.5 s bars, cuts land on bar lines):
          music-box arpeggios from bar 1, strings + plucked bass from bar 5 (walls), a flute tune and soft timpani from bar 9,
          then at sunset (bar 21) the tune resolves to D major with a choir-like pad
  blocks  a dry stone "tock" per placement bin, louder when many blocks land at once (the timelapse crackle)
  cuts    a soft air whoosh into every cut; windows lighting up = little glassy chimes
"""
import json, os
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
SR = 48000
EV = json.load(open(os.path.join(OUT, 'events.json')))
DUR = EV['duration']
N = int((DUR + 0.5) * SR)
BPM, BEAT = 120, 0.5
BAR = 3 * BEAT
rng = np.random.default_rng(11)

def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'highpass', fs=SR, output='sos'), x)
def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def adsr(n, a, r):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e
def add(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(x)); buf[i:j] += g * x[: j - i]
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- harmony (MIDI roots), one chord per bar
D, F, G, A, Bb, C = 62, 65, 67, 69, 70, 72
MIN, MAJ = [0, 3, 7], [0, 4, 7]
PROG = [(D, MIN), (Bb - 12, MAJ), (G - 12, MIN), (A - 12, MAJ)] * 2 + [(D, MIN), (F - 12, MAJ), (C - 12, MAJ), (A - 12, MAJ)] \
     + [(Bb - 12, MAJ), (G - 12, MIN), (D, MIN), (A - 12, MAJ)] + [(D, MIN), (Bb - 12, MAJ), (G - 12, MIN), (A - 12, MAJ)] \
     + [(D, MAJ), (G - 12, MAJ), (Bb - 12, MAJ), (D, MAJ), (D, MAJ)]
NB = int(np.ceil(DUR / BAR))
PROG = (PROG + [(D, MAJ)] * NB)[:NB]

mus = np.zeros(N); sfx = np.zeros(N)

def musicbox(f, n_s=1.6):
    n = int(n_s * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * env(n, 0.002, 0.55) + 0.35 * np.sin(2 * np.pi * f * 4.02 * t) * env(n, 0.001, 0.09) \
        + 0.15 * np.sin(2 * np.pi * f * 6.8 * t) * env(n, 0.001, 0.04)
    return x
def string_pad(freqs, n_s):
    n = int(n_s * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.13):
            ph = 2 * np.pi * f * (1 + det / 100) * t + rng.random() * 6
            x += sum(np.sin(k * ph) / k for k in range(1, 7))
    x = lp(x, 2400) * adsr(n, 0.35, 0.4)
    return x / len(freqs)
def pluck_bass(f):
    n = int(0.9 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(n, 0.003, 0.28)
def flute(f, n_s):
    n = int(n_s * SR); t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.3)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    x = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    breath = bp(rng.standard_normal(n), f * 0.8, min(f * 3, 12000)) * 0.05
    return (x + breath) * adsr(n, 0.06, min(0.12, n_s * 0.3))
def timpani(f):
    n = int(1.4 * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * f * t * (1 + 0.02 * np.exp(-t * 8))) * env(n, 0.004, 0.5)
    skin = lp(rng.standard_normal(n), 900) * env(n, 0.001, 0.05) * 0.6
    return body + skin
def choir(freqs, n_s):
    n = int(n_s * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f in freqs:
        for det in (-0.25, 0.0, 0.22):
            saw = sum(np.sin(2 * np.pi * k * f * (1 + det / 100) * t + k) / k for k in range(1, 12))
            x += bp(saw, 450, 1400, 2) + 0.6 * bp(saw, 2300, 3200, 2)          # an "aah" vowel: two formant bands
    return x * adsr(n, 1.2, 1.5) / len(freqs)

# music box: up-down arpeggio in eighth notes, whole film
for b, (root, q) in enumerate(PROG):
    tones = [root + 12 + i for i in q] + [root + 24]
    pat = [0, 1, 2, 3, 2, 1]
    for k in range(6):
        t0 = b * BAR + k * BEAT / 2
        if t0 >= DUR: break
        add(mus, musicbox(hz(tones[pat[k]])), t0, 0.16 if b < 20 else 0.12)
# strings + bass from bar 5 (t = 6)
for b, (root, q) in enumerate(PROG):
    t0 = b * BAR
    if b >= 4 and t0 < DUR:
        last = b == NB - 1
        add(mus, string_pad([hz(root - 12 + i) for i in q] + [hz(root)], BAR + (2.5 if last else 0.15)), t0, 0.09 if b < 20 else 0.12)
        add(mus, pluck_bass(hz(root - 24)), t0, 0.32)
        if b < 20: add(mus, pluck_bass(hz(root - 12 + q[2])) * 0.5, t0 + BEAT, 0.25); add(mus, pluck_bass(hz(root - 12 + q[2])) * 0.5, t0 + 2 * BEAT, 0.25)
# timpani on the downbeat of every other bar while the towers and roofs go up, a roll into the sunset
for b in range(8, 20, 2): add(mus, timpani(hz(PROG[b][0] - 24)), b * BAR, 0.35)
for k in range(12): add(mus, timpani(hz(D - 24)) * (0.15 + 0.06 * k), 20 * BAR - 0.75 + k * 0.0625, 0.25)
add(mus, timpani(hz(D - 24)), 20 * BAR, 0.6)
# flute tune (original), bars 9-20: (bar, beat, midi, beats)
TUNE = [
    (8, 0, 74, 2), (8, 2, 77, 1), (9, 0, 76, 1.5), (9, 1.5, 74, 0.5), (9, 2, 70, 1), (10, 0, 72, 2), (10, 2, 70, 1), (11, 0, 69, 3),
    (12, 0, 74, 2), (12, 2, 77, 1), (13, 0, 81, 2), (13, 2, 79, 1), (14, 0, 77, 1.5), (14, 1.5, 76, 0.5), (14, 2, 74, 1), (15, 0, 73, 3),
    (16, 0, 70, 2), (16, 2, 74, 1), (17, 0, 79, 2), (17, 2, 77, 1), (18, 0, 76, 1), (18, 1, 77, 1), (18, 2, 74, 1), (19, 0, 73, 2), (19, 2, 76, 1),
    (20, 0, 78, 3), (21, 0, 79, 1.5), (21, 1.5, 78, 0.5), (21, 2, 74, 1), (22, 0, 70, 3), (23, 0, 74, 1), (23, 1, 78, 1), (23, 2, 81, 1), (24, 0, 86, 3),
]
for bar, beat, m, nb in TUNE:
    t0 = bar * BAR + beat * BEAT
    if t0 < DUR: add(mus, flute(hz(m), nb * BEAT * 0.97), t0, 0.2)
# choir at sunset: D major swelling to the end
add(mus, choir([hz(m) for m in (50, 57, 62, 66, 69)], DUR - 20 * BAR + 0.4), 20 * BAR, 0.22)

# ---------------------------------------------------------------- reverb on the music (synthetic hall impulse)
ir_n = int(2.6 * SR)
ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR / 0.75)
ir = lp(ir, 6000); ir /= np.sqrt(np.sum(ir ** 2))
mus = mus + 0.32 * fftconvolve(mus, ir)[:N]

# ---------------------------------------------------------------- block placements: stone tocks (wood during the detail stage)
def tock(seed, wood=False):
    r = np.random.default_rng(seed); n = int(0.07 * SR); t = np.arange(n) / SR
    f = (180 if wood else 120) + 60 * r.random()
    thump = np.sin(2 * np.pi * f * t) * env(n, 0.001, 0.02)
    grit = bp(r.standard_normal(n), 900 if wood else 1400, 5000 if wood else 7000) * env(n, 0.0005, 0.008 if wood else 0.012)
    return thump * 0.9 + grit * 0.8
TOCKS = [tock(i) for i in range(8)]; WOOD = [tock(100 + i, True) for i in range(8)]
det = [s for s in EV['stages'] if s['name'] == 'detail'][0]
for i, (t, n) in enumerate(EV['places']):
    g = min(1.0, 0.35 + 0.18 * np.sqrt(n))
    k = (WOOD if t >= det['t0'] else TOCKS)[i % 8]
    add(sfx, k, t + 0.04, 0.22 * g)            # land with the pop (the block reaches full size ~0.1 s after it starts)
# whooshes into cuts
def whoosh(n_s=0.7, seed=0):
    r = np.random.default_rng(seed); n = int(n_s * SR); t = np.arange(n) / SR
    x = r.standard_normal(n); e = np.sin(np.pi * t / n_s) ** 2
    lo = lp(x, 700) * e; hi = bp(x, 1500, 4500) * e * np.linspace(0.2, 1, n)
    return (lo * 0.7 + hi * 0.4)
for i, c in enumerate(EV['cuts']): add(sfx, whoosh(0.7, i), c - 0.45, 0.18)
# window chimes
def chime(f):
    n = int(1.2 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)) * env(n, 0.001, 0.4)
scale = [74, 76, 78, 81, 83, 86, 88, 90]
for i, t in enumerate(EV['lights']): add(sfx, chime(hz(scale[i % len(scale)])), t, 0.05)

# ---------------------------------------------------------------- mix
mix = mus + sfx
fade_n = int(1.2 * SR); end = int(DUR * SR)
mix[end - fade_n:end] *= np.linspace(1, 0, fade_n); mix[end:] = 0
mix[: int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))
mix = hp(mix, 30)
mix *= 0.89 / np.max(np.abs(mix))
st = np.stack([mix, mix], 1)
# a little stereo width: delay one side of the reverb-ish high band
side = hp(mix, 2000) * 0.15
st[:, 0] += np.roll(side, 240); st[:, 1] -= np.roll(side, 240)
st *= 0.89 / np.max(np.abs(st))
wavfile.write(os.path.join(OUT, 'audio.wav'), SR, (st * 32767).astype(np.int16))
print('audio.wav', DUR, 's, placements', len(EV['places']), 'cuts', EV['cuts'])
# cue check: transient energy right after each cut vs. just before
x = mix
for c in EV['cuts']:
    a, b = int((c - 0.3) * SR), int((c + 0.05) * SR)
    print(f'  cut {c:5.2f}  rms before {np.sqrt(np.mean(x[a - 4800:a] ** 2)):.3f}  around {np.sqrt(np.mean(x[a:b] ** 2)):.3f}')
