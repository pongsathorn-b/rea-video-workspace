#!/usr/bin/env python3
"""Measures the Suno song once and writes song_timing.json (committed), so make_script.py needs no ML at build time.

  python3 analyse_song.py <vocals.wav>      vocals.wav = the Demucs vocal stem made by scripts/beat/analyse.py on song.mp3

Writes the vocal loudness per video frame (drives the mouths) and the vocal syllable onsets (drive the karaoke highlight).
"""
import json, os, sys
import numpy as np, librosa, scipy.signal as sg

FPS, END = 30, 100.0
y, sr = librosa.load(sys.argv[1], sr=22050)
y = y[: int(END * sr)]
band = sg.sosfilt(sg.butter(4, [250, 3000], "band", fs=sr, output="sos"), y)
# loudness per video frame, 0..1 (95th percentile = 1)
hop = sr // FPS
rms = librosa.feature.rms(y=band, frame_length=hop * 2, hop_length=hop, center=True)[0]
db = 20 * np.log10(rms + 1e-6)
ref = np.percentile(db, 95)
env = np.clip((db - (ref - 30)) / 30, 0, 1)
# syllable onsets: envelope peaks, onset = where the rise passes half the peak
h2 = 110
e2 = sg.savgol_filter(librosa.feature.rms(y=band, frame_length=1024, hop_length=h2)[0], 9, 2)
f2 = sr / h2
pk, _ = sg.find_peaks(e2, distance=int(0.08 * f2), prominence=e2.max() * 0.05)
ons = []
for p in pk:
    i = p
    while i > 0 and e2[i] > e2[p] * 0.5:
        i -= 1
    t = round(i / f2, 3)
    if not ons or t - ons[-1] > 0.06:
        ons.append(t)
here = os.path.dirname(os.path.abspath(__file__))
json.dump(dict(fps=FPS, env=[round(float(v), 2) for v in env], onsets=ons), open(os.path.join(here, "song_timing.json"), "w"))
print(f"song_timing.json: {len(env)} frames, {len(ons)} onsets")
