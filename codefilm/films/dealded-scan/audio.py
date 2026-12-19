#!/usr/bin/env python3
"""Soundtrack for dealded-scan, synthesised from numbers only (numpy). No samples, no stock music.

Cues come from the film: `node engine/render.mjs films/dealded-scan --events` writes out/events.json.

  music  132 BPM, F major (the reference's bed measures 132.5 BPM F major): I-vi-IV-V (F Dm Bb C), one chord a bar.
         Bar 0-1 (the "before" shot) is pad + plucks only; drums drop on the "after" boom at bar 1.
  sfx    pop (badge / callout), tick (checklist row), stamp, ding, whoosh (section in), glitch, boom, roll (counter),
         scan (sweep), type (name typing)
"""
import json, os
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
SR = 48000
CUES = json.load(open(os.path.join(OUT, 'events.json')))
BPM, BAR, DUR = CUES['bpm'], CUES['bar'], CUES['duration']
BEAT = BAR / 4
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(5)

def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x)
def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def add(buf, x, t, g=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x, i = x[-i:], 0
    j = min(len(buf), i + len(x)); buf[i:j] += g * x[: j - i]
def hz(midi): return 440 * 2 ** ((midi - 69) / 12)
def sec(n): return np.arange(int(n * SR)) / SR

# ---------------------------------------------------------------- instruments
def kick():
    t = sec(0.35); f = 48 + 110 * np.exp(-t / 0.035)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.16) + 0.3 * filt(rng.standard_normal(len(t)), 'highpass', 3000) * env(len(t), 0.0005, 0.004)
def clap():
    n = int(0.25 * SR); x = filt(rng.standard_normal(n), 'bandpass', [900, 4500]); e = np.zeros(n)
    for k, d in enumerate([0, 0.011, 0.022]): e += np.roll(env(n, 0.0005, 0.012 if k < 2 else 0.09), int(d * SR))
    return x * e * 0.7
def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    return filt(rng.standard_normal(n), 'highpass', 7500) * env(n, 0.0005, 0.06 if open_ else 0.012) * 0.45
def pluck(f, d=0.35):
    t = sec(d)
    x = sum((0.6 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) for k in range(5))
    return filt(x * env(len(t), 0.002, 0.11), 'lowpass', 5200)
def bass(f, d):
    t = sec(d); ph = 2 * np.pi * f * t
    x = np.sin(ph) + 0.35 * np.sign(np.sin(ph)) * 0.5
    return filt(x, 'lowpass', 420) * np.minimum(1, t / 0.005) * np.exp(-t / (d * 0.9))
def pad(fs, d):
    t = sec(d); x = 0
    for f in fs:
        for det in (-0.12, 0.12): x = x + np.sin(2 * np.pi * f * (1 + det / 100) * t + rng.random() * 6)
    a = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.3)
    return filt(x * a, 'lowpass', 1800) / (2 * len(fs))

CH = [[53, 57, 60], [50, 53, 57], [46, 50, 53], [48, 52, 55]]   # F Dm Bb C
ROOT = [41, 38, 34, 36]

music = np.zeros(N); drums = np.zeros(N)
nbars = int(round(DUR / BAR))
K, CL, HC, HO = kick(), clap(), hat(), hat(True)
for b in range(nbars):
    t0 = b * BAR; c = b % 4
    last = b >= nbars - 1
    add(music, pad([hz(m + 12) for m in CH[c]], BAR + 0.05), t0, 0.5)
    arp = CH[c] + [CH[c][0] + 12]
    for s in range(8):
        if b < 1 and s % 2: continue
        add(music, pluck(hz(arp[(s * 3) % 4] + 12)), t0 + s * BEAT / 2, 0.16 if s % 2 else 0.2)
    if b >= 1 and not last:
        for s in range(8):
            if s in (0, 3, 4, 6): add(music, bass(hz(ROOT[c]), BEAT * 0.9), t0 + s * BEAT / 2, 0.42)
        for q in range(4):
            add(drums, K, t0 + q * BEAT, 0.9)
            add(drums, HO if q == 3 else HC, t0 + q * BEAT + BEAT / 2, 0.5)
            add(drums, HC, t0 + q * BEAT + BEAT / 4 * 3, 0.22)
            if q in (1, 3): add(drums, CL, t0 + q * BEAT, 0.55)
    elif last:
        add(drums, K, t0, 0.9)
        add(music, pad([hz(m + 12) for m in CH[0]] + [hz(65)], 2.5), t0, 0.6)

# ---------------------------------------------------------------- sfx kernels
def s_pop():
    t = sec(0.12); f = 500 + 900 * np.exp(-t / 0.02)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.035)
def s_tick():
    t = sec(0.06); return (np.sin(2 * np.pi * 2400 * t) + 0.5 * np.sin(2 * np.pi * 3700 * t)) * env(len(t), 0.0005, 0.012)
def s_ding():
    t = sec(1.2); x = sum(a * np.sin(2 * np.pi * hz(84) * m * t) for a, m in [(1, 1), (0.5, 2.01), (0.3, 3.02), (0.2, 4.2)])
    return x * env(len(t), 0.002, 0.35) * 0.6
def s_stamp():
    t = sec(0.4)
    thud = np.sin(2 * np.pi * np.cumsum(60 + 140 * np.exp(-t / 0.03)) / SR) * env(len(t), 0.001, 0.09)
    snap = filt(rng.standard_normal(len(t)), 'bandpass', [1200, 6000]) * env(len(t), 0.0005, 0.02)
    return thud + 0.6 * snap + 0.5 * np.concatenate([np.zeros(int(0.06 * SR)), s_ding()[: len(t) - int(0.06 * SR)]])
def s_whoosh(d=0.45):
    n = int(d * SR); x = rng.standard_normal(n); t = np.arange(n) / SR
    lo = filt(x, 'bandpass', [300, 1500]); hi = filt(x, 'bandpass', [1500, 7000])
    k = t / d; e = np.sin(np.pi * k) ** 2
    return (lo * (1 - k) + hi * k) * e * 0.5
def s_boom():
    t = sec(1.4)
    sub = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t / 0.08)) / SR) * env(len(t), 0.002, 0.5)
    return sub + 0.25 * filt(rng.standard_normal(len(t)), 'lowpass', 900) * env(len(t), 0.002, 0.25)
def s_glitch():
    n = int(0.2 * SR); x = np.sign(np.sin(2 * np.pi * 180 * np.arange(n) / SR)) * (rng.random(n) > 0.4)
    gate = np.repeat(rng.random(n // 400 + 1) > 0.35, 400)[:n]
    return filt(x * gate, 'bandpass', [400, 5000]) * 0.4
def s_roll(d):
    out = np.zeros(int((d + 0.1) * SR)); t = 0; k = 0
    while t < d:
        add(out, s_tick() * 0.6, t); k += 1; t += 0.03 + 0.07 * (t / d) ** 2
    return out
def s_scan(d):
    t = sec(d); f = 300 + 900 * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.12 * np.sin(np.pi * t / d) + 0.06 * filt(rng.standard_normal(len(t)), 'highpass', 5000) * np.sin(np.pi * t / d)
def s_type(d):
    out = np.zeros(int((d + 0.1) * SR)); t = 0
    while t < d:
        n = int(0.02 * SR); add(out, filt(rng.standard_normal(n), 'bandpass', [2000, 6000]) * env(n, 0.0003, 0.004), t); t += 0.045 + 0.03 * rng.random()
    return out * 0.5

sfx = np.zeros(N)
G = {'pop': 0.5, 'tick': 0.45, 'ding': 0.55, 'stamp': 0.85, 'whoosh': 0.6, 'boom': 0.9, 'glitch': 0.6, 'roll': 0.5, 'scan': 1.0, 'type': 0.6}
for e in CUES['events']:
    ty, t = e['type'], e['t']
    x = {'pop': s_pop, 'tick': s_tick, 'ding': s_ding, 'stamp': s_stamp, 'boom': s_boom, 'glitch': s_glitch}.get(ty)
    if x: add(sfx, x(), t, G[ty])
    elif ty == 'whoosh': add(sfx, s_whoosh(), t - 0.3, G[ty])     # whoosh peaks into the cut
    elif ty == 'roll': add(sfx, s_roll(e['dur']), t, G[ty])
    elif ty == 'scan': add(sfx, s_scan(e['dur']), t, G[ty])
    elif ty == 'type': add(sfx, s_type(e['dur']), t, G[ty])

# light room reverb on music + sfx
ir_t = sec(1.1); ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.25); ir[0] = 0; ir /= np.abs(ir).sum() / 6
wet = fftconvolve(music + 0.4 * sfx, ir)[:N] * 0.18
mix = 0.55 * music + 0.6 * drums + sfx + wet
fade = np.ones(N); fo = int(0.6 * SR); end = int(DUR * SR)
fade[end - fo:end] = np.linspace(1, 0, fo); fade[end:] = 0
mix = filt(mix, 'highpass', 30) * fade
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
mix *= 0.68 / np.max(np.abs(mix))           # about -14 LUFS (Reels)
st = np.stack([mix, mix], 1)
wavfile.write(os.path.join(OUT, 'audio.wav'), SR, (st * 32767).astype(np.int16))
# check: every cue should sit on a transient
onset = []
for e in CUES['events']:
    i = int(e['t'] * SR); a = np.abs(sfx[i:i + int(0.05 * SR)]).max() if i < N else 0
    onset.append(a > 0.02)
print(f'audio.wav {DUR:.2f}s, {len(CUES["events"])} cues, {sum(onset)} audible at their time')
