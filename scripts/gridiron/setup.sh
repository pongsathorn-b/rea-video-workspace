#!/usr/bin/env bash
# Fresh cloud session setup for the Gridiron Oddities daily run (idempotent): Python deps, Piper voice, codefilm engine deps.
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 -c "import piper" 2>/dev/null || pip install -q piper-tts
python3 -c "import scipy, numpy, PIL" 2>/dev/null || pip install -q scipy numpy pillow
V="$HOME/.cache/gridiron"; mkdir -p "$V"
for f in en_US-ryan-high.onnx en_US-ryan-high.onnx.json; do
  [ -s "$V/$f" ] || curl -sSfL -o "$V/$f" "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/$f"
done
command -v ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg)
node -e "require('playwright')" 2>/dev/null || [ -f codefilm/setup.sh ] && bash codefilm/setup.sh >/dev/null 2>&1 || true
echo "gridiron setup ok: voice $(ls $V)"
