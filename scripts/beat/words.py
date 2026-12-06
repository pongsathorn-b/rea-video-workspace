#!/usr/bin/env python3
"""Word time stamps of a song's vocal stem, to time subtitles / cards / cuts to a sung song.

  python3 scripts/beat/words.py out/x/beat/stems/htdemucs/mix/vocals.wav [--from 0 --to 64] [--lang en] [--model large-v3-turbo]

What works (case 003, a Suno song in Thai + English):
- English words: `large-v3-turbo`, language en, NO initial prompt (a lyrics prompt made it worse). Sung Thai comes out as
  English sound-alikes ("Boon" = ปูน), which still gives the time of each Thai word in a call-and-response.
- Sung Thai text: unusable in every setting. Count syllables with vocal-envelope onsets instead
  (codefilm/films/soldier-cement-suno/analyse_song.py): a 9-syllable line shows up as exactly 9 onsets.
faster-whisper is fed a 16 kHz float array from ffmpeg (its bundled PyAV rejects file paths). CPU: ~4 min for 2 min of audio.
"""
import argparse, subprocess
import numpy as np
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("audio")
ap.add_argument("--from", dest="t0", type=float, default=0.0)
ap.add_argument("--to", dest="t1", type=float, default=None)
ap.add_argument("--lang", default="en")
ap.add_argument("--model", default="large-v3-turbo")
a = ap.parse_args()
cmd = ["ffmpeg", "-loglevel", "error", "-ss", str(a.t0)] + (["-to", str(a.t1)] if a.t1 else []) + \
      ["-i", a.audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)
m = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, _ = m.transcribe(x, language=a.lang, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
for s in segs:
    print(f"{s.start + a.t0:7.2f}-{s.end + a.t0:7.2f}  {s.text.strip()}")
    print("         " + "  ".join(f"{w.word.strip()}@{w.start + a.t0:.2f}" for w in s.words))
