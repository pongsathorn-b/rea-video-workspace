#!/usr/bin/env bash
# Install the sticker tool (AI upscaler on CPU): a venv with CPU torch + spandrel, and the Real-ESRGAN weights.
# Where: $STICKER_HOME (default /opt/sticker if it exists or can be created, else scripts/sticker). run.sh and pack.py look there too.
# Weights: Real-ESRGAN (BSD-3-Clause, Xintao Wang et al.), ai-forever mirror on Hugging Face; loaded with spandrel (torch weights_only).
# Needs: PyPI, download.pytorch.org, download-r2.pytorch.org, huggingface.co and its CDN (us.aws.cdn.hf.co).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="${STICKER_HOME:-}"
if [ -z "$HOME_DIR" ]; then if mkdir -p /opt/sticker 2>/dev/null && [ -w /opt/sticker ]; then HOME_DIR=/opt/sticker; else HOME_DIR="$HERE"; fi; fi
mkdir -p "$HOME_DIR/weights"
[ -x "$HOME_DIR/.venv/bin/python" ] || python3 -m venv "$HOME_DIR/.venv"
PIP="$HOME_DIR/.venv/bin/pip"
"$PIP" install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu
"$PIP" install -q spandrel numpy pillow scipy fonttools brotli
for m in RealESRGAN_x2 RealESRGAN_x4; do
  [ -s "$HOME_DIR/weights/$m.pth" ] || curl -fsSL -o "$HOME_DIR/weights/$m.pth" "https://huggingface.co/ai-forever/Real-ESRGAN/resolve/main/$m.pth"
done
"$HOME_DIR/.venv/bin/python" -c "import torch, spandrel, scipy, fontTools; print('torch', torch.__version__)"
echo "✓ sticker tool ready in $HOME_DIR  ->  scripts/sticker/run.sh <sheet.png> <name>"
