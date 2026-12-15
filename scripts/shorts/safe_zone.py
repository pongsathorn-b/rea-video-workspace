"""Overlay a YouTube Shorts UI mock (1080x1920) on frames to check what the app covers.
  python3 scripts/shorts/safe_zone.py out.jpg frame1.png frame2.png ...
Zones (approximate, phone app, 2026): top bar 0-150; right action rail x>=930 for y 760-1640 (like, dislike, comments, share, remix)
+ sound disc; bottom info 1440-1920 (channel, subscribe, title, sound line, progress bar). Keep text inside SAFE = (60, 170, 900, 1420)."""
import sys
from PIL import Image, ImageDraw
SAFE = (60, 170, 900, 1420)
def overlay(im):
    im = im.convert('RGB').resize((1080, 1920)); d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle((0, 0, 1080, 150), fill=(255, 0, 0, 70))
    d.rectangle((930, 760, 1080, 1640), fill=(255, 0, 0, 70))
    for i, y in enumerate([820, 960, 1100, 1240, 1380, 1530]):
        d.ellipse((960, y, 1050, y + 90), outline=(255, 255, 255, 230), width=6)
    d.rectangle((0, 1440, 1080, 1920), fill=(255, 0, 0, 70))
    d.ellipse((40, 1540, 120, 1620), fill=(255, 255, 255, 200)); d.rectangle((140, 1560, 460, 1600), fill=(255, 255, 255, 200))
    d.rounded_rectangle((480, 1550, 680, 1610), 30, fill=(255, 255, 255, 230))
    d.rectangle((40, 1650, 860, 1690), fill=(255, 255, 255, 170)); d.rectangle((40, 1720, 600, 1750), fill=(255, 255, 255, 140))
    d.rectangle((0, 1900, 1080, 1908), fill=(255, 255, 255, 220))
    d.rectangle(SAFE, outline=(0, 255, 120, 255), width=5)
    return im
out, *frames = sys.argv[1:]
ims = [overlay(Image.open(f)).resize((360, 640)) for f in frames]
sheet = Image.new('RGB', (360 * len(ims), 640))
for i, im in enumerate(ims): sheet.paste(im, (360 * i, 0))
sheet.save(out, quality=88); print(out)
