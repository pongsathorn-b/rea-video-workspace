#!/usr/bin/env python3
"""Thumbnail: the object cut open (a still of the film with &xsec&clean) + two lines of big text.

  python3 scripts/daily/thumb.py <cutaway.png> <metadata.json> <out thumb.jpg>
Output 1080x1920 JPEG under 2 MB (YouTube's limit).
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = os.path.join(os.path.dirname(__file__), '..', '..', 'codefilm', 'fonts', 'Kanit-SemiBold.ttf')


def fit_font(draw, text, max_w, size):
    while size > 40:
        f = ImageFont.truetype(FONT, size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 6
    return ImageFont.truetype(FONT, size)


def main(src, md_path, out):
    md = json.load(open(md_path))
    im = Image.open(src).convert('RGB')
    W, H = im.size
    # darken top and bottom so the text reads on any object
    shade = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(shade)
    for y in range(H):
        a = max(0, 1 - y / (H * 0.3)) ** 1.5 * 170 + max(0, (y - H * 0.72) / (H * 0.28)) ** 1.5 * 190
        d.line([(0, y), (W, y)], fill=int(min(255, a)))
    im = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), im, shade)
    draw = ImageDraw.Draw(im)
    for text, y, size, color in [(md['thumbnail_text']['top'], 170, 150, (255, 255, 255)), (md['thumbnail_text']['bottom'], 1600, 120, (242, 163, 58))]:
        f = fit_font(draw, text, W - 100, size)
        w = draw.textlength(text, font=f)
        x = (W - w) / 2
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).text((x, y), text, font=f, fill=(0, 0, 0, 230), stroke_width=14, stroke_fill=(0, 0, 0, 230))
        im.paste(glow.filter(ImageFilter.GaussianBlur(8)), (0, 0), glow.filter(ImageFilter.GaussianBlur(8)))
        draw.text((x, y), text, font=f, fill=color, stroke_width=6, stroke_fill=(0, 0, 0))
    q = 92
    while True:
        im.save(out, quality=q, optimize=True)
        if os.path.getsize(out) < 1.9e6 or q < 60:
            break
        q -= 6
    print(out, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    main(*sys.argv[1:4])
