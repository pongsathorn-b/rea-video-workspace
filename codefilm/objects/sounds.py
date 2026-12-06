"""Sound profiles for sliced objects, synthesised from numbers only (numpy). No samples.

Every object in objects.js names a profile (`sound: 'stone'`). A profile is a dict of recipes:
  cut    the knife going through the material (one per slice)
  chop   a lengthwise cut (deeper, the knife hits the board)
  land   one cube landing (very short: there can be thousands)
  bed    (lo, hi, level): band of noise under many landings ("pour")
  grains / rumble / wind   optional textures;  music: 'kitchen' | 'space';  room: reverb decay in seconds
Used by films/infinite-slice/audio.py (and the single-round test in slice-lab).
"""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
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


# ---------------------------------------------------------------- viral story SFX (unbreakable clang, plasma, gasp, cheer)
def sfx_metal_clang(r):
    t = T(0.45)
    f0 = 1150 + 350 * r.random()
    ring = modes(t, [f0, f0 * 1.53, f0 * 2.41, f0 * 3.88, f0 * 5.2], [0.24, 0.16, 0.11, 0.07, 0.04], [1.0, 0.7, 0.45, 0.3, 0.18])
    hit = hp(noise(r, t), 2200) * env(t, 0.0003, 0.009) * 1.2
    return norm(ring + hit + 0.5 * knock(r, t, 140, 0.04))


def sfx_blade_shatter(r):
    t = T(0.7)
    out = np.zeros(len(t))
    for k in range(10):
        dt = k * 0.028 + 0.015 * r.random()
        ts = T(0.18)
        f0 = 2400 + 3200 * r.random()
        shard = modes(ts, [f0, f0 * 1.84, f0 * 3.1], [0.06, 0.035, 0.02], [1.0, 0.55, 0.25])
        add(out, shard, dt, 0.5 + 0.5 * r.random())
    return norm(out + hp(noise(r, t), 3500) * env(t, 0.001, 0.06) * 0.8)


def sfx_plasma_ignite(r):
    t = T(0.85)
    hum = (sine(110, t) + 0.6 * sine(220.7, t) + 0.35 * sine(331.2, t)) * env(t, 0.04, 0.45)
    swoosh = sweep(220, 1400, t, 0.14) * env(t, 0.015, 0.25) * 0.6
    crackle = bp(noise(r, t), 1800, 6500) * env(t, 0.02, 0.35) * 0.4
    return norm(hum + swoosh + crackle)


def sfx_reveal_gasp(r):            # dramatic "DUN-DUN!" + airy gasp for cake twist / big reveal
    t = T(0.65)
    gasp = bp(noise(r, t), 900, 3200) * np.sin(np.pi * np.clip(t / 0.32, 0, 1)) ** 1.5 * 0.65
    sting = modes(t, [330, 495, 660, 990], [0.35, 0.25, 0.2, 0.15], [0.8, 0.5, 0.4, 0.25]) * env(t, 0.005, 0.32)
    return norm(gasp + sting)


def sfx_crowd_cheer(r):            # warm applause/cheer swell on climax
    t = T(1.8)
    claps = bp(noise(r, t), 800, 4200) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t)) * np.sin(np.pi * t / t[-1]) ** 1.2
    warm = bp(noise(r, t), 320, 950) * np.sin(np.pi * t / t[-1]) * 0.55
    return norm(claps + warm)


PROFILES = dict(crisp=P_crisp, juicy=P_juicy, soft=P_soft, fluffy=P_fluffy, wax=P_wax, wood=P_wood, stone=P_stone, jelly=P_jelly,
                snap=P_snap, glass=P_glass, rocky_planet=P_rocky_planet, gas_giant=P_gas_giant, ice_giant=P_ice_giant)
