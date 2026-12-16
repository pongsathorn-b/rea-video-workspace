#!/usr/bin/env bash
# Build one Gridiron Oddities episode: script.json -> voice -> timeline -> media -> audio -> render -> QA.
#   codefilm/films/gridiron/build.sh <ep>            full build -> episodes/<ep>/out/episode.mp4
#   codefilm/films/gridiron/build.sh <ep> --stills   stop after test stills (out/<ep>_*.png in films/gridiron/out)
set -euo pipefail
EP="$1"; MODE="${2:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"; CF="$(cd "$HERE/../.." && pwd)"; D="$HERE/episodes/$EP"
[ -f "$D/script.json" ] || { echo "no $D/script.json"; exit 1; }
cd "$HERE"
python3 tools/voice.py "$EP"
python3 tools/timeline.py "$EP"
if [ -f "$D/media.json" ]; then python3 tools/media.py "$EP" --fetch || python3 tools/media.py "$EP"; else mkdir -p "$D/assets"; echo '{}' > "$D/assets/assets.json"; : > "$D/credits.txt"; fi
python3 tools/credits_to_meta.py "$EP"
python3 tools/audio.py "$EP"
cd "$CF"
STILLS=$(python3 -c "import json;t=json.load(open('$D/timeline.json'));print(','.join(['0.0']+[str(round((s['start']+s['end'])/2,2)) for s in t['shots']]))")   # 0.0 = frame 0 (sound-off test)
node engine/render.mjs films/gridiron --query "ep=$EP" --prefix "$EP" --stills "$STILLS"
python3 "$CF/../scripts/shorts/safe_zone.py" "$D/out/stills_sheet.jpg" $(ls films/gridiron/out/${EP}_*.png | sort -t_ -k2 -n)
if [ -f "$D/media.json" ]; then (cd "$HERE" && python3 tools/media_fit.py "$EP") || { echo "media fit: FAIL (fix the shots above)"; [ "$MODE" = "--stills" ] || exit 1; }; fi
[ "$MODE" = "--stills" ] && { echo "stills: $D/out/stills_sheet.jpg"; exit 0; }
node engine/render.mjs films/gridiron --query "ep=$EP" --workers "${WORKERS:-4}" --crf "${CRF:-20}" --audio "$D/out/audio.wav" --out "$D/out/episode.mp4"
cd "$HERE" && python3 tools/qa.py "$EP"
