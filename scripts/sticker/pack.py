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
# weights and converted fonts live in $STICKER_HOME/weights (set by run.sh; /opt/sticker on the cloud environment), else next to this script
STICKER_HOME = os.environ.get('STICKER_HOME') or HERE
WEIGHTS = os.path.join(STICKER_HOME, 'weights'); os.makedirs(WEIGHTS, exist_ok=True)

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
            self.m = ModelLoader().load_from_file(os.path.join(WEIGHTS, f'RealESRGAN_x{scale}.pth')).cpu().eval()
    def __call__(self, rgb):  # PIL RGB -> PIL RGB, scale x
        if not self.ai:
            return rgb.resize((rgb.width * self.scale, rgb.height * self.scale), Image.LANCZOS)
        t = self.torch
        x = t.from_numpy(np.array(rgb)).permute(2, 0, 1).float().div(255)[None]
        with t.no_grad():
            y = self.m(x)
        return Image.fromarray((y[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).round().astype('uint8'))

def mali_ttf(weight=300):
    """Mali (OFL, Thai handwriting) as a TTF for Pillow; converted once from the repo's woff2."""
    from fontTools.ttLib import TTFont
    dst = os.path.join(WEIGHTS, f'Mali-{weight}.ttf')
    if not os.path.exists(dst):
        f = TTFont(os.path.join(HERE, '..', '..', 'codefilm', 'fonts', f'mali-thai-{weight}-normal.woff2')); f.flavor = None; f.save(dst)
    return dst

def strip_text(rgba, y_limit_frac=0.4, mode='soft'):
    """Find the printed words of a sticker (dark, unsaturated blobs sitting above the body), return (rgba without them, info) or (rgba, None).
    info = dict(box=(x0,y0,x1,y1), angle=degrees, color=(r,g,b))."""
    a = np.array(rgba)
    # modes: soft (default) faint pixels count and shapes grow 1 px; tight = solid pixels only, no growing (words that touch the head);
    # classic = solid pixels, grow 2 px (decorations such as !! or smoke puffs next to the word)
    solid = a[..., 3] > (90 if mode == 'soft' else 160)
    lab, n = ndi.label(solid if mode == 'tight' else ndi.binary_dilation(solid, iterations={'soft': 1, 'classic': 2}[mode]), structure=np.ones((3, 3)))
    if n < 2: return rgba, None
    idx = range(1, n + 1); area = np.array(ndi.sum(solid, lab, idx)); body = int(np.argmax(area)) + 1
    by0 = ndi.find_objects(lab)[body - 1][0].start
    rgb = a[..., :3].astype(float); mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    dark = (mx < 215) & ((mx - mn) < 0.45 * np.maximum(mx, 1)) & solid
    pick = np.zeros_like(solid)
    for i, sl in zip(idx, ndi.find_objects(lab)):
        if i == body: continue
        m = (lab[sl] == i) & solid[sl]
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if sl[0].stop > by0 + y_limit_frac * a.shape[0]: continue
        if m.sum() > 300 and 0.6 < w / h < 1.6: continue          # a round dark thing (smoke puff, ball) is not a word
        if dark[sl][m].mean() > 0.5: pick[sl] |= m
    if pick.sum() < 40: return rgba, None
    # text = the dark pixels of those blobs; ink halo around them is removed too
    ys, xs = np.where(pick); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    ex = (box[0] - 8, box[1] - 8, box[2] + 8, box[3] + 8)       # stray marks/ghosts inside the word's area go too (not the body)
    for i, sl in zip(idx, ndi.find_objects(lab)):
        if i != body and sl[1].start >= ex[0] and sl[1].stop <= ex[2] and sl[0].start >= ex[1] and sl[0].stop <= ex[3]:
            pick[sl] |= (lab[sl] == i) & (a[..., 3][sl] > 0)
    pts = np.stack([xs, ys], 1).astype(float); c = np.cov((pts - pts.mean(0)).T)
    ang = 0.5 * np.degrees(np.arctan2(2 * c[0, 1], c[0, 0] - c[1, 1])) if c[0, 0] > c[1, 1] else 0.0
    col = tuple(int(v) for v in np.median(a[..., :3][pick & dark], axis=0)) if (pick & dark).sum() else (90, 75, 70)
    keep = ndi.binary_dilation(lab == body, iterations=3)
    clear = ndi.binary_dilation(pick, iterations=10) & ~keep    # also the glow/halo some generators put round words
    sq = np.zeros_like(clear); sq[max(0, ex[1] - 18):ex[3] + 6, max(0, ex[0] - 6):ex[2] + 6] = True
    clear |= sq & ~keep                                           # faint ghosts (alpha < 160) round the old words
    a[..., 3] = np.where(clear, 0, a[..., 3])
    return Image.fromarray(a, 'RGBA'), dict(box=box, angle=float(ang), color=col)

def latin_ttf(weight=300):
    from fontTools.ttLib import TTFont
    dst = os.path.join(WEIGHTS, f'Mali-latin-{weight}.ttf')
    if not os.path.exists(dst):
        f = TTFont(os.path.join(HERE, '..', '..', 'codefilm', 'fonts', f'mali-latin-{weight}-normal.woff2')); f.flavor = None; f.save(dst)
    return dst

def draw_text(canvas, info, text, scale):
    """Draw `text` (Mali; Thai + Latin faces) into canvas where the old words were: same centre, tilt, colour and about the same width/height."""
    from PIL import ImageDraw, ImageFont
    x0, y0, x1, y1 = [v * scale for v in info['box']]; bw, bh = x1 - x0, y1 - y0
    runs = []   # (is_thai, string)
    for ch in text:
        th = ord(ch) >= 0x0E00
        if runs and runs[-1][0] == th: runs[-1][1] += ch
        else: runs.append([th, ch])
    def fonts(size):
        return {True: ImageFont.truetype(mali_ttf(), size, layout_engine=ImageFont.Layout.RAQM), False: ImageFont.truetype(latin_ttf(), size)}
    def measure(size):
        F = fonts(size); w = sum(F[t].getlength(r) for t, r in runs)
        top = min(F[t].getbbox(r)[1] for t, r in runs); bot = max(F[t].getbbox(r)[3] for t, r in runs)
        return F, w, top, bot - top
    _, w100, _, h100 = measure(100)
    size = max(12, int(min(100 * bh / h100, 100 * bw * 1.08 / w100)))   # same height as the old words, never wider than them
    F, total, top, asc = measure(size)
    # the generator's pen is thin and anti-aliased, so it reads lighter than a solid glyph: lighten the sampled ink a little
    col = info['color'] if sum(info['color']) / 3 < 120 else (80, 65, 65)      # a glow round the old words can make the sample beige
    ink = tuple(int(c + (255 - c) * 0.15) for c in col) + (255,)
    layer = Image.new('RGBA', (int(total) + 60, int(asc) + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(layer); x = 30
    for t, r in runs:
        d.text((x, 30 - top), r, font=F[t], fill=ink); x += F[t].getlength(r)
    layer = layer.rotate(-info['angle'], resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(layer, (int((x0 + x1) / 2 - layer.width / 2), int((y0 + y1) / 2 - layer.height / 2)))

def process(piece_rgba, up, outline, box, retext=None):
    info = None
    if retext:
        retext, _, mode = retext.partition('@'); piece_rgba, info = strip_text(piece_rgba, mode=mode or 'soft')
        if info is None: print('   (no text found to replace)')
    bg = Image.new('RGB', piece_rgba.size, 'white'); bg.paste(piece_rgba, mask=piece_rgba.split()[3])
    big = up(bg)
    al = piece_rgba.split()[3].resize(big.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
    al = al.point(lambda v: 0 if v < 60 else (255 if v > 190 else int((v - 60) * 255 / 130)))   # crisp but anti-aliased edge
    rgba = big.convert('RGBA'); rgba.putalpha(al)
    if info:
        m = 40 * up.scale; wide = Image.new('RGBA', (rgba.width + 2 * m, rgba.height + 2 * m), (255, 255, 255, 0)); wide.alpha_composite(rgba, (m, m))
        info = dict(info, box=tuple(v + m / up.scale for v in info['box'])); rgba = wide; draw_text(rgba, info, retext, up.scale)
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
    # fit into box (LINE: max 370x320) leaving a transparent margin (LINE asks for ~10 px), even dimensions
    bw, bh = box; mg = 11
    s = min((bw - 2 * mg) / canvas.width, (bh - 2 * mg) / canvas.height)
    w, h = max(2, int(canvas.width * s)), max(2, int(canvas.height * s))
    art = canvas.resize((w, h), Image.LANCZOS)
    W, H = (w + 2 * mg + 1) // 2 * 2, (h + 2 * mg + 1) // 2 * 2
    out = Image.new('RGBA', (W, H), (255, 255, 255, 0)); out.alpha_composite(art, ((W - w) // 2, (H - h) // 2))
    return out

def contact(files, cols, path):
    ims = [Image.open(f) for f in files]
    cw, ch = 185, 160
    sheet = Image.new('RGB', (cols * cw, ((len(ims) + cols - 1) // cols) * ch), (200, 200, 205))
    for i, im in enumerate(ims):
        t = im.copy(); t.thumbnail((cw - 6, ch - 6))
        sheet.paste(t, ((i % cols) * cw + (cw - t.width) // 2, (i // cols) * ch + (ch - t.height) // 2), t)
    sheet.save(path)

def qa_pages(files, path_prefix, per=10, cols=5):
    """Full-size pages (ten stickers each, white background) for reading text and checking hands one by one on a phone."""
    for k in range(0, len(files), per):
        part = files[k:k + per]; rows = (len(part) + cols - 1) // cols
        cv = Image.new('RGB', (cols * 380, rows * 330), (255, 255, 255))
        for i, f in enumerate(part):
            im = Image.open(f).convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
            cv.paste(bg.convert('RGB'), ((i % cols) * 380 + (380 - im.width) // 2, (i // cols) * 330 + (330 - im.height) // 2))
        cv.save(f'{path_prefix}-{k // per + 1}.png')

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
    ap.add_argument('--retext', help='fix wrong words: "24=เห้ย!;38=เมื่อไหร่จะเสร็จ..." (the old words are removed and the text is typeset in Mali)')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    box = tuple(int(v) for v in a.box.split('x'))
    im = matte(Image.open(a.sheet)); al = np.array(im.split()[3])
    pieces = cell_pieces(al, a.cols, a.rows, grow=a.grow or max(4, im.width // 200))
    up = Up(a.scale, ai=not a.no_ai)
    only = {int(v) for v in a.only.split(',')} if a.only else None
    retext = {int(k): v for k, v in (kv.split('=', 1) for kv in a.retext.split(';'))} if a.retext else {}
    if retext and only is None: only = set(retext)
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
                out = process(Image.fromarray(crop, 'RGBA'), up, a.outline, box, retext.get(n)); out.save(f)
                print(f'{n:02d}: {im.width // a.cols}px cell -> {out.width}x{out.height}', flush=True)
    done = [f for f in files if os.path.exists(f)]
    contact(done, a.cols, os.path.join(a.out, 'contact.png')); qa_pages(done, os.path.join(a.out, 'qa'))
    mf = os.path.join(a.out, f'{a.main:02d}.png')
    if os.path.exists(mf):
        s = Image.open(mf)
        for name, sz in (('main', (240, 240)), ('tab', (96, 74))):
            t = s.copy(); t.thumbnail(sz, Image.LANCZOS); cv = Image.new('RGBA', sz, (0, 0, 0, 0)); cv.alpha_composite(t, ((sz[0] - t.width) // 2, (sz[1] - t.height) // 2)); cv.save(os.path.join(a.out, f'{name}.png'))
    print('done ->', a.out)

if __name__ == '__main__':
    main()
