#!/usr/bin/env bash
# Build one daily episode. Same commands locally and in GitHub Actions.
#
#   scripts/daily/build-episode.sh 2026-12-07              everything on this machine -> out/episodes/2026-12-07/episode.mp4 ...
#
# The picture is the slow part (software 3D, no GPU), so GitHub Actions splits it over several machines:
#   scripts/daily/build-episode.sh 2026-12-07 part 2/6     frames of part 3 of 6 -> out/episodes/2026-12-07/parts/part_2.mp4
#   scripts/daily/build-episode.sh 2026-12-07 prep         sound, still, title/description, thumbnail (no frames)
#   scripts/daily/build-episode.sh 2026-12-07 assemble     joins parts/part_*.mp4 + sound -> episode.mp4, then QA
#
# Output: episode.mp4, thumb.jpg, contact.jpg, metadata.json, qa.json, info.json. The day must be planned first
# (scripts/daily/pick.py). Rerunning after a crash resumes the frame render. PRESET=test: an 8 s check of the pipeline.
# Exit code: 0 = built and QA passed; 1 = failed (the folder keeps whatever was made, for the failure report).
set -euo pipefail
date="${1:?usage: build-episode.sh <YYYY-MM-DD> [all | prep | part K/N | assemble]}"
stage="${2:-all}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
read -r obj seed < <(python3 -c "
import json,sys; e=[x for x in json.load(open('daily/episodes.json'))['episodes'] if x['date']=='$date']
if not e: sys.exit('no plan for $date: run scripts/daily/pick.py first')
print(e[0]['obj'], e[0]['seed'])")
preset="${PRESET:-$(python3 -c "import json; print(json.load(open('daily/config.json'))['preset'])")}"
out="$ROOT/out/episodes/$date"; mkdir -p "$out"
film=films/infinite-slice; fout="$ROOT/codefilm/$film/out"; mkdir -p "$fout"
q="obj=$obj&preset=$preset&seed=$seed"
p="ep_$date"
workers="${WORKERS:-$(nproc)}"
render() { (cd "$ROOT/codefilm" && node engine/render.mjs $film "$@"); }

prep() {        # everything except the frames: a few minutes
  render --info --query "$q" --prefix "$p"
  render --events --query "$q" --prefix "$p"
  cp "$fout/${p}_info.json" "$out/info.json"
  python3 codefilm/$film/audio.py "$fout/${p}_events.json" "$fout/${p}_raw.wav"
  python3 scripts/daily/loudnorm.py "$fout/${p}_raw.wav" "$out/audio.wav"
  # cover: the object whole, and the first round's big cubes on the board (clean = no counters)
  t1=$(python3 -c "import json; r=json.load(open('$out/info.json'))['rounds'][0]; print(f\"{max(1.0, r['end'] - 0.6):.2f}\")")
  render --query "$q&clean=1" --prefix "${p}_thm" --stills "0.20,$t1"
  python3 scripts/daily/metadata.py "$date" "$out/info.json" "$out/metadata.json" > /dev/null
  python3 scripts/daily/thumb.py "$fout/${p}_thm_0.20.png" "$fout/${p}_thm_$t1.png" "$out/metadata.json" "$out/info.json" "$out/thumb.jpg"
}

mux() {         # picture + normalised sound -> episode.mp4
  ffmpeg -hide_banner -loglevel error -y -i "$1" -i "$out/audio.wav" -c:v copy -af apad -c:a aac -b:a 192k -shortest \
    -movflags +faststart "$out/episode.mp4"
}

echo "== $date: $obj (seed $seed, preset $preset, stage $stage, $workers workers)"
case "$stage" in
  all)
    prep
    render --query "$q" --workers "$workers" --crf 20 --out "$out/video.mp4" --part 0/1
    mux "$out/video.mp4" && rm -f "$out/video.mp4"
    python3 scripts/daily/qa.py "$out" ;;
  part)
    kn="${3:?part needs K/N, e.g. part 2/6}"
    render --query "$q" --workers "$workers" --crf 20 --part "$kn" --out "$out/parts/part_${kn%/*}.mp4" ;;
  prep)
    prep ;;
  assemble)
    n=$(ls "$out"/parts/part_*.mp4 2>/dev/null | wc -l)
    [ "$n" -gt 0 ] || { echo "no parts in $out/parts"; exit 1; }
    for ((k = 0; k < n; k++)); do
      [ -f "$out/parts/part_$k.mp4" ] || { echo "part $k of $n is missing"; exit 1; }
      echo "file '$out/parts/part_$k.mp4'"
    done > "$out/parts/list.txt"
    ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$out/parts/list.txt" -c copy "$out/video.mp4"
    mux "$out/video.mp4" && rm -f "$out/video.mp4"
    python3 scripts/daily/qa.py "$out" ;;     # checks the joined frame count against the film
  *) echo "unknown stage $stage"; exit 1 ;;
esac
