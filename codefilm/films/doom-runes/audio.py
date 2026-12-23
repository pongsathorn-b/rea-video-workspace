#!/usr/bin/env python3
"""Soundtrack: narration (out/voice.wav from prep_voice.py) + synthesised music bed and effects, no samples.
Effects come from FILM.events() (out/events.json), so each one lands on its picture.  -> out/audio.wav"""
import json, re, subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

HERE = Path(__file__).resolve().parent; OUT = HERE / 'out'; SR = 48000
if not (OUT / 'voice.wav').exists(): subprocess.run(['python3', str(HERE / 'prep_voice.py')], check=True)
TL = json.loads((HERE / 'timeline.js').read_text().split('=', 1)[1].rstrip().rstrip(';'))
EV = json.loads((OUT / 'events.json').read_text())
N = int(round(TL['duration'] * SR)); rng = np.random.default_rng(7)
flt = lambda x, f, k: sosfilt(butter(2, f, k, fs=SR, output='sos'), x)
sec = lambda d: np.arange(int(d * SR)) / SR
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
noise = lambda d: rng.standard_normal(int(d * SR))
def put(bus, t, x, g=1.0, pan=0.0):
    i = int(t * SR); x = x[-i:] if i < 0 else x; i = max(i, 0); x = x[:max(0, N - i)]
    bus[0, i:i + len(x)] += x * g * np.cos((pan + 1) * np.pi / 4) * 1.41; bus[1, i:i + len(x)] += x * g * np.sin((pan + 1) * np.pi / 4) * 1.41

# ---- effects
def tone(f, d, dec, harm=(1, .3, .1)):
    t = sec(d); return sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(harm)) * np.exp(-t / dec) * np.minimum(1, t / .003)
def sweep(f0, f1, d): t = sec(d); return np.sin(2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * d)))
def chalk(d):
    t = sec(d); x = flt(flt(noise(d), 1800, 'highpass'), 7000, 'lowpass'); strokes = np.clip(np.sin(2 * np.pi * 3.1 * t) + .35, 0, 1) ** .6 * (.6 + .4 * np.sin(2 * np.pi * 47 * t))
    y = x * strokes * .5; per = int(SR / 3.1)
    for i in range(0, len(t), per): k = flt(noise(.02), 2500, 'highpass') * np.exp(-sec(.02) / .003); y[i:i + len(k)] += k[:len(y) - i] * .8
    return y * np.minimum(1, (d - t) / .02)
def sfx(k, d):
    if k == 'whoosh': t = sec(.45); return flt(flt(noise(.45), 500, 'highpass'), 4200, 'lowpass') * np.sin(np.pi * t / .45) ** 2 * .5
    if k == 'chalk': return chalk(d) * .8
    if k == 'pop': t = sec(.12); return np.sin(2 * np.pi * (320 * t + 2600 * t * t)) * np.exp(-t / .035) * .8
    if k == 'bubble': t = sec(.09); f = rng.uniform(380, 760); return np.sin(2 * np.pi * (f * t + 3500 * t * t)) * np.exp(-t / .025) * .4
    if k == 'ding': return tone(1318.5, 1.1, .28) * .35 + tone(1975.5, 1.1, .22) * .2
    if k == 'buzz': t = sec(.42); return flt(np.sign(np.sin(2 * np.pi * 116 * t)) * ((t < .16) | (t > .22)), 1400, 'lowpass') * np.minimum(1, (.42 - t) / .03) * .3
    if k == 'thud': t = sec(.35); return np.sin(2 * np.pi * (62 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t / .09) * .9
    if k == 'stamp':
        t = sec(1.2); x = np.sin(2 * np.pi * (46 * t + 5 * (1 - np.exp(-t * 26)))) * np.exp(-t / .28) * 1.2; c = flt(noise(.12), 3000, 'lowpass') * np.exp(-sec(.12) / .02) * .9; x[:len(c)] += c; return np.tanh(x * 1.3)
    if k == 'rise': t = sec(d); return (sweep(220, 880, d) * .22 + flt(noise(d), 2500, 'highpass') * .1) * (t / d) ** 1.4 * np.minimum(1, (d - t) / .03)
    if k == 'hum': t = sec(d + .6); return (np.sin(2 * np.pi * 110 * t) + .5 * np.sin(2 * np.pi * 165.5 * t) + .3 * np.sin(2 * np.pi * 221 * t)) * np.sin(np.pi * t / (d + .6)) ** 2 * (.7 + .3 * np.sin(2 * np.pi * 7 * t)) * .28
    if k == 'freeze': t = sec(d); return flt(noise(d), 6000, 'highpass') * np.sin(np.pi * t / d) * .14 + sweep(1900, 500, d) * np.sin(np.pi * t / d) * .08
    if k == 'tick': return flt(noise(.02), 2000, 'highpass') * np.exp(-sec(.02) / .004) * .55 + np.pad(tone(2400, .018, .006), (0, int(.02 * SR) - int(.018 * SR))) * .3
    if k == 'glitch': t = sec(d); return flt(np.sign(np.sin(2 * np.pi * np.interp(t, np.linspace(0, d, 13), rng.uniform(90, 900, 13)) * t)), 3000, 'lowpass') * (np.sin(2 * np.pi * 14 * t) > -.2) * .16
    if k in ('shine', 'fanfare'):
        notes = (76, 79, 83, 88, 91) if k == 'shine' else (72, 76, 79, 84, 84); y = np.zeros(int(1.8 * SR))
        for i, m in enumerate(notes): x = tone(mtof(m), 1.1, .3) * .24; j = int(i * (.07 if k == 'shine' else .11) * SR); y[j:j + len(x)] += x
        return y
    raise KeyError(k)
fx = np.zeros((2, N))
for i, e in enumerate(EV): put(fx, e['t'], sfx(e['kind'], e['d']), 1.0, 0 if e['kind'] in ('stamp', 'thud') else .35 * np.sin(i * 2.1))

# ---- music: 88 BPM, D minor, plucks + pad + soft kick; stops for the spoiler warning, opens to F major at the end
bpm = 88; beat = 60 / bpm; bar = 4 * beat; mus = np.zeros((2, N))
CH = [(38, (57, 62, 65, 69)), (46, (58, 62, 65, 70)), (43, (55, 58, 62, 70)), (45, (57, 61, 64, 69))]
END = [(46, (58, 62, 65, 69)), (48, (55, 60, 64, 67)), (41, (57, 60, 65, 69)), (41, (57, 60, 65, 72))]
end0 = TL['scenes'][7]['phrases'][4]['t']; wrong = TL['scenes'][4]['start']; theory = TL['scenes'][6]['phrases'][1]['t']; back = TL['scenes'][6]['phrases'][2]['t']
for b in range(int(TL['duration'] / bar) + 1):
    t0 = b * bar; root, ch = (END[b % 4] if t0 > end0 - bar else CH[b % 4]); t = sec(bar * 1.15)
    env = np.minimum(1, t / .5) * np.minimum(1, (t[-1] - t) / .4)
    for j, m in enumerate(ch):
        f = mtof(m); x = flt(sum(2 * ((f * d * t) % 1) - 1 for d in (.996, 1.004)), 900, 'lowpass') * env * .035; put(mus, t0, x, 1, (-.6, .6, -.25, .25)[j])
    put(mus, t0, np.sin(2 * np.pi * mtof(root) * t) * env * .16)
    for k in range(8):
        tt = t0 + k * beat / 2; m = ch[(k * 3 + b) % 4] + (12 if k % 3 else 24); put(mus, tt, tone(mtof(m), .7, .16, (1, .15, .22)) * (.085 if k % 2 == 0 else .055), 1, .5 * (-1) ** k)
        if t0 > 1 and not (theory - .1 < tt < back - .1): put(mus, tt, flt(noise(.05), 7000, 'highpass') * np.exp(-sec(.05) / .012), .05 if k % 2 else .028, .2)
    for k in range(4):
        if (k % 2 == 0 or t0 > wrong) and not (theory - .1 < t0 + k * beat < back - .1): put(mus, t0 + k * beat, sfx('thud', 0), .3)
ir = noise(1.6) * np.exp(-sec(1.6) / .32); ir = flt(ir, 5000, 'lowpass') / np.sqrt(np.sum(ir ** 2))
for bus, w in ((mus, .22), (fx, .16)):
    for c in (0, 1): bus[c] += w * fftconvolve(bus[c], ir)[:N]

# ---- mix: music ducks under the voice
MUS = .32
v = wavfile.read(OUT / 'voice.wav')[1].astype(float); v = np.pad(v, (0, max(0, N - len(v))))[:N]
v = flt(v, 75, 'highpass'); v /= np.max(np.abs(v)) + 1e-9
e = sosfilt(butter(1, 3.0, 'lowpass', fs=SR, output='sos'), np.abs(v)); duck = 1 - .55 * np.clip(e / .08, 0, 1)
fade = np.minimum(1, np.minimum(np.arange(N) / (.3 * SR), (N - np.arange(N)) / (1.0 * SR)))
mix = v * .85 + mus * MUS * duck * fade + fx * .42
wavfile.write(OUT / 'mix_raw.wav', SR, (np.clip(mix.T / (np.max(np.abs(mix)) + 1e-9) * .95, -1, 1)).astype(np.float32))
# two-pass loudness to -14 LUFS / -2.5 dBTP
F = 'loudnorm=I=-14:TP=-2.5:LRA=11'
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(OUT / 'mix_raw.wav'), '-af', F + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
m = json.loads(re.findall(r'\{[^{}]*\}', r)[-1])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(OUT / 'mix_raw.wav'), '-af', f"{F}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
                '-ar', str(SR), '-c:a', 'pcm_s16le', str(OUT / 'audio.wav')], check=True)
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
act = np.abs(v) > .02; print('voice %.1f dB  music under voice %.1f dB  fx %.1f dB' % (rms(v[act] * .85), rms((mus * duck * MUS)[0][act]), rms(fx[0] * .42)))
