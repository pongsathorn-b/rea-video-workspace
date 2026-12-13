#!/usr/bin/env bash
# One command for a cloud/mobile session: sticker sheet image -> checked LINE-size pack + zip.
#
#   scripts/sticker/run.sh <sheet.png> <name> [pack.py options...]
#   e.g. scripts/sticker/run.sh /root/.claude/uploads/.../image.png bunny --cols 8 --rows 5
#        scripts/sticker/run.sh refs/bunny/sheet1.png bunny --retext "24=เห้ย!@classic;38=เมื่อไหร่จะเสร็จ..."
#   a second sheet of the same set continues the numbering (see pack.py --help: --start)
#
# Does: setup on first use if the tool is not installed (venv + CPU torch + Real-ESRGAN weights, ~4 min; the cloud environment
# "rea-video-workspace" installs it into /opt/sticker when the container is built), copies the sheet to refs/<name>/ (gitignored),
# runs pack.py into out/<name>/, writes QA pages (qa-1.png ...: ten stickers each at full size, read them one by one for spelling and odd hands),
# zips to out/<name>.zip (files at the zip root), runs the LINE spec gate and prints what to send.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
sheet="${1:?usage: run.sh <sheet.png> <name> [pack.py options]}"; name="${2:?usage: run.sh <sheet.png> <name> [pack.py options]}"; shift 2
[[ "$name" =~ ^[a-z0-9-]+$ ]] || { echo "name: lowercase letters, digits and dashes" >&2; exit 1; }

# where the venv + weights live: $STICKER_HOME, else /opt/sticker (cloud environment), else next to this script
find_home() {
  for d in "${STICKER_HOME:-}" /opt/sticker "$HERE"; do
    [ -n "$d" ] && [ -x "$d/.venv/bin/python" ] && [ -s "$d/weights/RealESRGAN_x4.pth" ] && { echo "$d"; return 0; }
  done; return 1
}
SH="$(find_home || true)"
if [ -z "$SH" ]; then bash "$HERE/setup.sh"; SH="$(find_home)"; fi
export STICKER_HOME="$SH"; PY="$SH/.venv/bin/python"

mkdir -p "$ROOT/refs/$name" "$ROOT/out"
# same sheet again (e.g. a --retext fix run) -> reuse the stored copy, a new image -> sheet2, sheet3 ...
n=1; while [ -e "$ROOT/refs/$name/sheet$n.png" ] && ! cmp -s "$sheet" "$ROOT/refs/$name/sheet$n.png"; do n=$((n+1)); done
[ -e "$ROOT/refs/$name/sheet$n.png" ] || cp "$sheet" "$ROOT/refs/$name/sheet$n.png"
cd "$ROOT"
"$PY" "$HERE/pack.py" "refs/$name/sheet$n.png" -o "out/$name" "$@"
(cd out && rm -f "$name.zip" && "$PY" - "$name" <<'PYEOF'
import sys, zipfile, glob, os
n = sys.argv[1]; z = zipfile.ZipFile(f'{n}.zip', 'w', zipfile.ZIP_DEFLATED)
for f in sorted(glob.glob(f'{n}/[0-9][0-9].png')) + [f'{n}/main.png', f'{n}/tab.png']:
    if os.path.exists(f): z.write(f, os.path.basename(f))       # files at the zip root, as LINE wants
print(f'zip: out/{n}.zip ({len(z.namelist())} files)')
PYEOF
)
"$PY" "$HERE/specs.py" "out/$name" || echo "(spec gate failed: fix before uploading to LINE)"
echo "send: out/$name/contact.png (overview), out/$name/qa-*.png (check), out/$name.zip (files)"
