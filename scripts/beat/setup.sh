#!/usr/bin/env bash
# Tools for scripts/beat/analyse.py (CPU only). Safe to run again.
set -euo pipefail
python3 -c "import torch" 2>/dev/null || pip install -q torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -q demucs librosa soundfile faster-whisper "git+https://github.com/CPJKU/beat_this.git"
python3 -c "import demucs, librosa, beat_this; print('beat tools ok')"
