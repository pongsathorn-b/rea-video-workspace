"""Soundtrack: Piper voice-over + synthesised tension bed (ducked under the voice) + SFX on the timeline cues -> out/audio.wav (44.1 kHz stereo)."""
import json, wave, pathlib
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
HERE = pathlib.Path(__file__).parent; OUT = HERE / 'out'
TL = json.load(open(HERE / 'timeline.json')); C = TL['cues']; SR = 44100; N = int(TL['duration'] * SR)
rng = np.random.default_rng(7)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def put(buf, x, at, g=1.0):
    i = int(at * SR); j = min(len(buf), i + len(x));
    if i < len(buf): buf[i:j] += g * x[:j - i]
# --- voice
with wave.open(str(OUT / 'voice.wav')) as w: v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; vsr = w.getframerate()
v = resample_poly(v, 2, 1) if vsr == 22050 else v
voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
voice = hp(voice, 90) * 1.0
# --- music bed: 96 bpm, A minor, Am F C G, sub pulse + pad + ticks
bpm = 96; beat = 60 / bpm; t = np.arange(N) / SR
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]; f = lambda m: 440 * 2 ** ((m - 69) / 12)
pad = np.zeros(N); bass = np.zeros(N); tick = np.zeros(N)
bar = 4 * beat
for bi in range(int(TL['duration'] / bar) + 1):
    ch = chords[bi % 4]; i0 = int(bi * bar * SR); n = int(bar * SR); tt = np.arange(n) / SR
    seg = sum(np.sin(2 * np.pi * f(m) * tt + 0.3 * np.sin(2 * np.pi * 0.5 * tt)) + 0.4 * np.sin(2 * np.pi * 2 * f(m) * tt) for m in ch) / 3
    seg *= np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.3)
    put(pad, seg, bi * bar, 0.10)
    for k in range(4):
        n2 = int(beat * SR); t2 = np.arange(n2) / SR
        put(bass, np.sin(2 * np.pi * f(ch[0] - 24) * t2) * env(n2, 0.005, 0.25), bi * bar + k * beat, 0.5)
        put(tick, hp(rng.standard_normal(int(0.04 * SR)), 6000) * env(int(0.04 * SR), 0.001, 0.012), bi * bar + k * beat + beat / 2, 0.12)
music = lp(pad, 2500) + bass + tick
# the bed drops out for the 'Heidi' moment and the crash, then returns
gate = np.ones(N)
for a, b in [(C['heidi'] - 0.05, C['zoomout'] - 0.2), (C['crash'], C['crash'] + 0.7)]:
    gate[int(a * SR):int(b * SR)] = 0.15
gate = lp(gate, 8)
# ducking under the voice
venv = lp(np.abs(voice), 6); duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.35 + 1e-9), 0, 1)
music *= gate * duck
# --- sfx
sfx = np.zeros(N)
def static(at, d=0.5): n = int(d * SR); x = bp(rng.standard_normal(n), 800, 7000) * env(n, 0.005, d * 0.6); put(sfx, x, at, 0.35)
def whoosh(at, d=0.35):
    n = int(d * SR); x = rng.standard_normal(n); fc = np.linspace(300, 4000, n); y = np.zeros(n)
    for k in range(0, n, 512): y[k:k + 512] = bp(x[k:k + 512], fc[k] * 0.7, fc[k] * 1.3, 1)
    put(sfx, y * np.sin(np.pi * np.arange(n) / n) ** 2, at - d * 0.7, 0.35)
def boom(at, g=0.7): n = int(0.8 * SR); tt = np.arange(n) / SR; put(sfx, np.sin(2 * np.pi * (55 * np.exp(-tt * 3)) * tt * 1.0 + 0) * env(n, 0.002, 0.3), at, g)
def crowd(at, d=1.6, g=0.45):
    n = int(d * SR); x = lp(hp(rng.standard_normal(n), 250), 2200); x *= np.minimum(1, np.arange(n) / (0.15 * SR)) * np.exp(-np.arange(n) / (0.9 * SR)); put(sfx, x, at, g)
def ring(a, b):
    tt = np.arange(int((b - a) * SR)) / SR
    bell = (np.sin(2 * np.pi * 1150 * tt) + 0.6 * np.sin(2 * np.pi * 1480 * tt)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * tt)))
    on = ((tt % 0.9) < 0.55).astype(float); put(sfx, lp(bell * on, 5000) * 0.18, a)
def crash(at):
    n = int(1.2 * SR); x = rng.standard_normal(n) * env(n, 0.001, 0.25); put(sfx, lp(x, 6000), at, 0.8); boom(at, 0.9)
    for k in range(40): put(sfx, hp(rng.standard_normal(300), 3000) * env(300, 0.0005, 0.002), at + rng.uniform(0, 0.9), rng.uniform(0.2, 0.6))
def whistle(at):
    for k, d in [(0, 0.35), (0.45, 0.7)]:
        n = int(d * SR); tt = np.arange(n) / SR; x = np.sin(2 * np.pi * (2900 * tt + 40 / (2 * np.pi * 32) * np.sin(2 * np.pi * 32 * tt))) * np.minimum(1, tt / 0.02) * np.minimum(1, (d - tt) / 0.05)
        put(sfx, x + 0.1 * hp(rng.standard_normal(n), 2000), at + k, 0.22)
static(C['static1']); static(C['static2'])
for s in TL['shots'][1:]: whoosh(s['start'])
boom(C['heidi'], 0.5)
crowd(C['td1']); crowd(C['td2'], 2.2, 0.55); boom(C['td1'], 0.4); boom(C['td2'], 0.5)
ring(C['ring'], C['crash']); crash(C['crash'])
boom(C['zero'], 0.6); whistle(C['whistle']); crowd(C['whistle'] + 0.1, 2.0, 0.4)
# real stadium sound from the footage (CC BY 2.0 clip), under the scenes that show it
import subprocess
amb = np.zeros(N); raw = HERE / 'out' / 'raw' / 'Devin_Singletary_touchdown_(51394753691).webm'
if raw.exists() and (HERE / 'out' / 'assets' / 'td_singletary').exists():
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(raw), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-']); clip = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    sh = {x['id']: x for x in TL['shots']}
    def seg(at, src_in, dur, g):
        a = clip[int(src_in * SR):int((src_in + dur) * SR)]; n = len(a); f = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.08 * SR)); put(amb, a * f, at, g)
    seg(0, 0.4, C['static1'], 0.9)
    seg(sh['field']['start'], 7.7, C['td1'] + 0.35 - sh['field']['start'], 1.0); seg(C['td1'] + 0.35, 10.2, sh['field']['end'] - C['td1'] - 0.35, 1.0)
    seg(sh['final']['start'], 0.2, sh['final']['end'] - sh['final']['start'], 0.8)
    amb = hp(amb, 120) / (np.abs(amb).max() + 1e-9) * 0.35 * duck
mix = voice * 1.0 + music * 0.55 + sfx * 0.6 + amb
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
# loudness ~ -14 LUFS-ish: scale RMS of the voiced part, keep peak under -1 dBFS
rms = np.sqrt(np.mean(mix[np.abs(voice) > 0.02] ** 2)); mix *= 0.2 / rms; mix /= max(1, np.abs(mix).max() / 0.89)
fade = np.ones(N); fade[-int(0.5 * SR):] = np.linspace(1, 0, int(0.5 * SR)); mix *= fade
st = np.stack([mix, mix], 1)
with wave.open(str(OUT / 'audio.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('audio', N / SR, 's peak', np.abs(mix).max())
for k, at in C.items():
    i = int(at * SR); a = np.sqrt(np.mean(sfx[i:i + 4410] ** 2)); print(f'  cue {k:8s} {at:6.2f}s sfx rms {a:.3f}')
