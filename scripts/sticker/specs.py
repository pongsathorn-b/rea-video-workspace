#!/usr/bin/env python3
"""LINE spec gate for a packed sticker set (adapted from the user's line-character-studio engine/specs.py).

  python3 scripts/sticker/specs.py out/<name>        # prints FAIL lines and PASS/FAIL, exit 1 on FAIL

Checks: exactly 01..NN.png + main.png + tab.png in the folder, N in {8,16,24,32,40}, sticker <= 370x320 with even sides, main 240x240, tab 96x74,
RGBA with a transparent corner, each file < 1 MB, >= 10 px transparent margin round every sticker, and out/<name>.zip holding exactly those files at its root.
Optional meta check: out/<name>/meta.json (title_en, title_th <= 40, desc_en, desc_th <= 160; LINE counts every non-ASCII character as 2).
"""
import os, sys, glob, re, json, zipfile
from PIL import Image

def width(t): return sum(1 if ord(c) < 128 else 2 for c in t)

def check(d):
    d = d.rstrip('/'); errs = []
    files = sorted(os.path.basename(f) for f in glob.glob(os.path.join(d, '*.png')) if not os.path.basename(f).startswith(('contact', 'qa')))
    nums = [f for f in files if re.fullmatch(r'\d\d\.png', f)]
    n = len(nums)
    if n not in (8, 16, 24, 32, 40): errs.append(f'sticker count {n} not in 8/16/24/32/40')
    if nums != [f'{i:02d}.png' for i in range(1, n + 1)]: errs.append('numbering is not 01..NN')
    for need in ('main.png', 'tab.png'):
        if need not in files: errs.append(f'missing {need}')
    extra = set(files) - set(nums) - {'main.png', 'tab.png'}
    if extra: errs.append(f'unexpected files {sorted(extra)}')
    for f in files:
        p = os.path.join(d, f); im = Image.open(p)
        if f in nums:
            if im.width > 370 or im.height > 320 or im.width % 2 or im.height % 2: errs.append(f'{f} size {im.size}')
        else:
            exp = {'main.png': (240, 240), 'tab.png': (96, 74)}[f] if f in ('main.png', 'tab.png') else None
            if exp and im.size != exp: errs.append(f'{f} size {im.size} != {exp}')
        if im.mode != 'RGBA' or im.getchannel('A').getpixel((0, 0)) != 0: errs.append(f'{f} not transparent RGBA')
        if os.path.getsize(p) >= 1_000_000: errs.append(f'{f} >= 1 MB')
        if f in nums:
            bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
            m = min(bb[0], bb[1], im.width - bb[2], im.height - bb[3]) if bb else 0
            if m < 10: errs.append(f'{f} margin {m}px < 10')
    z = d + '.zip'
    if not os.path.exists(z): errs.append(f'zip {z} missing')
    else:
        with zipfile.ZipFile(z) as zf:
            if sorted(zf.namelist()) != files: errs.append('zip contents differ from the folder (files must sit at the zip root)')
            if zf.testzip(): errs.append('zip is corrupt')
    mp = os.path.join(d, 'meta.json')
    if os.path.exists(mp):
        meta = json.load(open(mp))
        for k, lim in (('title_en', 40), ('title_th', 40), ('desc_en', 160), ('desc_th', 160)):
            if k not in meta: errs.append(f'meta.json missing {k}')
            elif width(meta[k]) > lim: errs.append(f'meta {k} too wide {width(meta[k])}/{lim}')
    return n, errs

if __name__ == '__main__':
    n, errs = check(sys.argv[1])
    for e in errs: print('FAIL', e)
    print(('PASS' if not errs else 'FAIL'), f'{n} stickers')
    sys.exit(1 if errs else 0)
