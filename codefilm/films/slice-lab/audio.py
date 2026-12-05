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

SR = 48000
EV = json.load(open(sys.argv[1]))
OUTWAV = sys.argv[2]
DUR = EV['duration']
N = int(DUR * SR) + SR
rng = np.random.default_rng(7)

def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, min(hi, SR / 2 - 100)], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, order=2): return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, order=2): return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x)
def T(sec): return np.arange(int(sec * SR)) / SR
def env(t, a, d): return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def noise(r, t): return r.standard_normal(len(t))
def sine(f, t): return np.sin(2 * np.pi * f * t)
def sweep(f0, f1, t, tau):            # exponential glide f0 -> f1 with time constant tau
    f = f1 + (f0 - f1) * np.exp(-t / tau)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def modes(t, freqs, decays, amps):    # struck object: a few inharmonic partials
    return sum(a * sine(f, t) * np.exp(-t / d) for f, d, a in zip(freqs, decays, amps))
def add(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0: return
    j = min(len(buf), i + len(x)); buf[i:j] += g * x[: j - i]
def norm(x): return x / (np.max(np.abs(x)) + 1e-9)
def knock(r, t, f=160, d=0.035): return sine(f * (0.9 + 0.2 * r.random()), t) * env(t, 0.001, d)

# ---------------------------------------------------------------- profiles
def P_crisp():
    def cut(r):
        t = T(0.07)
        return norm(bp(noise(r, t), 1800, 7500) * env(t, 0.0008, 0.012) + 0.6 * hp(noise(r, t), 6000) * env(t, 0.0003, 0.004) + 0.8 * knock(r, t))
    def chop(r):
        t = T(0.12)
        return norm(sine(120 * (0.9 + 0.2 * r.random()), t) * env(t, 0.001, 0.06) + 0.8 * bp(noise(r, t), 400, 2400) * env(t, 0.0008, 0.02))
    def land(r):
        t = T(0.03); f = 1400 + 1200 * r.random()
        return norm(sine(f, t) * env(t, 0.0004, 0.008) + 0.5 * hp(noise(r, t), 3000) * env(t, 0.0002, 0.002))
    return dict(cut=cut, chop=chop, land=land, bed=(1500, 9000, 0.2))

def P_juicy():                     # watermelon, kiwi: crunch + a wet squelch, wet pats
    base = P_crisp()
    def cut(r):
        t = T(0.1)
        sq = bp(noise(r, t), 300, 1400) * env(t, 0.004, 0.035)
        return norm(np.pad(base['cut'](r), (0, len(t) - int(0.07 * SR))) * 0.8 + 0.7 * norm(sq))
    def land(r):
        t = T(0.03)
        return norm(bp(noise(r, t), 500, 2600) * env(t, 0.001, 0.007) + 0.4 * sine(900 + 500 * r.random(), t) * env(t, 0.0005, 0.005))
    return dict(cut=cut, chop=base['chop'], land=land, bed=(700, 5000, 0.18))

def P_soft():                      # cheese, soap, egg: the knife sinks in; muffled thud, soft pats
    def cut(r):
        t = T(0.1)
        return norm(lp(noise(r, t), 1100) * env(t, 0.008, 0.035) + 0.9 * knock(r, t, 150, 0.04))
    def chop(r):
        t = T(0.14)
        return norm(lp(noise(r, t), 900) * env(t, 0.01, 0.05) + knock(r, t, 110, 0.06))
    def land(r):
        t = T(0.025)
        return norm(lp(noise(r, t), 900 + 500 * r.random()) * env(t, 0.001, 0.006))
    return dict(cut=cut, chop=chop, land=land, bed=(250, 1800, 0.12))

def P_fluffy():                    # cake: almost silent sponge, a soft board tap
    s = P_soft()
    def cut(r):
        t = T(0.12)
        return norm(lp(noise(r, t), 700) * env(t, 0.02, 0.05) + 0.5 * knock(r, t, 140, 0.03))
    def land(r):
        t = T(0.02)
        return norm(lp(noise(r, t), 600) * env(t, 0.002, 0.005))
    return dict(cut=cut, chop=s['chop'], land=land, bed=(200, 1200, 0.08))

def P_wax():                       # candle: gritty scrape + a dull block
    def cut(r):
        t = T(0.09)
        grit = bp(noise(r, t), 2000, 5000) * (0.6 + 0.4 * np.sign(sine(70 + 30 * r.random(), t))) * env(t, 0.004, 0.025)
        return norm(bp(noise(r, t), 500, 2500) * env(t, 0.003, 0.03) + 0.5 * grit + 0.7 * knock(r, t))
    def chop(r):
        t = T(0.12)
        return norm(bp(noise(r, t), 400, 2000) * env(t, 0.004, 0.04) + knock(r, t, 120, 0.05))
    def land(r):
        t = T(0.03); f = 550 + 350 * r.random()
        return norm(modes(t, [f, f * 2.4], [0.012, 0.006], [1, 0.4]) + 0.3 * bp(noise(r, t), 1000, 3000) * env(t, 0.0005, 0.003))
    return dict(cut=cut, chop=chop, land=land, bed=(600, 3000, 0.12))

def P_wood():                      # log: hard chop with resonant body + crack; wooden toks
    def cut(r):
        t = T(0.12); f = 230 * (0.9 + 0.2 * r.random())
        return norm(modes(t, [f, f * 2.3, f * 4.1], [0.05, 0.03, 0.015], [1, 0.6, 0.3]) + 1.2 * bp(noise(r, t), 2000, 6000) * env(t, 0.0005, 0.006))
    def chop(r):
        t = T(0.16); f = 160 * (0.9 + 0.2 * r.random())
        return norm(modes(t, [f, f * 2.6, f * 4.4], [0.07, 0.04, 0.02], [1, 0.6, 0.3]) + 1.4 * bp(noise(r, t), 1500, 6000) * env(t, 0.0005, 0.01))
    def land(r):
        t = T(0.035); f = 1600 + 1400 * r.random()
        return norm(modes(t, [f, f * 2.7], [0.012, 0.005], [1, 0.4]) + 0.4 * hp(noise(r, t), 3000) * env(t, 0.0002, 0.0015))
    return dict(cut=cut, chop=chop, land=land, bed=(1500, 6000, 0.14))

def P_stone():                     # granite, the Moon: "graek": broadband crack, high ringing grit, a metallic knife ting; pebble clicks
    def crack(r, t, g=1.0):
        c = hp(noise(r, t), 1200) * env(t, 0.0002, 0.003)
        micro = np.zeros(len(t))          # micro-fractures right after the hit
        for k in range(5):
            i = int((0.002 + 0.025 * r.random()) * SR); n = int(0.003 * SR)
            if i + n < len(t): micro[i:i + n] += hp(r.standard_normal(n), 2500) * np.exp(-np.arange(n) / (0.0008 * SR)) * (0.3 + 0.5 * r.random())
        ring = modes(t, [2300 * (0.9 + 0.2 * r.random()), 3700, 5900, 8100], [0.03, 0.02, 0.012, 0.008], [0.5, 0.4, 0.3, 0.2])
        return g * (c + micro + ring)
    def cut(r):
        t = T(0.12)
        ting = sine(4200 + 300 * r.random(), t) * env(t, 0.0005, 0.06) * 0.15
        return norm(crack(r, t) + ting + 0.6 * knock(r, t, 180, 0.02))
    def chop(r):
        t = T(0.16)
        return norm(crack(r, t) + 0.9 * knock(r, t, 120, 0.04) + 0.5 * bp(noise(r, t), 300, 1200) * env(t, 0.001, 0.03))
    def land(r):                   # a pebble: 2-3 quick clicks as it bounces
        t = T(0.045); x = np.zeros(len(t))
        for k, (dt, g) in enumerate([(0, 1.0), (0.012 + 0.01 * r.random(), 0.5), (0.028 + 0.01 * r.random(), 0.25)]):
            f = 3000 + 3500 * r.random(); n = int(0.008 * SR); i = int(dt * SR)
            tt = np.arange(n) / SR
            click = sine(f, tt) * np.exp(-tt / 0.0025) + 0.6 * r.standard_normal(n) * np.exp(-tt / 0.0006)
            if i + n <= len(x): x[i:i + n] += g * click
        return norm(hp(x, 1500))
    return dict(cut=cut, chop=chop, land=land, bed=(2000, 9000, 0.22), grains=True)

def P_jelly():                     # squish + bloop; cubes go "blop"
    def cut(r):
        t = T(0.12)
        return norm(lp(noise(r, t), 1500) * env(t, 0.006, 0.03) + 0.9 * sweep(380, 140, t, 0.03) * env(t, 0.004, 0.05) + 0.3 * bp(noise(r, t), 900, 3000) * env(t, 0.002, 0.01))
    def chop(r):
        t = T(0.16)
        return norm(lp(noise(r, t), 1000) * env(t, 0.008, 0.04) + sweep(300, 90, t, 0.04) * env(t, 0.004, 0.07) + 0.6 * knock(r, t, 120, 0.04))
    def land(r):
        t = T(0.04)
        return norm(sweep(700 + 300 * r.random(), 220, t, 0.008) * env(t, 0.001, 0.012))
    return dict(cut=cut, chop=chop, land=land, bed=(200, 1400, 0.07))

def P_snap():                      # chocolate: sharp snap; tiny ticks
    def cut(r):
        t = T(0.07)
        return norm(1.3 * hp(noise(r, t), 2500) * env(t, 0.0002, 0.004) + 0.5 * sine(1800 + 400 * r.random(), t) * env(t, 0.0005, 0.01) + 0.6 * knock(r, t))
    def chop(r):
        t = T(0.1)
        return norm(1.2 * hp(noise(r, t), 2000) * env(t, 0.0002, 0.006) + knock(r, t, 130, 0.04))
    def land(r):
        t = T(0.02); f = 3000 + 1500 * r.random()
        return norm(sine(f, t) * env(t, 0.0003, 0.004) + 0.5 * hp(noise(r, t), 4000) * env(t, 0.0002, 0.001))
    return dict(cut=cut, chop=chop, land=land, bed=(2000, 8000, 0.14))

def P_glass():                     # crystal: bell-like ting with inharmonic partials; shards tinkle
    def bell(r, t, f0, d):
        return modes(t, [f0, f0 * 2.32, f0 * 4.25, f0 * 6.63], [d, d * 0.6, d * 0.35, d * 0.2], [1, 0.6, 0.35, 0.2])
    def cut(r):
        t = T(0.6)
        return norm(bell(r, t, 1900 + 700 * r.random(), 0.25) + 0.8 * hp(noise(r, t), 3000) * env(t, 0.0002, 0.003))
    def chop(r):
        t = T(0.8)
        return norm(bell(r, t, 1300 + 400 * r.random(), 0.35) + 0.7 * knock(r, t, 150, 0.03) + 0.6 * hp(noise(r, t), 2500) * env(t, 0.0002, 0.004))
    def land(r):
        t = T(0.08)
        return norm(bell(r, t, 3500 + 3500 * r.random(), 0.03))
    return dict(cut=cut, chop=chop, land=land, bed=(4000, 12000, 0.1), grains=True, music='space', room=0.6)

def P_rocky_planet():              # Earth, Mars: a deep boom with the crack of rock on top; gravel rain
    st = P_stone()
    def boom(r, t, f0, d):
        return sweep(f0 * 1.8, f0, t, 0.04) * env(t, 0.002, d) + 0.7 * lp(noise(r, t), 250) * env(t, 0.004, d * 0.8)
    def cut(r):
        t = T(0.4)
        return norm(boom(r, t, 48 + 10 * r.random(), 0.16) + 0.35 * np.pad(st['cut'](r), (0, len(t) - int(0.12 * SR))))
    def chop(r):
        t = T(0.6)
        return norm(boom(r, t, 38 + 8 * r.random(), 0.25) + 0.4 * np.pad(st['chop'](r), (0, len(t) - int(0.16 * SR))))
    def land(r):
        x = st['land'](r)
        return norm(lp(x, 4000))
    return dict(cut=cut, chop=chop, land=land, bed=(800, 6000, 0.2), grains=True, rumble=0.25, music='space', room=0.8)

def P_gas_giant():                 # Jupiter, Saturn: the knife parts gas: whooshy "fwoomp" with a sub; soft sandy puffs
    def cut(r):
        t = T(0.35)
        w = bp(noise(r, t), 250, 1800) * env(t, 0.03, 0.09)
        return norm(w + 0.8 * sine(55, t) * env(t, 0.01, 0.12) + 0.3 * hp(noise(r, t), 5000) * env(t, 0.01, 0.04))
    def chop(r):
        t = T(0.5)
        return norm(bp(noise(r, t), 150, 1200) * env(t, 0.04, 0.14) + sine(42, t) * env(t, 0.01, 0.2))
    def land(r):
        t = T(0.02)
        return norm(bp(noise(r, t), 1000, 4000) * env(t, 0.001, 0.004))
    return dict(cut=cut, chop=chop, land=land, bed=(300, 3000, 0.22), wind=True, music='space', room=0.9)

def P_ice_giant():                 # Neptune: gas whoosh outside, icy tinkle inside
    g, gl = P_gas_giant(), P_glass()
    def land(r):
        t = T(0.05)
        return norm(modes(t, [4000 + 3000 * r.random(), 9100], [0.02, 0.008], [1, 0.3]))
    return dict(cut=g['cut'], chop=g['chop'], land=land, bed=(3000, 11000, 0.12), grains=True, wind=True, music='space', room=0.9)

PROFILES = dict(crisp=P_crisp, juicy=P_juicy, soft=P_soft, fluffy=P_fluffy, wax=P_wax, wood=P_wood, stone=P_stone, jelly=P_jelly,
                snap=P_snap, glass=P_glass, rocky_planet=P_rocky_planet, gas_giant=P_gas_giant, ice_giant=P_ice_giant)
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
