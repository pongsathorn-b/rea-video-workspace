#!/usr/bin/env python3
"""Thumbnail (cover): BEFORE / AFTER split by a knife slash, the object's name, the cut count, the cube count.

  python3 scripts/daily/thumb.py <whole.png> <cubes.png> <metadata.json> <info.json> <out thumb.jpg>

whole.png: the object untouched (a clean still near t=0); cubes.png: the first round's chunky cubes on the board
(a clean still just before round 1 ends). Both 1080x1920 from the film with &clean=1.
Output 1080x1920 JPEG under 2 MB (YouTube's limit). Big, bright, three short lines: readable at feed size, all inside the 4:5 middle band.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT = os.path.join(os.path.dirname(__file__), '..', '..', 'codefilm', 'fonts', 'Kanit-SemiBold.ttf')
W, H = 1080, 1920
YELLOW, WHITE, BLACK = (255, 214, 0), (255, 255, 255), (0, 0, 0)
# every word stays inside the middle 4:5 band: the channel's Shorts grid (about 3:5) and other surfaces crop the
# top and bottom of a 9:16 cover
SAFE0, SAFE1 = (H - W * 5 // 4) // 2, (H + W * 5 // 4) // 2      # 285 .. 1635


def font_fit(draw, text, max_w, size):
    while size > 40:
        f = ImageFont.truetype(FONT, size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 6
    return ImageFont.truetype(FONT, size)


def zoom(im, k, cx=0.5, cy=0.5):
    """Crop a 1/k window around (cx, cy) and scale back to full size."""
    w, h = im.size
    cw, ch = w / k, h / k
    x0 = min(max(0, cx * w - cw / 2), w - cw)
    y0 = min(max(0, cy * h - ch / 2), h - ch)
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.LANCZOS)


def pop(im):
    im = ImageEnhance.Color(im).enhance(1.3)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    return ImageEnhance.Brightness(im).enhance(1.05)


def text_layer(text, f, fill, stroke, angle=0, pad=60):
    """Text with a thick outline and a soft drop shadow, on its own transparent layer (can be rotated)."""
    d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    l, t, r, b = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    lay = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad - l + 8, pad - t + 12), text, font=f, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(lay).text((pad - l, pad - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=BLACK)
    return lay.rotate(angle, resample=Image.BICUBIC, expand=True) if angle else lay


def paste_center(im, lay, cx, cy):
    im.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def main(whole, cubes, md_path, info_path, out):
    md, info = json.load(open(md_path)), json.load(open(info_path))
    cuts = sum(r['cuts'] for r in info['rounds'])
    name = info['name'].upper()
    top = pop(zoom(Image.open(whole).convert('RGB'), 1.2, 0.5, 0.625))
    bot = pop(zoom(Image.open(cubes).convert('RGB'), 1.2, 0.5, 0.42))

    # diagonal slash: before above, after below
    y1, y2 = 1100, 920        # the line runs from (0, y1) to (W, y2)
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).polygon([(0, y1), (W, y2), (W, H), (0, H)], fill=255)
    im = Image.composite(bot, top, mask).convert('RGBA')
    # darken behind the text at the very top and bottom
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(H):
        a = max(0, 1 - y / 640) ** 1.4 * 170 + max(0, (y - 1300) / 620) ** 1.4 * 200
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, int(min(255, a))))
    im.alpha_composite(shade)
    # the slash itself: a white blade line with a glow
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).line([(0, y1), (W, y2)], fill=(255, 255, 255, 255), width=26)
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(im).line([(0, y1), (W, y2)], fill=WHITE, width=10)

    d = ImageDraw.Draw(im)
    paste_center(im, text_layer(name, font_fit(d, name, W - 120, 240), WHITE, 12), W / 2, SAFE0 + 115)
    badge = (md.get('thumbnail_text') or {}).get('badge') or ''
    if badge:
        # bold diagonal pill badge for viral story modes (REAL OR CAKE?! / 0 CUTS?! / VIEWER PICK)
        bf = font_fit(d, badge, W - 260, 82)
        bl, bt, br, bb = d.textbbox((0, 0), badge, font=bf)
        bw, bh = br - bl + 64, bb - bt + 34
        pill = Image.new('RGBA', (bw + 40, bh + 40), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        bg = (224, 42, 48, 245) if '0 CUTS' in badge or 'CAKE' in badge else (28, 126, 214, 245)
        pd.rounded_rectangle([20, 20, 20 + bw, 20 + bh], radius=24, fill=bg, outline=WHITE, width=7)
        pd.text((20 + 32 - bl, 20 + 17 - bt), badge, font=bf, fill=YELLOW if 'CAKE' in badge else WHITE, stroke_width=4, stroke_fill=BLACK)
        pill = pill.rotate(-5, resample=Image.BICUBIC, expand=True)
        paste_center(im, pill, W / 2, SAFE0 + 275)
    band = f'{cuts:,} CUTS' if md.get('mode') != 'unbreakable' else '0 CUTS -> PLASMA!'
    ang = 9.5      # matches the slash
    paste_center(im, text_layer(band, font_fit(d, band, W - 160, 185), YELLOW, 12, ang), W / 2, (y1 + y2) / 2)
    tag = md['thumbnail_text']['bottom']          # e.g. 244 MILLION CUBES
    paste_center(im, text_layer(tag, font_fit(d, tag, W - 110, 120), WHITE, 9), W / 2, SAFE1 - 95)

    im = im.convert('RGB')
    q = 92
    while True:
        im.save(out, quality=q, optimize=True)
        if os.path.getsize(out) < 1.9e6 or q < 60:
            break
        q -= 6
    print(out, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    main(*sys.argv[1:6])
