#!/usr/bin/env python3
"""Sticker sheet -> LINE-sized transparent PNGs.

  scripts/sticker/.venv/bin/python scripts/sticker/pack.py refs/sticker-gpt-40/sheet1.png -o out/sticker-gpt-40 --cols 8 --rows 5

Steps: transparent background (alpha, or flood-filled white) -> split into the grid (each piece keeps only the shapes whose centre is in its cell)
-> Real-ESRGAN upscale on CPU (x2 or x4) -> trim -> white sticker outline -> fit into 370x320 (even sizes) -> NN.png,
plus main.png (240x240), tab.png (96x74) from --main N, and contact.png for checking by eye.
Weights come from scripts/sticker/setup.sh. Add --no-ai for a plain Lanczos resize (baseline for comparison).
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))

def matte(im, white_thr=244):
    """RGBA with a real alpha channel, or RGB on white -> alpha by flood fill from the border."""
    im = im.convert('RGBA'); a = np.array(im)
    if a[..., 3].min() < 250:
        return im
    rgb = a[..., :3].astype(int)
    near_white = (rgb.min(axis=2) >= white_thr)
    lab, _ = ndi.label(near_white)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    a[..., 3] = np.where(bg, 0, 255)
    return Image.fromarray(a, 'RGBA')

def cell_pieces(alpha, cols, rows, grow):
    """Per grid cell, a boolean mask of what belongs to that sticker.
    Shapes = components of the alpha dilated by `grow` (text, body, sparkles). Big shapes go to the cell holding their centre;
    small ones (sparkles, hearts, tone marks that did not join) go to the cell of the nearest big shape, so a decoration that
    drifts over a cell line stays with its own sticker."""
    H, W = alpha.shape
    solid = alpha > 24
    lab, n = ndi.label(ndi.binary_dilation(solid, iterations=grow))
    idx = range(1, n + 1)
    area = np.array(ndi.sum(solid, lab, idx)); cents = np.array(ndi.center_of_mass(solid, lab, idx))
    top = np.sort(area)[::-1][:cols * rows]
    big = area >= 0.12 * np.median(top)
    cell = lambda cy, cx: (min(rows - 1, int(cy / H * rows)), min(cols - 1, int(cx / W * cols)))
    owner = {}
    bigc = cents[big]
    for i in range(n):
        if big[i]:
            owner[i + 1] = cell(*cents[i])
        else:
            j = np.argmin(((bigc - cents[i]) ** 2).sum(axis=1)) if len(bigc) else 0
            owner[i + 1] = cell(*bigc[j])
    out = {}
    for i, rc in owner.items():
        out.setdefault(rc, np.zeros_like(solid))
        out[rc] |= (lab == i) & solid
    return out

class Up:
    def __init__(self, scale, ai=True):
        self.scale, self.ai = scale, ai
        if ai:
            import torch
            from spandrel import ModelLoader
            torch.set_num_threads(os.cpu_count() or 4)
            self.torch = torch
            self.m = ModelLoader().load_from_file(os.path.join(HERE, 'weights', f'RealESRGAN_x{scale}.pth')).cpu().eval()
    def __call__(self, rgb):  # PIL RGB -> PIL RGB, scale x
        if not self.ai:
            return rgb.resize((rgb.width * self.scale, rgb.height * self.scale), Image.LANCZOS)
        t = self.torch
        x = t.from_numpy(np.array(rgb)).permute(2, 0, 1).float().div(255)[None]
        with t.no_grad():
            y = self.m(x)
        return Image.fromarray((y[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).round().astype('uint8'))

def process(piece_rgba, up, outline, box):
    bg = Image.new('RGB', piece_rgba.size, 'white'); bg.paste(piece_rgba, mask=piece_rgba.split()[3])
    big = up(bg)
    al = piece_rgba.split()[3].resize(big.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
    al = al.point(lambda v: 0 if v < 60 else (255 if v > 190 else int((v - 60) * 255 / 130)))   # crisp but anti-aliased edge
    rgba = big.convert('RGBA'); rgba.putalpha(al)
    bb = rgba.getbbox()
    rgba = rgba.crop(bb)
    # white outline = dilated alpha painted white behind the art
    pad = outline + 2
    canvas = Image.new('RGBA', (rgba.width + 2 * pad, rgba.height + 2 * pad), (255, 255, 255, 0))
    canvas.alpha_composite(rgba, (pad, pad))
    if outline:
        m = np.array(canvas.split()[3]) > 40
        m = ndi.binary_dilation(m, structure=np.ones((3, 3)), iterations=outline)
        halo = Image.fromarray((m * 255).astype('uint8'), 'L').filter(ImageFilter.GaussianBlur(0.7))
        white = Image.new('RGBA', canvas.size, (255, 255, 255, 255)); white.putalpha(halo)
        white.alpha_composite(canvas); canvas = white
    # fit into box (LINE: max 370x320), even dimensions
    bw, bh = box
    s = min(bw / canvas.width, bh / canvas.height)
    w, h = max(2, int(canvas.width * s) // 2 * 2), max(2, int(canvas.height * s) // 2 * 2)
    return canvas.resize((w, h), Image.LANCZOS)

def contact(files, cols, path):
    ims = [Image.open(f) for f in files]
    cw, ch = 185, 160
    sheet = Image.new('RGB', (cols * cw, ((len(ims) + cols - 1) // cols) * ch), (200, 200, 205))
    for i, im in enumerate(ims):
        t = im.copy(); t.thumbnail((cw - 6, ch - 6))
        sheet.paste(t, ((i % cols) * cw + (cw - t.width) // 2, (i // cols) * ch + (ch - t.height) // 2), t)
    sheet.save(path)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sheet'); ap.add_argument('-o', '--out', required=True)
    ap.add_argument('--cols', type=int, default=8); ap.add_argument('--rows', type=int, default=5)
    ap.add_argument('--scale', type=int, default=4, choices=[2, 4]); ap.add_argument('--no-ai', action='store_true')
    ap.add_argument('--grow', type=int, default=0, help='px that join shapes of one sticker (default: width/200)')
    ap.add_argument('--outline', type=int, default=6, help='white sticker outline, px at final size')
    ap.add_argument('--box', default='370x320'); ap.add_argument('--main', type=int, default=1, help='which sticker becomes main.png / tab.png')
    ap.add_argument('--start', type=int, default=1, help='first number (for a 2nd sheet continue at 41...)')
    ap.add_argument('--only', help='comma list of numbers to (re)do')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    box = tuple(int(v) for v in a.box.split('x'))
    im = matte(Image.open(a.sheet)); al = np.array(im.split()[3])
    pieces = cell_pieces(al, a.cols, a.rows, grow=a.grow or max(4, im.width // 200))
    up = Up(a.scale, ai=not a.no_ai)
    only = {int(v) for v in a.only.split(',')} if a.only else None
    rgba = np.array(im); files = []
    for r in range(a.rows):
        for c in range(a.cols):
            n = a.start + r * a.cols + c
            m = pieces.get((r, c))
            if m is None: print(f'{n:02d}: empty cell'); continue
            ys, xs = np.where(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            pad = 4; y0, x0 = max(0, y0 - pad), max(0, x0 - pad); y1, x1 = min(im.height, y1 + pad), min(im.width, x1 + pad)
            crop = rgba[y0:y1, x0:x1].copy(); crop[..., 3] = np.where(m[y0:y1, x0:x1], crop[..., 3], 0)
            f = os.path.join(a.out, f'{n:02d}.png'); files.append(f)
            if only is None or n in only:
                out = process(Image.fromarray(crop, 'RGBA'), up, a.outline, box); out.save(f)
                print(f'{n:02d}: {im.width // a.cols}px cell -> {out.width}x{out.height}', flush=True)
    contact([f for f in files if os.path.exists(f)], a.cols, os.path.join(a.out, 'contact.png'))
    mf = os.path.join(a.out, f'{a.main:02d}.png')
    if os.path.exists(mf):
        s = Image.open(mf)
        for name, sz in (('main', (240, 240)), ('tab', (96, 74))):
            t = s.copy(); t.thumbnail(sz, Image.LANCZOS); cv = Image.new('RGBA', sz, (0, 0, 0, 0)); cv.alpha_composite(t, ((sz[0] - t.width) // 2, (sz[1] - t.height) // 2)); cv.save(os.path.join(a.out, f'{name}.png'))
    print('done ->', a.out)

if __name__ == '__main__':
    main()
