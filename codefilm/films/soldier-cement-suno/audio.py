#!/usr/bin/env python3
"""Soundtrack = the Suno song (song.mp3, made by the user on suno.com), cut at bar 36 where its beat stops.
Writes out/audio.wav: 48 kHz stereo, the first DURATION seconds, a 0.25 s fade at the very end."""
import json, os, subprocess

here = os.path.dirname(os.path.abspath(__file__))
dur = json.load(open(os.path.join(here, "script.json")))["duration"]
os.makedirs(os.path.join(here, "out"), exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(here, "song.mp3"), "-t", f"{dur:.3f}",
                "-af", f"afade=t=out:st={dur - 0.25:.3f}:d=0.25", "-ar", "48000", "-ac", "2",
                os.path.join(here, "out", "audio.wav")], check=True)
print(f"out/audio.wav: {dur:.3f}s from song.mp3")
