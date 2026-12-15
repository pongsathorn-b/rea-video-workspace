"""script.json -> out/voice_<id>.wav (Piper TTS) -> out/voice.wav + voice_timing.json (line and word times).
Word times inside a line are spread by syllable-ish weight (letters + pause after punctuation); good enough for 1-3 word captions."""
import json, re, subprocess, sys, wave, pathlib
import numpy as np
HERE = pathlib.Path(__file__).parent; OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
MODEL = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/s/708749730338/scratchpad/piper/en_US-ryan-high.onnx'
S = json.load(open(HERE / 'script.json'))
SR = 22050; LEAD = 0.35; GAP = 0.32
def read(p):
    with wave.open(str(p)) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768, w.getframerate()
track, lines, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
for L in S['lines']:
    p = OUT / f"voice_{L['id']}.wav"
    subprocess.run(['piper', '-m', MODEL, '--length-scale', str(S['length_scale']), '-f', str(p)], input=L.get('say', L['text']).encode(), check=True, capture_output=True)
    x, sr = read(p); assert sr == SR, sr
    # trim silence at both ends
    env = np.abs(x) > 0.01; i0 = max(0, np.argmax(env) - int(0.02 * SR)); i1 = len(x) - max(0, np.argmax(env[::-1]) - int(0.04 * SR))
    x = x[i0:i1]; d = len(x) / SR
    words = L['text'].split(); wts = [len(re.sub(r'[^A-Za-z0-9]', '', w)) + 2 + (4 if re.search(r'[.,?!]$', w) else 0) for w in words]
    cum = np.concatenate([[0], np.cumsum(wts)]) / sum(wts)
    lines.append({**L, 'start': round(t, 3), 'end': round(t + d, 3),
                  'words': [{'w': w, 'start': round(t + cum[i] * d, 3), 'end': round(t + cum[i + 1] * d, 3)} for i, w in enumerate(words)]})
    track += [x, np.zeros(int(GAP * SR), np.float32)]; t += d + GAP
y = np.concatenate(track); y = y / (np.abs(y).max() + 1e-9) * 0.89
with wave.open(str(OUT / 'voice.wav'), 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
json.dump({'sr': SR, 'duration': round(len(y) / SR, 3), 'lines': lines}, open(HERE / 'voice_timing.json', 'w'), indent=1)
for L in lines: print(f"{L['start']:6.2f}-{L['end']:6.2f} {L['id']:7s} {L['text']}")
print('total', round(len(y) / SR, 2))
