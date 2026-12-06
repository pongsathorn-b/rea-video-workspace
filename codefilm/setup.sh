#!/usr/bin/env bash
# One-time setup for codefilm (code-only animated films) + rea-video (video reverse-engineering).
# Safe to run again. Needs: Node.js >= 18, Python >= 3.10, ffmpeg.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"

need() { command -v "$1" >/dev/null 2>&1 || { echo "✗ missing $1 — $2" >&2; exit 1; }; }
need node "install Node.js 18+ (https://nodejs.org)"
need python3 "install Python 3.10+"
need ffmpeg "macOS: brew install ffmpeg · Ubuntu: sudo apt install ffmpeg · Windows: winget install Gyan.FFmpeg"

# 1) Playwright + Chromium (the renderer drives a headless browser, one page per worker)
# three.js (3D films) always comes from codefilm/node_modules, even when Playwright is installed globally
if node -e "require('playwright')" 2>/dev/null; then
  echo "✓ playwright already available"
  [ -f "$HERE/node_modules/three/build/three.module.js" ] || (cd "$HERE" && PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install --no-audit --no-fund)
else
  (cd "$HERE" && npm install --no-audit --no-fund)
  (cd "$HERE" && npx playwright install chromium)
fi

# 2) Python audio synthesis
python3 -c "import numpy, scipy" 2>/dev/null || python3 -m pip install --quiet numpy scipy
echo "✓ numpy + scipy"

# 3) rea-video: reverse-engineer a reference video shot by shot (https://github.com/JuneYaooo/rea-video)
if command -v rea-video >/dev/null 2>&1; then
  echo "✓ rea-video already installed"
else
  REA="${REA_VIDEO_DIR:-$HOME/.local/share/rea-video-src}"
  [ -d "$REA/.git" ] || git clone --depth 1 https://github.com/JuneYaooo/rea-video.git "$REA"
  bash "$REA/scripts/install_skill.sh"     # installs the CLI and links the skill into ~/.claude/skills
fi
echo "done. try:  node $HERE/engine/render.mjs $HERE/films/rain-noodle --still 24.5"
