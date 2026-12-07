#!/usr/bin/env python3
"""Two-pass loudness normalisation to YouTube's -14 LUFS, true peak -1.5 dBTP (EBU R128, ffmpeg loudnorm).

  python3 scripts/daily/loudnorm.py in.wav out.wav
Pass 1 measures, pass 2 applies a linear gain with those numbers (no pumping).
"""
import json, re, subprocess, sys

src, dst = sys.argv[1:3]
TARGET = 'I=-14:TP=-2.2:LRA=11'
err = subprocess.run(['ffmpeg', '-hide_banner', '-i', src, '-af', f'loudnorm={TARGET}:print_format=json', '-f', 'null', '-'],
                     capture_output=True, text=True).stderr
m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', err, re.S).group(0))
af = (f"loudnorm={TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
      f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', af, '-ar', '48000', '-ac', '2', dst], check=True)
print(f"loudness {m['input_i']} LUFS -> -14 LUFS: {dst}")
