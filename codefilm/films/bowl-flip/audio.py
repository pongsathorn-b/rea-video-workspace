#!/usr/bin/env python3
"""Soundtrack = the Suno song (song.mp3, made by the user on suno.com). Suno put a 7 s instrumental intro before the hook, so the clip
starts at script.json "clip0" (song bar 5, where the hook is sung) and runs DURATION seconds, to bar 34 where the drums drop out.
Writes out/audio.wav: 48 kHz stereo, a 0.25 s fade at the very end."""
import json, os, subprocess

here = os.path.dirname(os.path.abspath(__file__))
sc = json.load(open(os.path.join(here, "script.json")))
dur, t0 = sc["duration"], sc["clip0"]
os.makedirs(os.path.join(here, "out"), exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-i", os.path.join(here, "song.mp3"), "-t", f"{dur:.3f}",
                "-af", f"afade=t=out:st={dur - 0.25:.3f}:d=0.25", "-ar", "48000", "-ac", "2",
                os.path.join(here, "out", "audio.wav")], check=True)
print(f"out/audio.wav: {dur:.3f}s from song.mp3 at {t0:.3f}s")
