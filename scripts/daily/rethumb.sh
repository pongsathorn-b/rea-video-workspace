#!/usr/bin/env bash
# Draw a day's cover again with the current thumb.py and put it on the day's release (replacing thumb.jpg).
#   scripts/daily/rethumb.sh 2026-12-06        (needs gh, node + Chromium; then post.py --thumb sets it on YouTube)
set -euo pipefail
date="${1:?usage: rethumb.sh <YYYY-MM-DD>}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
read -r obj seed rel < <(python3 -c "
import json,sys; e=[x for x in json.load(open('daily/episodes.json'))['episodes'] if x['date']=='$date' and x.get('release')]
if not e: sys.exit('no release for $date')
print(e[0]['obj'], e[0]['seed'], e[0]['release'])")
out="$ROOT/out/episodes/$date"; mkdir -p "$out"
gh release download "$rel" -D "$out" --clobber -p info.json -p metadata.json
t1=$(python3 -c "import json; r=json.load(open('$out/info.json'))['rounds'][0]; print(f\"{max(1.0, r['end'] - 0.6):.2f}\")")
p="ep_${date}_thm"; fout="$ROOT/codefilm/films/infinite-slice/out"
(cd codefilm && node engine/render.mjs films/infinite-slice --query "obj=$obj&preset=daily&seed=$seed&clean=1" --prefix "$p" --stills "0.20,$t1")
python3 scripts/daily/thumb.py "$fout/${p}_0.20.png" "$fout/${p}_$t1.png" "$out/metadata.json" "$out/info.json" "$out/thumb.jpg"
gh release upload "$rel" "$out/thumb.jpg" --clobber
echo "new cover on $rel"
