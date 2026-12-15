"""Soundtrack: voice + synthesised music bed (mood from script.json, ducked under the voice) + SFX on cuts, fx and sfx cues
-> episodes/<ep>/out/audio.wav (44.1 kHz stereo, about -14 LUFS).  Usage: python3 tools/audio.py <ep>.
Every sound is made here in numpy: no samples, nothing to license."""
import json, sys, wave, pathlib
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
EP = pathlib.Path(__file__).resolve().parent.parent / 'episodes' / sys.argv[1]; OUT = EP / 'out'
TL = json.load(open(EP / 'timeline.json')); SR = 44100; N = int(TL['duration'] * SR)
rng = np.random.default_rng(abs(hash(sys.argv[1])) % 2**32)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def put(buf, x, at, g=1.0):
    i = max(0, int(at * SR)); j = min(len(buf), i + len(x))
    if i < len(buf): buf[i:j] += g * x[:j - i]
f = lambda m: 440 * 2 ** ((m - 69) / 12)
# ---------- voice
with wave.open(str(OUT / 'voice.wav')) as w: v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; vsr = w.getframerate()
v = resample_poly(v, 2, 1) if vsr == 22050 else v
voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]; voice = hp(voice, 90)
# ---------- music bed
MOODS = {   # bpm, chords (MIDI), pad brightness, pluck
    'tension':   (96, [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], 2500, False),
    'mystery':   (84, [[50, 53, 57], [46, 50, 53], [48, 51, 55], [45, 49, 52]], 2000, False),
    'wholesome': (90, [[48, 52, 55], [55, 59, 62], [57, 60, 64], [53, 57, 60]], 4000, True),
    'funny':     (112, [[53, 57, 60], [55, 59, 62], [52, 55, 59], [57, 60, 64]], 4500, True),
    'hype':      (128, [[52, 55, 59], [48, 52, 55], [55, 59, 62], [50, 54, 57]], 5000, False),
}
bpm, chords, bright, pluck = MOODS.get(TL.get('mood', 'tension'), MOODS['tension'])
beat = 60 / bpm; bar = 4 * beat
pad = np.zeros(N); bass = np.zeros(N); perc = np.zeros(N)
for bi in range(int(TL['duration'] / bar) + 1):
    ch = chords[bi % 4]; n = int(bar * SR); tt = np.arange(n) / SR
    seg = sum(np.sin(2 * np.pi * f(m) * tt + 0.3 * np.sin(2 * np.pi * 0.5 * tt)) + 0.4 * np.sin(2 * np.pi * 2 * f(m) * tt) for m in ch) / 3
    put(pad, seg * np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.3), bi * bar, 0.10)
    for k in range(4):
        n2 = int(beat * SR); t2 = np.arange(n2) / SR; t0 = bi * bar + k * beat
        put(bass, np.sin(2 * np.pi * f(ch[0] - 24) * t2) * env(n2, 0.005, 0.25), t0, 0.5)
        put(perc, hp(rng.standard_normal(int(0.04 * SR)), 6000) * env(int(0.04 * SR), 0.001, 0.012), t0 + beat / 2, 0.12)
        if bpm >= 110 and k % 2 == 0:     # kick on 1 and 3 for upbeat moods
            n3 = int(0.3 * SR); t3 = np.arange(n3) / SR; put(perc, np.sin(2 * np.pi * (50 + 90 * np.exp(-t3 * 30)) * t3) * env(n3, 0.001, 0.12), t0, 0.5)
        if pluck:
            m = ch[(k + bi) % 3] + 12; n4 = int(0.4 * SR); t4 = np.arange(n4) / SR
            put(pad, (np.sin(2 * np.pi * f(m) * t4) + 0.3 * np.sin(4 * np.pi * f(m) * t4)) * env(n4, 0.003, 0.09), t0 + (beat / 2 if k % 2 else 0), 0.16)
music = lp(pad, bright) + bass + perc
gate = np.ones(N)
for s in TL['sfx']:
    if s['type'] == 'drop': gate[int(s['at'] * SR):int(s.get('end', s['at'] + 1.2) * SR)] = 0.12   # music cuts out for a beat of silence
gate = lp(gate, 8)
venv = lp(np.abs(voice), 6); duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.35 + 1e-9), 0, 1)
music *= gate * duck
# ---------- sfx library
sfx = np.zeros(N)
def static(at, d=0.5): n = int(d * SR); put(sfx, bp(rng.standard_normal(n), 800, 7000) * env(n, 0.005, d * 0.6), at, 0.35)
def whoosh(at, d=0.35):
    n = int(d * SR); x = rng.standard_normal(n); fc = np.linspace(300, 4000, n); y = np.zeros(n)
    for k in range(0, n, 512): y[k:k + 512] = bp(x[k:k + 512], fc[k] * 0.7, fc[k] * 1.3, 1)
    put(sfx, y * np.sin(np.pi * np.arange(n) / n) ** 2, at - d * 0.7, 0.3)
def boom(at, g=0.7): n = int(0.8 * SR); tt = np.arange(n) / SR; put(sfx, np.sin(2 * np.pi * (55 * np.exp(-tt * 3)) * tt) * env(n, 0.002, 0.3), at, g)
def slam(at): boom(at, 0.8); n = int(0.25 * SR); put(sfx, lp(rng.standard_normal(n), 3000) * env(n, 0.001, 0.05), at, 0.6)
def crowd(at, d=1.6, g=0.45):
    n = int(d * SR); x = lp(hp(rng.standard_normal(n), 250), 2200); x *= np.minimum(1, np.arange(n) / (0.15 * SR)) * np.exp(-np.arange(n) / (0.9 * SR)); put(sfx, x, at, g)
def ring(a, b):
    tt = np.arange(int(max(0.1, b - a) * SR)) / SR
    bell = (np.sin(2 * np.pi * 1150 * tt) + 0.6 * np.sin(2 * np.pi * 1480 * tt)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * tt)))
    put(sfx, lp(bell * ((tt % 0.9) < 0.55), 5000) * 0.18, a)
def crash(at):
    n = int(1.2 * SR); put(sfx, lp(rng.standard_normal(n) * env(n, 0.001, 0.25), 6000), at, 0.8); boom(at, 0.9)
    for k in range(40): put(sfx, hp(rng.standard_normal(300), 3000) * env(300, 0.0005, 0.002), at + rng.uniform(0, 0.9), rng.uniform(0.2, 0.6))
def whistle(at):
    for k, d in [(0, 0.35), (0.45, 0.7)]:
        n = int(d * SR); tt = np.arange(n) / SR
        x = np.sin(2 * np.pi * (2900 * tt + 40 / (2 * np.pi * 32) * np.sin(2 * np.pi * 32 * tt))) * np.minimum(1, tt / 0.02) * np.minimum(1, (d - tt) / 0.05)
        put(sfx, x + 0.1 * hp(rng.standard_normal(n), 2000), at + k, 0.22)
def ding(at):   # cash register
    n = int(0.9 * SR); tt = np.arange(n) / SR
    put(sfx, (np.sin(2 * np.pi * 2093 * tt) + 0.5 * np.sin(2 * np.pi * 3136 * tt)) * env(n, 0.002, 0.25), at, 0.25)
    for k in range(12): put(sfx, hp(rng.standard_normal(600), 4000) * env(600, 0.0005, 0.004), at + 0.05 + k * 0.045, 0.3)
def tick(at, n=10, span=1.0):   # count-up / typing clicks
    for k in range(n): put(sfx, hp(rng.standard_normal(400), 3000) * env(400, 0.0003, 0.003), at + span * k / n, 0.25)
def scratch(at):   # record scratch
    n = int(0.45 * SR); tt = np.arange(n) / SR; fm = 300 + 900 * np.abs(np.sin(2 * np.pi * 3.5 * tt))
    put(sfx, bp(rng.standard_normal(n), 200, 3000) * 0.4 + 0.5 * np.sin(2 * np.pi * np.cumsum(fm) / SR) * env(n, 0.002, 0.2), at, 0.35)
def riser(at, d=1.2):
    n = int(d * SR); tt = np.arange(n) / SR
    put(sfx, (bp(rng.standard_normal(n), 1500, 8000) * 0.3 + 0.3 * np.sin(2 * np.pi * np.cumsum(200 + 1400 * (tt / d) ** 2) / SR)) * (tt / d) ** 2, at - d, 0.4)
SFX = {'static': static, 'whoosh': whoosh, 'boom': boom, 'slam': slam, 'crowd': crowd, 'crash': crash, 'whistle': whistle,
       'ding': ding, 'scratch': scratch, 'riser': riser, 'tick': tick}
for s in TL['shots'][1:]: whoosh(s['start'])
for s in TL['shots']:     # scene sounds
    sc, a, d = s['scene'], s['start'], s['end'] - s['start']
    if sc['type'] == 'switchboard': ca = a + sc.get('crash_at', 1e9); ring(a + 0.1, min(ca, s['end'])); (ca < s['end']) and crash(ca)
    if sc['type'] == 'rule': tick(a + 0.2, 16, max(0.6, d * 0.55) - 0.2); sc.get('stamp') and slam(a + sc.get('stamp_at', d * 0.6))
    if sc['type'] == 'bignum': tick(a + 0.15, 12, min(d * 0.6, 1.3) - 0.15)
    if sc['type'] == 'play': crowd(a + sc.get('td_at', min(d - 0.3, 1.6)), 2.0, 0.5)
    if sc['type'] in ('footage',): crowd(a, d, 0.18)
for f in TL['fx']:        # visual fx carry their own hit
    {'stamp': slam, 'touchdown': lambda t: (crowd(t, 2.2, 0.55), boom(t, 0.5)), 'money': ding, 'static': static,
     'flash': lambda t: boom(t, 0.45), 'shake': lambda t: boom(t, 0.6)}.get(f['type'], lambda t: None)(f['at'])
for s in TL['sfx']:
    if s['type'] == 'ring': ring(s['at'], s.get('end', s['at'] + 1.5))
    elif s['type'] in SFX: SFX[s['type']](s['at'])
mix = voice + music * 0.55 + sfx * 0.6
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
rms = np.sqrt(np.mean(mix[np.abs(voice) > 0.02] ** 2)); mix *= 0.2 / rms; mix /= max(1, np.abs(mix).max() / 0.89)
fade = np.ones(N); k = int(0.08 * SR); fade[-k:] = np.linspace(1, 0, k); mix *= fade
st = np.stack([mix, mix], 1)
with wave.open(str(OUT / 'audio.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('audio', round(N / SR, 2), 's, mood', TL.get('mood'), 'peak', round(float(np.abs(mix).max()), 3))
