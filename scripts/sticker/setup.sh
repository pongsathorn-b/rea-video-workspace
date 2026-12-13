#!/usr/bin/env bash
# One-time setup for scripts/sticker/pack.py (AI upscaler on CPU). Creates scripts/sticker/.venv and downloads Real-ESRGAN weights.
# Weights: Real-ESRGAN (BSD-3-Clause, Xintao Wang et al.) from the ai-forever mirror on Hugging Face; loaded with spandrel (torch weights_only).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
[ -d "$HERE/.venv" ] || python3 -m venv "$HERE/.venv"
PIP="$HERE/.venv/bin/pip"
"$PIP" install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu
"$PIP" install -q spandrel numpy pillow scipy opencv-python-headless
mkdir -p "$HERE/weights"
for m in RealESRGAN_x2 RealESRGAN_x4; do
  [ -s "$HERE/weights/$m.pth" ] || curl -fsSL -o "$HERE/weights/$m.pth" "https://huggingface.co/ai-forever/Real-ESRGAN/resolve/main/$m.pth"
done
echo "✓ ready: $HERE/.venv/bin/python $HERE/pack.py <sheet.png> -o out/<name>"
