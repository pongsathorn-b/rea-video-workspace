#!/usr/bin/env bash
# Build one daily episode. Same commands locally and in GitHub Actions.
#
#   scripts/daily/build-episode.sh 2026-12-07              everything on this machine -> out/episodes/2026-12-07/episode.mp4 ...
#   scripts/daily/build-episode.sh 2026-12-07 part 2/6     frames of part 3 of 6 -> out/episodes/2026-12-07/parts/part_2.mp4
#   scripts/daily/build-episode.sh 2026-12-07 prep         sound, still, title/description, thumbnail (no frames)
#   scripts/daily/build-episode.sh 2026-12-07 assemble     joins parts/part_*.mp4 + sound -> episode.mp4, then Dual QA
set -euo pipefail
date="${1:?usage: build-episode.sh <YYYY-MM-DD> [all | prep | part K/N | assemble]}"
stage="${2:-all}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-python3}"
preset="${PRESET:-$($PY -c "import json; print(json.load(open('daily/config.json'))['preset'])")}"
q="$($PY -c "
import json, sys, urllib.parse
led = json.load(open('daily/episodes.json'))['episodes']
cat = {o['id']: o for o in json.load(open('daily/catalogue.json'))['objects']}
e = [x for x in led if x['date'] == '$date']
if not e: sys.exit('no plan for $date: run scripts/daily/pick.py first')
ep = e[0]
o = cat.get(ep['obj'], {})
params = {'obj': ep['obj'], 'preset': '$preset', 'seed': ep['seed']}
mode = ep.get('mode') or ('unbreakable' if o.get('unbreakable') else 'standard')
if mode: params['mode'] = mode
if ep.get('requester'): params['requester'] = ep['requester']
fact = ep.get('scale_fact') or o.get('scale_fact', '')
if fact: params['fact'] = fact
if ep.get('hook'): params['hook'] = ep['hook']
print(urllib.parse.urlencode(params))
")"
read -r obj seed mode < <($PY -c "
import json
ep = [x for x in json.load(open('daily/episodes.json'))['episodes'] if x['date']=='$date'][0]
print(ep['obj'], ep['seed'], ep.get('mode', 'standard'))")
out="$ROOT/out/episodes/$date"; mkdir -p "$out"
film=films/infinite-slice; fout="$ROOT/codefilm/$film/out"; mkdir -p "$fout"
p="ep_$date"
workers="${WORKERS:-$(nproc 2>/dev/null || sysctl -n hw.ncpu)}"
render() { (cd "$ROOT/codefilm" && node engine/render.mjs $film "$@"); }

prep() {
  render --info --query "$q" --prefix "$p"
  render --events --query "$q" --prefix "$p"
  cp "$fout/${p}_info.json" "$out/info.json"
  $PY codefilm/$film/audio.py "$fout/${p}_events.json" "$fout/${p}_raw.wav"
  $PY scripts/daily/loudnorm.py "$fout/${p}_raw.wav" "$out/audio.wav"
  # cover: the object whole, and the first slicing round's chunky cubes on the board (clean = no counters/mascot)
  t1=$($PY -c "
import json
rs = json.load(open('$out/info.json'))['rounds']
r = next((x for x in rs if not x.get('unbreakable')), rs[0])
print(f\"{max(1.0, r['end'] - 0.6):.2f}\")
")
  render --query "$q&clean=1" --prefix "${p}_thm" --stills "0.20,$t1"
  $PY scripts/daily/metadata.py "$date" "$out/info.json" "$out/metadata.json" > /dev/null
  $PY scripts/daily/thumb.py "$fout/${p}_thm_0.20.png" "$fout/${p}_thm_$t1.png" "$out/metadata.json" "$out/info.json" "$out/thumb.jpg"
}

mux() {
  ffmpeg -hide_banner -loglevel error -y -i "$1" -i "$out/audio.wav" -c:v copy -af apad -c:a aac -b:a 192k -shortest \
    -movflags +faststart "$out/episode.mp4"
}

echo "== $date: $obj (seed $seed, mode $mode, preset $preset, stage $stage, $workers workers)"
case "$stage" in
  all)
    prep
    render --query "$q" --workers "$workers" --crf 22 --out "$out/video.mp4" --part 0/1
    mux "$out/video.mp4" && rm -f "$out/video.mp4"
    $PY scripts/daily/qa.py "$out" ;;
  part)
    kn="${3:?part needs K/N, e.g. part 2/6}"
    render --query "$q" --workers "$workers" --crf 22 --part "$kn" --out "$out/parts/part_${kn%/*}.mp4" ;;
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
    $PY scripts/daily/qa.py "$out" ;;
  *) echo "unknown stage $stage"; exit 1 ;;
esac
