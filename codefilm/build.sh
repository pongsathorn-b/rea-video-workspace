#!/usr/bin/env bash
# Build one film end to end: sound cues -> soundtrack -> frames -> MP4 with audio.  Same command locally and in CI.
#   codefilm/build.sh carrot-slice                 -> media/carrot-slice.mp4
#   codefilm/build.sh carrot-slice /tmp/x.mp4      (custom output)
# Rerunning after a crash resumes the frame render from the chunks already done.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
film="${1:?usage: build.sh <film> [out.mp4]}"; film="${film#films/}"; film="${film%/}"
dir="$HERE/films/$film"; [ -f "$dir/index.html" ] || { echo "no film at $dir" >&2; exit 1; }
out="$(realpath -m "${2:-$HERE/../media/$film.mp4}")"
workers="${WORKERS:-$(nproc)}"
cd "$HERE"
mkdir -p "$dir/out"
node engine/render.mjs "films/$film" --events
audio=()
if [ -f "$dir/audio.py" ]; then python3 "$dir/audio.py"; audio=(--audio "$dir/out/audio.wav"); fi
node engine/render.mjs "films/$film" --workers "$workers" "${audio[@]}" --out "$out"
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height -of compact "$out"
