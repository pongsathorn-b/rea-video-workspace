#!/usr/bin/env bash
# One command for a cloud/mobile session: sticker sheet image -> checked LINE-size pack + zip.
#
#   scripts/sticker/run.sh <sheet.png> <name> [pack.py options...]
#   e.g. scripts/sticker/run.sh /root/.claude/uploads/.../image.png bunny --cols 8 --rows 5
#        scripts/sticker/run.sh refs/bunny/sheet1.png bunny --retext "24=เห้ย!@classic;38=เมื่อไหร่จะเสร็จ..."
#   a second sheet continues the numbering:  ... --start 41 -o out/bunny  (see pack.py --help)
#
# Does: setup on first use (venv + CPU torch + Real-ESRGAN weights, ~4 min, needs PyPI, download.pytorch.org, huggingface.co),
# copies the sheet to refs/<name>/ (gitignored), runs pack.py into out/<name>/, writes QA pages (qa-1.png ...: ten stickers each at full size,
# read them one by one for spelling and odd hands), zips to out/<name>.zip and prints what to send.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
sheet="${1:?usage: run.sh <sheet.png> <name> [pack.py options]}"; name="${2:?usage: run.sh <sheet.png> <name> [pack.py options]}"; shift 2
[[ "$name" =~ ^[a-z0-9-]+$ ]] || { echo "name: lowercase letters, digits and dashes" >&2; exit 1; }
[ -x "$HERE/.venv/bin/python" ] && [ -s "$HERE/weights/RealESRGAN_x4.pth" ] || bash "$HERE/setup.sh"
mkdir -p "$ROOT/refs/$name" "$ROOT/out"
# same sheet again (e.g. a --retext fix run) -> reuse the stored copy, a new image -> sheet2, sheet3 ...
n=1; while [ -e "$ROOT/refs/$name/sheet$n.png" ] && ! cmp -s "$sheet" "$ROOT/refs/$name/sheet$n.png"; do n=$((n+1)); done
[ -e "$ROOT/refs/$name/sheet$n.png" ] || cp "$sheet" "$ROOT/refs/$name/sheet$n.png"
cd "$ROOT"
"$HERE/.venv/bin/python" "$HERE/pack.py" "refs/$name/sheet$n.png" -o "out/$name" "$@"
(cd out && rm -f "$name.zip" && "$HERE/.venv/bin/python" - "$name" <<'PY'
import sys, zipfile, glob
n = sys.argv[1]; z = zipfile.ZipFile(f'{n}.zip', 'w', zipfile.ZIP_DEFLATED)
import os
for f in sorted(glob.glob(f'{n}/[0-9][0-9].png')) + [f'{n}/main.png', f'{n}/tab.png']:
    if os.path.exists(f): z.write(f, os.path.basename(f))       # files at the zip root, as LINE wants
print(f'zip: out/{n}.zip ({len(z.namelist())} files)')
PY
)
"$HERE/.venv/bin/python" "$HERE/specs.py" "out/$name" || echo "(spec gate failed: fix before uploading to LINE)"
echo "send: out/$name/contact.png (overview), out/$name/qa-*.png (check), out/$name.zip (files)"
