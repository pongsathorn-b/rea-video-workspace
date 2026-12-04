#!/usr/bin/env python3
"""Soundtrack for "ร้านริมซอย", synthesised from code (numpy + scipy), no samples and no AI audio.

Reads the same timeline.json as the picture, so every sound lands on its frame:
rain bed (muffled under the tarp), thunder, the skytrain, ladle clinks, wet footsteps, a splash, the bowl on the
steel table, chopsticks, sparkles on the smile, night frogs and crickets, and a piano + pad score whose bar lines
are the cuts.

    python3 audio.py                 # -> out/audio.wav
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve

SR = 48000
HERE = Path(__file__).resolve().parent
rng = np.random.default_rng(1234)


# ----------------------------------------------------------------------------- helpers
def secs(n):
    return np.arange(n) / SR


def colored(n, lo=20.0, hi=20000.0, slope_db_oct=0.0):
    """White noise shaped in the frequency domain: band-limited with a spectral slope (dB/octave)."""
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = 1
    mask = ((f >= lo) & (f <= hi)).astype(float)
    # soft band edges
    mask = np.where(f < lo, np.exp(-((lo - f) / (lo * 0.3)) ** 2), mask)
    mask = np.where(f > hi, np.exp(-((f - hi) / (hi * 0.3)) ** 2), mask)
    mask *= (f / 1000.0) ** (slope_db_oct / 6.02)
    y = np.fft.irfft(X * mask, n)
    return y / (np.max(np.abs(y)) + 1e-9)


def lowpass(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))


def env_keys(t, keys):
    ks = np.array(keys, dtype=float)
    return np.interp(t, ks[:, 0], ks[:, 1])


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


class Bus:
    def __init__(self, n):
        self.L = np.zeros(n)
        self.R = np.zeros(n)

    def add(self, at, sig, gain=1.0, pan=0.0):
        """Add a mono signal at time `at` (s) with equal-power pan (-1 left .. 1 right)."""
        i = int(round(at * SR))
        if i >= len(self.L):
            return
        if i < 0:
            sig = sig[-i:]
            i = 0
        sig = sig[: len(self.L) - i]
        a = (pan + 1) * np.pi / 4
        self.L[i : i + len(sig)] += sig * gain * np.cos(a)
        self.R[i : i + len(sig)] += sig * gain * np.sin(a)

    def add_stereo(self, at, L, R, gain=1.0):
        i = int(round(at * SR))
        n = min(len(L), len(self.L) - i)
        self.L[i : i + n] += L[:n] * gain
        self.R[i : i + n] += R[:n] * gain


def reverb_ir(seconds=2.4, decay=0.55, seed=7):
    r = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = secs(n)
    irs = []
    for ch in range(2):
        noise = r.standard_normal(n) * np.exp(-t / decay)
        noise = lowpass(noise, 6000) * (0.6 + 0.4 * np.exp(-t / 0.3))
        noise[: int(0.012 * SR)] = 0  # pre-delay
        irs.append(noise / np.sqrt(np.sum(noise ** 2)))
    return irs


# ----------------------------------------------------------------------------- instruments & effects
def piano(freq, dur=3.0, vel=0.7):
    n = int(dur * SR)
    t = secs(n)
    out = np.zeros(n)
    B = 0.0004
    for k in range(1, 12):
        fk = freq * k * np.sqrt(1 + B * k * k)
        if fk > 15000:
            break
        amp = (1 / k ** 1.25) * (0.55 + 0.45 * vel) ** (k * 0.35)
        dec = (0.9 + 0.75 * k) * (freq / 261.6) ** 0.45
        out += amp * np.exp(-dec * t) * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28))
    out *= 1 - np.exp(-t / 0.003)
    ham = colored(int(0.02 * SR), 800, 6000) * np.exp(-secs(int(0.02 * SR)) / 0.004) * 0.08
    out[: len(ham)] += ham
    out[-int(0.08 * SR):] *= np.linspace(1, 0, int(0.08 * SR))
    return out * vel / 3.0


def pad(freqs, dur, attack=1.2, release=1.6):
    n = int(dur * SR)
    t = secs(n)
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.13):
            fd = f * 2 ** (det / 12)
            for k in range(1, 5):
                out += (0.5 / k) * np.sin(2 * np.pi * fd * k * t + rng.uniform(0, 6.28))
    e = np.minimum(1, t / attack) * np.minimum(1, np.maximum(0, (dur - t) / release))
    out = lowpass(out * e, 2200)
    return out / (len(freqs) * 6)


def metal_clink(pitch=1.0):
    n = int(0.7 * SR)
    t = secs(n)
    parts = [(1520, 1.0, 7), (2380, 0.6, 10), (3910, 0.45, 15), (5230, 0.25, 22), (6870, 0.15, 30)]
    out = sum(a * np.exp(-d * t) * np.sin(2 * np.pi * f * pitch * t) for f, a, d in parts)
    tick = colored(int(0.01 * SR), 2000, 9000) * np.exp(-secs(int(0.01 * SR)) / 0.002)
    out[: len(tick)] += tick * 0.5
    return out * (1 - np.exp(-t / 0.0005)) * 0.5


def wet_step(level=1.0):
    n = int(0.22 * SR)
    t = secs(n)
    thud = colored(n, 120, 1600, -3) * np.exp(-t / 0.03)
    slosh = colored(n, 1500, 9000) * np.exp(-((t - 0.035) ** 2) / (2 * 0.03 ** 2)) * 0.8
    return (thud + slosh) * (1 - np.exp(-t / 0.003)) * level * 0.6


def splash():
    n = int(1.0 * SR)
    t = secs(n)
    body = colored(n, 300, 9000, -1) * np.exp(-t / 0.16) * (1 - np.exp(-t / 0.006))
    drops = np.zeros(n)
    for _ in range(40):
        i = int(rng.uniform(0.05, 0.8) * SR)
        m = int(0.02 * SR)
        drops[i : i + m] += colored(m, 2500, 9000) * np.exp(-secs(m) / 0.004) * rng.uniform(0.1, 0.35)
    return (body + drops) * 0.9


def thunder(seconds=5.0):
    n = int(seconds * SR)
    t = secs(n)
    rumble = colored(n, 25, 260, -4)
    mod = 0.55 + 0.45 * np.interp(t, np.linspace(0, seconds, 40), rng.uniform(0, 1, 40))
    env = (1 - np.exp(-t / 0.12)) * np.exp(-t / 1.6) * mod
    crack = colored(n, 400, 4000, -2) * np.exp(-t / 0.18) * 0.35
    return rumble * env + crack * (1 - np.exp(-t / 0.02))


def train(seconds):
    n = int(seconds * SR)
    t = secs(n)
    body = colored(n, 35, 400, -3) * 0.6
    clack = np.zeros(n)
    k = 0.3
    while k < seconds - 0.2:
        for off in (0.0, 0.11):
            i = int((k + off) * SR)
            m = int(0.06 * SR)
            clack[i : i + m] += colored(m, 150, 1800) * np.exp(-secs(m) / 0.012)
        k += 0.46
    env = np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** 1.5
    return lowpass((body + clack * 0.7) * env, 1200)


def ceramic_on_steel():
    n = int(0.9 * SR)
    t = secs(n)
    thud = np.sin(2 * np.pi * 150 * t) * np.exp(-t / 0.06)
    ring = sum(a * np.exp(-d * t) * np.sin(2 * np.pi * f * t) for f, a, d in [(2110, 0.5, 9), (3380, 0.3, 14), (5150, 0.18, 20), (980, 0.35, 12)])
    tick = colored(n, 1000, 8000) * np.exp(-t / 0.004)
    return (thud * 0.9 + ring * 0.5 + tick * 0.4) * (1 - np.exp(-t / 0.0008)) * 0.7


def wood_click():
    m = int(0.05 * SR)
    return colored(m, 1200, 6000) * np.exp(-secs(m) / 0.005) * 0.5 + np.sin(2 * np.pi * 1900 * secs(m)) * np.exp(-secs(m) / 0.01) * 0.3


def bell(freq, dur=2.0):
    n = int(dur * SR)
    t = secs(n)
    out = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.9) + 0.35 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-t / 0.3) + 0.15 * np.sin(2 * np.pi * freq * 5.4 * t) * np.exp(-t / 0.12)
    return out * (1 - np.exp(-t / 0.001)) * 0.3


def plink(freq):
    m = int(0.09 * SR)
    t = secs(m)
    sweep = freq * (1 + 0.4 * np.exp(-t / 0.01))
    return np.sin(2 * np.pi * np.cumsum(sweep) / SR) * np.exp(-t / 0.018) * 0.25


def cloth_shake():
    n = int(0.6 * SR)
    t = secs(n)
    flap = colored(n, 200, 4000, -2) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t)) ** 2 * np.exp(-t / 0.25)
    return flap * 0.5


def cricket_bed(seconds):
    n = int(seconds * SR)
    t = secs(n)
    chirp = np.sin(2 * np.pi * 4600 * t) * (np.sin(2 * np.pi * 32 * t) > 0.2) * (np.sin(2 * np.pi * 1.4 * t) > 0)
    return lowpass(chirp, 7000) * 0.05


def frog():
    m = int(0.35 * SR)
    t = secs(m)
    out = np.zeros(m)
    for start in (0.0, 0.16):
        tt = np.clip(t - start, 0, None)
        e = (t >= start) * np.exp(-tt / 0.05) * (1 - np.exp(-tt / 0.005))
        out += e * (np.sin(2 * np.pi * 280 * tt) + 0.6 * np.sin(2 * np.pi * 560 * tt) + 0.3 * np.sin(2 * np.pi * 840 * tt)) * (0.5 + 0.5 * np.sin(2 * np.pi * 45 * tt))
    return out * 0.25


# ----------------------------------------------------------------------------- the score
CHORDS = {
    'Fmaj7': (41, [57, 60, 64, 69]), 'Am7': (45, [55, 60, 64, 67]), 'Bbmaj7': (46, [57, 62, 65, 69]),
    'C7sus4': (48, [58, 60, 65, 67]), 'C7': (48, [58, 60, 64, 67]), 'Dm7': (50, [57, 60, 65, 69]),
    'Gm7': (43, [58, 62, 65, 70]), 'Fmaj9': (41, [57, 60, 64, 67, 72]),
}
# one entry per bar: list of (beat, chord) changes
BARS = [
    [(0, 'Fmaj7')], [(0, 'Am7')], [(0, 'Bbmaj7')], [(0, 'C7sus4'), (2, 'C7')],
    [(0, 'Fmaj7')], [(0, 'Am7')], [(0, 'Bbmaj7')], [(0, 'C7sus4'), (2, 'C7')],
    [(0, 'Dm7')], [(0, 'Bbmaj7')], [(0, 'Gm7'), (2, 'C7')],
    [(0, 'Fmaj7')], [(0, 'Am7')], [(0, 'Bbmaj7'), (2, 'C7sus4')], [(0, 'Fmaj9')],
]
MELODY = {  # bar -> [(beat, midi, beats long)]
    11: [(0, 81, 1), (1, 79, 1), (2, 77, 2)],
    12: [(0, 76, 1), (1, 79, 1), (2, 81, 2)],
    13: [(0, 77, 1), (1, 81, 1), (2, 79, 1.5), (3.5, 77, 0.5)],
    14: [(0, 77, 4)],
}


def score(bus, pad_bus, M):
    beat, bar, t0 = M['beat'], M['bar'], M['start']
    for b, changes in enumerate(BARS):
        bt = t0 + b * bar
        for ci, (cb, name) in enumerate(changes):
            end_beat = changes[ci + 1][0] if ci + 1 < len(changes) else 4
            span = end_beat - cb
            bass, rh = CHORDS[name]
            at = bt + cb * beat
            # bass
            bus.add(at, piano(mtof(bass), 3.2, 0.55), 1.0, -0.25)
            if b >= 4 and b <= 7 and span >= 4:
                bus.add(at + 2 * beat, piano(mtof(bass + 7), 2.0, 0.4), 1.0, -0.25)
            # right hand, by section
            if b <= 1 or b == 14:  # sparse / rolled
                for i, m in enumerate(rh):
                    bus.add(at + i * 0.07 + (0 if b == 14 else (1.5 * beat if i == len(rh) - 1 else 0)), piano(mtof(m), 4.5 if b == 14 else 3.0, 0.42), 1.0, -0.1 + i * 0.08)
            elif b <= 3 or 8 <= b <= 9:  # quarter-note arpeggio
                for q in range(int(span)):
                    m = rh[q % len(rh)]
                    bus.add(at + q * beat, piano(mtof(m), 2.4, 0.38 if b < 8 else 0.33), 1.0, -0.1 + 0.08 * (q % 4))
            elif b <= 7:  # walking: eighth-note arpeggio up and down (the footsteps are on these eighths)
                seq = rh + rh[-2:0:-1]
                for e in range(int(span * 2)):
                    m = seq[e % len(seq)]
                    bus.add(at + e * beat / 2, piano(mtof(m), 1.8, 0.33 + 0.06 * (e % 2 == 0)), 1.0, -0.2 + 0.1 * (e % 4))
            else:  # 10..13: chord stab + gentle quarters under the melody
                for i, m in enumerate(rh):
                    bus.add(at + i * 0.05, piano(mtof(m), 3.0, 0.32), 1.0, -0.1 + 0.07 * i)
                for q in range(1, int(span)):
                    bus.add(at + q * beat, piano(mtof(rh[(q + 1) % len(rh)] + 12), 1.6, 0.18), 1.0, 0.2)
            # pad from the bowl shot on (warmth), swelling on the smile
            if b >= 8:
                gain = 0.55 if b < 10 else 1.0
                pad_bus.add(at, pad([mtof(m) for m in rh[:4]], span * beat + 1.2, attack=0.9 if b != 10 else 0.4, release=1.4), gain, 0.0)
        for beat_i, m, ln in MELODY.get(b, []):
            bus.add(bt + beat_i * beat, piano(mtof(m), max(1.5, ln * beat + 1.2), 0.62), 1.15, 0.12)


# ----------------------------------------------------------------------------- build
def main(timeline_path=HERE / 'timeline.json', out_path=HERE / 'out' / 'audio.wav'):
    tl = json.loads(Path(timeline_path).read_text())
    dur = tl['duration']
    n = int(dur * SR)
    t = secs(n)
    cues = tl['cues']
    shot = {s['id']: s for s in tl['shots']}

    amb = Bus(n)   # ambience: rain, train, night
    sfx = Bus(n)   # foley and effects
    mus = Bus(n)   # piano
    pad_bus = Bus(n)

    # --- rain bed: bright outside, muffled under the tarp (S4-S6), fading out in S7
    inten = env_keys(t, tl['rain'])
    under = np.zeros(n)
    for sid in ('S4', 'S5', 'S6'):
        s = shot[sid]
        under[int(s['start'] * SR) : int(s['end'] * SR)] = 1
    for ch, seed_shift in (('L', 0), ('R', 1)):
        bright = colored(n, 350, 9500, -2.5)
        dull = lowpass(colored(n, 120, 4000, -3), 1100)
        patter = np.zeros(n)
        hits = rng.uniform(0, dur, int(1400 * dur))
        for h in hits:
            i = int(h * SR)
            m = 60
            if i + m < n:
                patter[i : i + m] += rng.uniform(0.05, 0.25) * np.exp(-np.arange(m) / 8) * rng.choice([-1, 1])
        patter = lowpass(patter, 9000)
        sway = 0.85 + 0.15 * np.sin(2 * np.pi * 0.13 * t + seed_shift)
        bed = (bright * (1 - 0.75 * under) + dull * (0.9 * under) + patter * (1 - 0.6 * under) * 1.6) * inten * sway
        getattr(amb, ch)[:] += bed * 0.16
    # drips from the tarp lip: in S2, S4-S7 (keeps dripping after the rain stops)
    drip_env = np.zeros(n)
    for sid in ('S2', 'S4', 'S5', 'S6', 'S7'):
        s = shot[sid]
        drip_env[int(s['start'] * SR) : int(s['end'] * SR)] = 1
    for h in np.sort(rng.uniform(0, dur, int(7 * dur))):
        i = int(h * SR)
        if drip_env[min(i, n - 1)] and (h < 49 or rng.random() < 0.3):
            amb.add(h, plink(rng.uniform(1100, 2600)), rng.uniform(0.3, 0.8), rng.uniform(-0.6, 0.6))

    # --- weather and the city
    amb.add(cues['thunder'], thunder(5.0), 0.9, 0.1)
    t_a, t_b = cues['train']
    tr = train(t_b - t_a)
    pans = np.linspace(0.8, -0.8, len(tr))
    amb.add_stereo(t_a, tr * np.cos((pans + 1) * np.pi / 4), tr * np.sin((pans + 1) * np.pi / 4), 0.35)

    # --- foley
    for w in cues['stir']:
        k = w['start']
        close = 1.0 if w['start'] > 20 else 0.55
        while k < w['end']:
            sfx.add(k, metal_clink(rng.uniform(0.97, 1.03)), 0.32 * close, 0.35)
            k += w['period']
    for wi, w in enumerate(cues['walk']):
        k, side = w['start'], 0
        while k < w['end'] - 1e-6:
            big = abs(k - cues['splash']) < 1e-3
            if not big:
                sfx.add(k, wet_step(rng.uniform(0.8, 1.0)), 0.55 if wi == 0 else 0.7, -0.15 if side else 0.15)
            k += w['period'] / 2
            side ^= 1
    sfx.add(cues['splash'], splash(), 0.8, 0.05)
    sfx.add(cues['shake'], cloth_shake(), 0.6, -0.2)
    for i in range(12):
        sfx.add(cues['shake'] + rng.uniform(0.05, 0.6), plink(rng.uniform(1800, 3200)), 0.35, rng.uniform(-0.7, 0.3))
    sfx.add(cues['bowl'], ceramic_on_steel(), 0.9, 0.15)
    sfx.add(cues['chopsticks'], wood_click(), 0.7, 0.3)
    sfx.add(cues['chopsticks'] + 0.075, wood_click(), 0.55, 0.3)
    for i, m in enumerate([89, 93, 96, 101]):  # sparkle on the smile: F6 A6 C7 F7
        sfx.add(cues['smile'] + i * 0.085, bell(mtof(m), 1.8), 0.32, -0.4 + i * 0.25)
    for i, m in enumerate([84, 86, 89, 91, 93, 89, 96]):  # wind chime on the end title (C-pentatonic over F)
        sfx.add(cues["chime"] + i * 0.33 + rng.uniform(0, 0.12), bell(mtof(m), 2.2), 0.3, rng.uniform(-0.6, 0.6))

    # --- night after the rain: crickets and a few frogs
    s7 = shot['S7']['start']
    cr = cricket_bed(dur - (s7 + 2.5))
    cr *= np.minimum(1, secs(len(cr)) / 3.0)
    amb.add(s7 + 2.5, cr, 1.0, 0.4)
    for k in (s7 + 4.2, s7 + 5.6, s7 + 6.1, s7 + 7.4, s7 + 8.3):
        amb.add(k, frog(), 0.5, rng.uniform(-0.7, -0.2))

    # --- music
    score(mus, pad_bus, tl['music'])

    # --- mix: reverb sends, levels, fades
    irL, irR = reverb_ir()
    def verb(bus, send):
        mono = (bus.L + bus.R) * 0.5 * send
        return fftconvolve(mono, irL)[:n], fftconvolve(mono, irR)[:n]
    mvL, mvR = verb(mus, 0.55)
    pvL, pvR = verb(pad_bus, 0.5)
    svL, svR = verb(sfx, 0.18)
    music_gain = env_keys(t, [[0, 0.0], [0.5, 1.0], [dur - 1.5, 1.0], [dur, 0.0]]) * 0.34
    pad_gain = 0.22
    L = amb.L + sfx.L + svL + (mus.L + mvL) * music_gain + (pad_bus.L + pvL) * pad_gain * music_gain / 0.34
    R = amb.R + sfx.R + svR + (mus.R + mvR) * music_gain + (pad_bus.R + pvR) * pad_gain * music_gain / 0.34
    fade = env_keys(t, [[0, 0], [0.8, 1], [dur - 1.2, 1], [dur, 0]])
    L *= fade
    R *= fade
    # loudness: target about -18 dBFS RMS, then a gentle limiter
    rms = np.sqrt(np.mean((L ** 2 + R ** 2) / 2))
    g = 10 ** (-18 / 20) / (rms + 1e-9)
    L, R = np.tanh(L * g * 1.1) / 1.1, np.tanh(R * g * 1.1) / 1.1
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
    if peak > 0.95:
        L, R = L * 0.95 / peak, R * 0.95 / peak

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.stack([L, R], axis=1) * 32767).astype('<i2')
    import wave
    with wave.open(str(out_path), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f'{out_path}  {dur:.1f}s  rms {20*np.log10(np.sqrt(np.mean(L**2))+1e-9):.1f} dBFS  peak {20*np.log10(max(np.max(np.abs(L)),np.max(np.abs(R)))):.1f} dBFS')


if __name__ == '__main__':
    main(*sys.argv[1:])
