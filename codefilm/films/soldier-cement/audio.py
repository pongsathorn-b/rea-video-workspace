#!/usr/bin/env python3
"""Soundtrack for soldier-cement, synthesised from script.json (no samples, no AI voice).

- Voice: an additive formant synthesiser "sings" every syllable: harmonics of f0 weighted by vowel formant resonances,
  consonants as shaped noise bursts, Thai tones as pitch contours placed on the B-flat minor pentatonic.
  Nok = the notes as written; Bam = a fifth lower with darker formants; "both" = the two in fifths.
- Music: UK 2-step garage, 134 BPM, B-flat minor: kick on 1 and the "and" of 3, clap 2/4, swung hats (64 %),
  sub bass Gb-Ab-Bb, Gbmaj7-Ab7-Bbm7 pads and organ stabs. Drums held back until bar 13, a 1-bar stop (bar 17) with a tape stop,
  re-drop on bar 18 (the recipe measured on case 003).
- SFX: pops / blips on subtitle and gloss cards, trowel scrapes, riser into the drop, a fail buzzer.
Writes out/audio.wav (44.1 kHz stereo).
"""
import json, os
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "script.json")))
SR = 44100
BAR, STEP = S["bar"], S["step"]
BEAT = BAR / 4
DUR = S["duration"]
N = int(DUR * SR) + SR
rng = np.random.default_rng(134)


def T(bar, step=0.0):
    return (bar - 1) * BAR + step * STEP


def hz(m):
    return 440.0 * 2 ** ((np.asarray(m) - 69) / 12)


def place(buf, x, t, gain=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0:
        return
    a, b = max(0, i), min(len(buf), i + len(x))
    buf[a:b] += gain * x[a - i:b - i]


def adsr(n, a=0.005, d=0.05, s=0.6, r=0.05):
    e = np.ones(n) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    na = min(na, n); e[:na] = np.linspace(0, 1, na, endpoint=False)
    nd = min(nd, max(0, n - na)); e[na:na + nd] = np.linspace(1, s, nd, endpoint=False)
    if nr and n > nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, min(hi, SR / 2 - 100)], "band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "high", fs=SR, output="sos"), x)


# ======================================================================== voice
FORM = {  # F1, F2, F3 (Hz), bandwidths fixed below
    "a": (780, 1250, 2550), "aa": (800, 1200, 2500), "e": (480, 2000, 2650), "ae": (640, 1750, 2500), "i": (300, 2300, 3000),
    "o": (460, 850, 2500), "u": (330, 900, 2300), "uu": (320, 780, 2300), "ue": (360, 1450, 2450), "ə": (500, 1400, 2500),
}
DIPH = {"ai": ("a", "i"), "aai": ("aa", "i"), "oi": ("o", "i")}
NASAL = (260, 1700, 2600)
VOICE = {"nok": dict(shift=0, fs=1.12, bright=1.0, breath=0.05, pan=-0.25),
         "bam": dict(shift=-7, fs=0.94, bright=0.8, breath=0.04, pan=0.25)}


def formant_track(v, n, coda):
    a, b = DIPH.get(v, (v, v))
    fa, fb = np.array(FORM.get(a, FORM["a"]), float), np.array(FORM.get(b, FORM["a"]), float)
    k = np.clip((np.linspace(0, 1, n) - 0.35) / 0.5, 0, 1)[:, None] if a != b else np.zeros((n, 1))
    F = fa * (1 - k) + fb * k
    if coda in ("n", "m", "ng"):
        kn = np.clip((np.linspace(0, 1, n) - 0.7) / 0.15, 0, 1)[:, None]
        F = F * (1 - kn) + np.array(NASAL) * kn
    return F


def noise_burst(dur, lo, hi, shape="exp"):
    n = max(8, int(dur * SR))
    x = bp(rng.standard_normal(n), lo, hi)
    e = np.exp(-np.linspace(0, 5, n)) if shape == "exp" else np.sin(np.linspace(0, np.pi, n))
    return x * e / (np.abs(x).max() + 1e-9)


def consonant(on, fs):
    """(noise, voicing_delay_s): the noise burst before the vowel and how long the voice waits."""
    if on in ("th",): return noise_burst(0.06, 2200 * fs, 6500, "sin") * 0.55, 0.035
    if on == "t": return noise_burst(0.018, 2500, 7000) * 0.7, 0.01
    if on == "p": return noise_burst(0.014, 500, 2200) * 0.6, 0.008
    if on == "k": return noise_burst(0.03, 1400, 3600) * 0.6, 0.02
    if on == "ch": return noise_burst(0.07, 2600, 7000, "sin") * 0.5, 0.05
    if on == "s": return noise_burst(0.09, 4500, 9500, "sin") * 0.45, 0.07
    if on == "h": return noise_burst(0.06, 700, 3000, "sin") * 0.3, 0.04
    if on in ("b", "d"): return noise_burst(0.008, 80, 600) * 0.6, 0.0
    return np.zeros(1), 0.0


def sing(s, who):
    P = VOICE[who]
    dur = max(0.07, s["dur"])
    nc, delay = consonant(s["on"], P["fs"])
    n = int((dur + 0.04) * SR)
    t = np.arange(n) / SR
    m0, m1 = s["n0"] + P["shift"], s["n1"] + P["shift"]
    k = np.clip(t / dur, 0, 1)
    if s["n1"] - s["n0"] > 2:              # rising tone: dip first, then up
        mm = m0 + (m1 - m0) * k ** 2.2
    elif s["n0"] - s["n1"] > 2:            # falling: hold, then drop
        mm = m0 + (m1 - m0) * np.clip((k - 0.25) / 0.75, 0, 1) ** 1.5
    else:
        mm = m0 + (m1 - m0) * k
    if dur > 0.25:
        mm = mm + 0.18 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.15) / 0.2, 0, 1)
    f0 = hz(mm)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    F = formant_track(s["v"], n, s["coda"]) * P["fs"]
    Bw = np.array([90, 120, 160]) * P["fs"]
    out = np.zeros(n)
    for h in range(1, 40):
        fh = h * f0
        if fh.min() > 5000: break
        g = sum(1.0 / (1 + ((fh - F[:, i]) / (Bw[i] / 2)) ** 2) * (1.0, 0.7, 0.35)[i] for i in range(3))
        g = (g + 0.02) * h ** (-0.9 if P["bright"] > 0.9 else -1.15)
        out += g * np.sin(h * ph)
    # breath noise through the same formants (rough)
    out += P["breath"] * bp(rng.standard_normal(n), 500, 4000) * np.abs(out).max()
    # envelope: consonant delay, stop codas cut short (glottal stop on dead syllables), nasals softer at the end
    env = np.clip((t - delay) / 0.012, 0, 1)
    end = dur * (0.78 if s["coda"] == "k" else 1.0)
    env *= np.clip((end - t) / 0.03, 0, 1)
    if s["coda"] in ("n", "m"):
        env *= 1 - 0.45 * np.clip((k - 0.7) / 0.2, 0, 1)
    out *= env
    out /= np.abs(out).max() + 1e-9
    if len(nc) > 1:
        out[:len(nc)] += nc[:n]
    if s["coda"] == "k":                       # tiny release click of the final stop
        i = int(end * SR)
        c = noise_burst(0.012, 1200, 3500) * 0.25
        out[i:i + len(c)] += c[:max(0, n - i)]
    if s["coda"] == "s":
        i = int(dur * 0.75 * SR); c = noise_burst(0.08, 4500, 9500, "sin") * 0.4
        out[i:i + len(c)] += c[:max(0, n - i)]
    return out * (0.55 + 0.45 * s["acc"])


def voice_bus():
    L, R = np.zeros(N), np.zeros(N)
    for s in S["syllables"]:
        for who in (["nok", "bam"] if s["who"] == "both" else [s["who"]]):
            x = sing(s, who) * (0.72 if s["who"] == "both" else 1.0)
            p = VOICE[who]["pan"]
            place(L, x * np.sqrt(0.5 - p / 2), s["t"]); place(R, x * np.sqrt(0.5 + p / 2), s["t"])
    return L, R


# ======================================================================== drums
def kick():
    n = int(0.42 * SR); t = np.arange(n) / SR
    f = 46 + 95 * np.exp(-t * 32)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    click = np.zeros(n); c = noise_burst(0.006, 1500, 6000); click[:len(c)] = c * 0.25
    return np.tanh(1.6 * (x + click))


def clap():
    n = int(0.25 * SR); out = np.zeros(n)
    for k, d in enumerate([0.0, 0.011, 0.022]):
        b = noise_burst(0.02 if k < 2 else 0.2, 900, 4200); i = int(d * SR)
        out[i:i + len(b)] += b[:n - i] * (0.6 if k < 2 else 1.0)
    return out / np.abs(out).max()


def hat(open_=False):
    d = 0.22 if open_ else 0.045
    n = int(d * SR); x = hp(rng.standard_normal(n), 7000, 4)
    return x * np.exp(-np.linspace(0, 6 if not open_ else 4, n)) / 3


def snare_hit():
    n = int(0.18 * SR); t = np.arange(n) / SR
    return (0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) + bp(rng.standard_normal(n), 1500, 7000) * np.exp(-t * 22) * 0.6)


SWING = 0.64   # off-16th sits at 64 % of the 8th


def step_time(bar, st):
    # swing: odd 16ths pushed late
    base = T(bar, st)
    if st % 2 == 1:
        base += (SWING - 0.5) * 2 * STEP
    return base


def drums_bus(full=False):
    out = np.zeros(N); kicks = []
    K, C, Hc, Ho = kick(), clap(), hat(), hat(True)
    spans = [[13, 26]] if full else S["music"]["drums"]
    for a, b in spans:
        for bar in range(a, b + 1):
            for st in (0, 10):
                place(out, K, step_time(bar, st), 1.0 if st == 0 else 0.85); kicks.append(step_time(bar, st))
            if bar % 2 == 0:                                     # extra kick pick-up every other bar (2-step variation)
                place(out, K, step_time(bar, 15), 0.45)
            for st in (4, 12):
                place(out, C, step_time(bar, st), 0.85)
            # hats as measured on the reference: 8ths, plus swung 16ths only on steps 1, 7, 9 (13 every other bar); beat 3 stays empty
            for st in (0, 2, 4, 6, 10, 12, 14):
                place(out, Ho if st == 14 and bar % 4 == 0 else Hc, step_time(bar, st), 0.5 if st % 4 == 2 else 0.32)
            for st in (1, 7, 9) + ((13,) if bar % 2 else ()):
                place(out, Hc, step_time(bar, st), 0.38)
    if not full:
        fb = S["music"]["fill_bar"]                              # snare pickup into the drop: 16ths on beat 4
        for i, st in enumerate((12, 13, 14, 15)):
            place(out, snare_hit(), T(fb, st), 0.35 + 0.15 * i)
    return out, kicks


# ======================================================================== bass + chords
# 2-bar loop (bars counted from 1): Gb on 1 (held to the "and" of 3), Ab on the "and" of 3 (syncopated with the kick), Bb whole next bar
BASS = [(0, 0, 9.5, 30), (0, 10, 5.5, 32), (1, 0, 15, 34)]      # (bar offset, step, length steps, MIDI)
CHORDS = [(0, 0, 10, [54, 58, 61, 65]), (0, 10, 6, [56, 60, 63, 66]), (1, 0, 16, [58, 61, 65, 68])]   # Gbmaj7, Ab7, Bbm7


def bass_bus(spans):
    out = np.zeros(N)
    for a, b in spans:
        for bar in range(a, b + 1):
            off = (bar - 1) % 2
            for bo, st, ln, m in BASS:
                if bo != off: continue
                n = int(ln * STEP * SR); t = np.arange(n) / SR
                f = hz(m)
                x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t) + 0.08 * np.sin(6 * np.pi * f * t)
                place(out, np.tanh(1.3 * x) * adsr(n, 0.004, 0.08, 0.85, 0.04), T(bar, st), 0.55)
    return out


def saw(f, n, detune=0.0):
    t = np.arange(n) / SR
    return signal.sawtooth(2 * np.pi * f * (1 + detune) * t + rng.uniform(0, 6.28))


def pads_bus(spans):
    out = np.zeros(N)
    for a, b in spans:
        for bar in range(a, b + 1):
            off = (bar - 1) % 2
            for bo, st, ln, notes in CHORDS:
                if bo != off: continue
                n = int(ln * STEP * SR + 0.15 * SR)
                x = sum(saw(hz(m), n, d) for m in notes for d in (-0.004, 0.004)) / 8
                x = lp(x, 1400)
                place(out, x * adsr(n, 0.06, 0.2, 0.8, 0.15), T(bar, st), 0.45)
    return out


def stabs_bus(spans):
    """Garage organ stabs: short chord hits on the off-beats after the drop."""
    out = np.zeros(N)
    for a, b in spans:
        for bar in range(a, b + 1):
            off = (bar - 1) % 2
            chord = [c for c in CHORDS if c[0] == off]
            for st in (3, 6, 11, 14):
                notes = next(c[3] for c in reversed(chord) if c[1] <= st)
                n = int(0.16 * SR); t = np.arange(n) / SR
                x = sum(np.sin(2 * np.pi * hz(m + 12) * t) + 0.5 * np.sin(4 * np.pi * hz(m + 12) * t) + 0.25 * np.sin(6 * np.pi * hz(m + 12) * t) for m in notes)
                place(out, x / 7 * np.exp(-t * 18), step_time(bar, st), 0.28)
    return out


# ======================================================================== sfx
def sfx_sound(kind, note=76):
    if kind == "pop":
        n = int(0.09 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * (900 * np.exp(-t * 30) + 300) * t) * np.exp(-t * 40)
    if kind == "blip":
        n = int(0.12 * SR); t = np.arange(n) / SR
        return signal.square(2 * np.pi * hz(note) * t) * 0.35 * np.exp(-t * 22)
    if kind == "tick":
        n = int(0.03 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 160)
    if kind == "scrape":
        n = int(0.2 * SR)
        return bp(rng.standard_normal(n), 1800, 5200) * np.sin(np.linspace(0, np.pi, n)) ** 2 * 0.6
    if kind == "fail":   # chiptune "wah wah wah waaah"
        out = []
        for i, m in enumerate([67, 66, 65, 64]):
            n = int((0.16 if i < 3 else 0.55) * SR); t = np.arange(n) / SR
            f = hz(m) * (1 + (0.02 * np.sin(2 * np.pi * 7 * t) if i == 3 else 0))
            out.append(signal.square(2 * np.pi * np.cumsum(f) / SR) * 0.3 * adsr(n, 0.005, 0.05, 0.8, 0.04))
        return np.concatenate(out)
    if kind == "riser_end":
        return np.zeros(1)
    return np.zeros(1)


def riser(t0, t1):
    n = int((t1 - t0) * SR); t = np.linspace(0, 1, n)
    x = rng.standard_normal(n)
    out = np.zeros(n); blk = 2048
    for i in range(0, n, blk):
        f = 400 + 7000 * t[i] ** 2
        out[i:i + blk] = bp(x[i:i + blk], f * 0.8, f * 1.25, 1)
    return out * t ** 2 * 0.5


def tapestop(src, t0, length=0.55):
    """Slow a buffer down to a halt from t0 (like stopping a turntable)."""
    i0 = int(t0 * SR); n = int(length * SR)
    speed = np.linspace(1, 0, n) ** 1.3
    pos = i0 + np.cumsum(speed)
    y = np.interp(pos, np.arange(len(src)), src)
    return y * np.linspace(1, 0, n) ** 0.5


def reverb(x, secs=1.2, mix=0.18):
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 7, n)); ir = lp(ir, 5000)
    ir /= np.sqrt((ir ** 2).sum())
    return x + mix * signal.fftconvolve(x, ir)[:len(x)]


# ======================================================================== mix
def main():
    vL, vR = voice_bus()
    dr, kicks = drums_bus()
    ba = bass_bus(S["music"]["bass"])
    pa = pads_bus(S["music"]["pads"])
    st = stabs_bus(S["music"]["drums"])
    # sidechain: pads, stabs and bass duck under each kick (the garage pump)
    duck = np.ones(N)
    for k in kicks:
        i = int(k * SR); n = int(0.22 * SR)
        duck[i:i + n] = np.minimum(duck[i:i + n], 1 - 0.55 * np.exp(-np.linspace(0, 5, len(duck[i:i + n]))))
    music = dr + (ba + pa + st) * duck
    # bar 17: the stop. The music runs on into a tape stop, then silence until bar 18.
    stop = S["music"]["stop_bar"]
    full = drums_bus(full=True)[0] + (bass_bus([[13, 26]]) + pads_bus([[1, 26]]) + stabs_bus([[13, 26]])) * duck
    ts = tapestop(full, T(stop))
    i0 = int(T(stop) * SR); i1 = int(T(stop + 1) * SR)
    music[i0:i1] = 0
    music[i0:i0 + len(ts)] += ts
    music[int(T(stop + 1) * SR) - 1500:int(T(stop + 1) * SR)] *= 0
    # riser into the drop (bars 11-12)
    r = riser(T(11), T(13)); place(music, r, T(11), 0.6)
    fx = np.zeros(N)
    for e in S["sfx"]:
        place(fx, sfx_sound(e["kind"], e.get("note", 76)), e["t"], e["gain"])
    # end: fade the last bar
    e0 = int(T(26) * SR); fade = np.ones(N); fade[e0:] = np.linspace(1, 0, N - e0) ** 1.5
    vL, vR = reverb(vL, 0.9, 0.16), reverb(vR, 0.9, 0.16)
    mus = reverb(music, 1.4, 0.08)
    # music ducks ~4 dB under the voice so the words stay on top of the drop
    venv = np.convolve(np.abs(vL + vR), np.ones(2205) / 2205, "same")
    venv = np.clip(venv / (np.percentile(venv, 95) + 1e-9), 0, 1)
    mus = mus * (1 - 0.37 * venv)
    L = (0.42 * mus + 0.85 * vL + 0.5 * fx) * fade
    R = (0.42 * mus + 0.85 * vR + 0.5 * fx) * fade
    st2 = np.stack([L, R], 1)[: int(DUR * SR)]
    # gentle bus compression + soft clip, then loudness to about -14 dBFS RMS
    st2 = np.tanh(st2 / (np.abs(st2).max() + 1e-9) * 1.8) / np.tanh(1.8)
    rms = np.sqrt((st2 ** 2).mean()); st2 *= 10 ** (-14 / 20) / rms
    st2 = np.clip(st2, -0.98, 0.98)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    from scipy.io import wavfile
    wavfile.write(os.path.join(HERE, "out", "audio.wav"), SR, (st2 * 32767).astype(np.int16))
    # stems for checking
    for name, x in [("voice", (vL + vR) / 2), ("music", music)]:
        y = x[: int(DUR * SR)]; y = y / (np.abs(y).max() + 1e-9) * 0.9
        wavfile.write(os.path.join(HERE, "out", f"stem_{name}.wav"), SR, (y * 32767).astype(np.int16))
    print("out/audio.wav", round(len(st2) / SR, 2), "s")


if __name__ == "__main__":
    main()
