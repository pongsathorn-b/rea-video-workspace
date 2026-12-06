#!/usr/bin/env bash
# Start a new case: one reference video -> cases/NNN-<slug>/ (+ local refs/ and out/ folders).
#
#   scripts/new-case.sh <slug> <video-url-or-local-file>
#   e.g. scripts/new-case.sh infinite-slice-coconut https://vt.tiktok.com/ZSsnRJFVR/
#   NO_DECOMPOSE=1 scripts/new-case.sh ...     # only create the folders and download
#
# Does: picks the next number, copies cases/_template, downloads the video (yt-dlp) to refs/<id>/ref.mp4,
# fills case.json from the video's metadata, runs `rea-video decompose` into out/<id>/.
# Then (Claude): rea-video review out/<id> -> fill review_answers.json -> apply-review -> write README.md,
# copy review_answers.json + summary into cases/<id>/rea-video/, run scripts/build-index.py.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
slug="${1:?usage: new-case.sh <slug> <url-or-file>}"; src="${2:?usage: new-case.sh <slug> <url-or-file>}"
[[ "$slug" =~ ^[a-z0-9-]+$ ]] || { echo "slug: lowercase letters, digits and dashes only" >&2; exit 1; }

last=$(ls -d "$ROOT"/cases/[0-9][0-9][0-9]-* 2>/dev/null | sed 's|.*/cases/\([0-9]*\)-.*|\1|' | sort -n | tail -1)
id=$(printf "%03d-%s" $((10#${last:-0} + 1)) "$slug")
case_dir="$ROOT/cases/$id"; ref_dir="$ROOT/refs/$id"; out_dir="$ROOT/out/$id"
mkdir -p "$ref_dir" "$out_dir"
cp -r "$ROOT/cases/_template" "$case_dir"; mkdir -p "$case_dir/rea-video"
echo "case: $id"

if [ -f "$src" ]; then
  cp "$src" "$ref_dir/ref.mp4"; echo '{}' > "$ref_dir/ref.info.json"
else
  yt-dlp -q -f "mp4/bestvideo*+bestaudio/best" --merge-output-format mp4 --write-info-json \
    -o "$ref_dir/ref.%(ext)s" "$src"
fi

python3 - "$case_dir/case.json" "$ref_dir/ref.info.json" "$id" "$src" <<'PY'
import json, sys, datetime
p, info_p, cid, src = sys.argv[1:]
c = json.load(open(p)); info = json.load(open(info_p))
c['id'] = cid
c['title'] = (info.get('title') or cid).strip()
c['reference'] = {'url': src if '://' in src else '', 'creator': info.get('uploader') or info.get('channel') or '',
                  'platform': info.get('extractor_key') or '',
                  'format': '9:16' if (info.get('height') or 0) > (info.get('width') or 1) else '16:9'}
c['analysed'] = datetime.date.today().isoformat()
json.dump(c, open(p, 'w'), indent=2, ensure_ascii=False); open(p, 'a').write('\n')
PY

if [ -n "${NO_DECOMPOSE:-}" ]; then echo "skipped rea-video (NO_DECOMPOSE set)"; exit 0; fi
rea-video decompose "$ref_dir/ref.mp4" -o "$out_dir" --lang en 2>&1 | tee "$out_dir/decompose.log" | tail -3
rea-video summary "$out_dir/breakdown.json" > "$case_dir/rea-video/summary.txt" 2>&1 || true
echo
echo "next: rea-video review out/$id  ->  fill out/$id/review_answers.json  ->  rea-video apply-review out/$id --by claude"
echo "      cp out/$id/review_answers.json cases/$id/rea-video/ && rea-video summary out/$id/breakdown.json > cases/$id/rea-video/summary.txt"
echo "      write cases/$id/README.md, then python3 scripts/build-index.py"
