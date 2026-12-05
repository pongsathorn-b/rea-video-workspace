#!/usr/bin/env bash
# Build one daily episode end to end. Same command locally and in GitHub Actions.
#   scripts/daily/build-episode.sh 2026-12-07            -> out/episodes/2026-12-07/{episode.mp4, thumb.jpg, contact.jpg, metadata.json, qa.json}
# The day must be planned first (scripts/daily/pick.py). Rerunning after a crash resumes the frame render.
# Exit code: 0 = built and QA passed; 1 = failed (the folder keeps whatever was made, for the failure report).
set -euo pipefail
date="${1:?usage: build-episode.sh <YYYY-MM-DD>}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
read -r obj seed < <(python3 -c "
import json,sys; e=[x for x in json.load(open('daily/episodes.json'))['episodes'] if x['date']=='$date']
if not e: sys.exit('no plan for $date: run scripts/daily/pick.py first')
print(e[0]['obj'], e[0]['seed'])")
preset="${PRESET:-$(python3 -c "import json; print(json.load(open('daily/config.json'))['preset'])")}"   # PRESET=test: an 8 s check of the pipeline
out="$ROOT/out/episodes/$date"; mkdir -p "$out"
film=films/infinite-slice; fout="$ROOT/codefilm/$film/out"; mkdir -p "$fout"
q="obj=$obj&preset=$preset&seed=$seed"
p="ep_$date"
workers="${WORKERS:-$(nproc)}"
echo "== $date: $obj (seed $seed, preset $preset, $workers workers)"

cd codefilm
node engine/render.mjs $film --info   --query "$q" --prefix "$p"
node engine/render.mjs $film --events --query "$q" --prefix "$p"
cp "$fout/${p}_info.json" "$out/info.json"
python3 $film/audio.py "$fout/${p}_events.json" "$fout/${p}_raw.wav"
python3 "$ROOT/scripts/daily/loudnorm.py" "$fout/${p}_raw.wav" "$fout/${p}.wav"
node engine/render.mjs $film --query "$q&xsec=0.5&clean=1" --prefix "${p}_cut" --stills 0.1
node engine/render.mjs $film --query "$q" --workers "$workers" --crf 20 --audio "$fout/${p}.wav" --out "$out/episode.mp4"
cd "$ROOT"
python3 scripts/daily/metadata.py "$date" "$out/info.json" "$out/metadata.json" > /dev/null
python3 scripts/daily/thumb.py "$fout/${p}_cut_0.10.png" "$out/metadata.json" "$out/thumb.jpg"
python3 scripts/daily/qa.py "$out"
