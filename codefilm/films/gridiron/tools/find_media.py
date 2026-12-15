"""Find real, free-licensed photos/footage for an episode, look at them, pick them into episodes/<ep>/media.json.

  python3 tools/find_media.py search <ep> "<query>" [--src loc,openverse] [--n 16] [--wikimedia]
      -> episodes/<ep>/out/cand/<slug>.json + <slug>.jpg (numbered contact sheet: look at it before picking)
  python3 tools/find_media.py pick <ep> <slug> <n> <asset_id> [--focus 0.5]
      -> appends the candidate to media.json (url, licence, author, source); tools/media.py --fetch downloads it
  python3 tools/find_media.py video <ep> <asset_id> <mp4-url> --source <page-url> --author "<who>" [--licence "Public domain"] [--in 0 --dur 12]
      -> a public-domain clip you found yourself (DVIDS: the page HTML has the CDN .mp4 link; NASA; National Archives)

Sources (Openverse anonymous allows only a few searches a day from this IP, so it is last):
  commons    Wikimedia Commons: the most modern NFL photos (games, stadiums, players; e.g. 2026 Madrid game, CC0, 8160 px).
             The environment holds a Wikimedia token for commons.wikimedia.org (the proxy adds it; nothing in files). Picks
             download from thumb.wikimedia.org at a standard width (3840 px max); upload.wikimedia.org is 429 without a token.
             Licences: CC BY / BY-SA / CC0 / public domain only (never NC or ND).
  loc        Library of Congress photos. Only items with access_restricted=false and a rights advisory that says
             "No known restrictions" / "No known copyright". Picks download the TIFF scan master (often 5000-8000 px):
             sharp even when the vertical frame zooms into one face. Scan borders are trimmed (trim, default 3%).
             Mostly history (1900s-1960s football, stadium architecture by Carol Highsmith).
  openverse  Openverse (CC BY, CC BY-SA, CC0, PDM only; never NC or ND). Flickr items are 1024 px (fine for a
             2-3 s Ken Burns shot, soft when zoomed). Wikimedia-hosted items are skipped unless --wikimedia (that host
             rate-limits this machine's IP without a token; see gridiron/README.md).
Licences that need credit (CC BY, BY-SA) go into credits.txt and the description; build.sh/qa.py check that.
"""
import json, sys, re, time, pathlib, urllib.request, urllib.parse, io, http.cookiejar, html
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {'User-Agent': 'codefilm-shorts/1.0 (educational short videos; low volume)'}
OK_ADV = ('No known restrictions', 'No known copyright')
OK_CC = {'by', 'by-sa', 'cc0', 'pdm'}
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
WM_STEPS = (3840, 1920, 1280, 960)  # Wikimedia's standard thumbnail widths (other widths get 429)


def lic_ok(l):
    l = (l or '').strip()
    return l.startswith(('CC BY', 'CC0', 'Public domain', 'PD', 'No known')) and not re.search(r'\bN[CD]\b|NC-|ND-|-NC|-ND', l)


def wm_thumb(orig, w):
    """upload.wikimedia.org original -> thumb.wikimedia.org at the largest standard width <= w (the original if it is smaller)."""
    path = urllib.parse.urlparse(orig).path  # /wikipedia/commons/e/e7/Name.jpg
    step = next((x for x in WM_STEPS if x <= (w or 0)), None)
    if not step: return 'https://upload.wikimedia.org' + path
    name = path.rsplit('/', 1)[1]
    return f"https://thumb.wikimedia.org{path.replace('/commons/', '/commons/thumb/', 1)}/{step}px-{name}" + ('.jpg' if name.lower().endswith(('.tif', '.tiff')) else '')


def get(url, tries=4, binary=False, timeout=60):
    for i in range(tries):
        try:
            with OPENER.open(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                b = r.read()
            return b if binary else json.loads(b)
        except Exception as e:
            last = e; code = getattr(e, 'code', 0)
            if code in (401, 403, 404): break
            wait = 3 * (i + 1)
            if code == 429:  # Openverse anonymous: a few searches a minute, ~100 a day; honour Retry-After
                try: wait = max(wait, min(90, int(e.headers.get('Retry-After') or 0)))
                except Exception: wait = max(wait, 30)
            time.sleep(wait)
    raise RuntimeError(f'{url}: {getattr(last, "code", last)}')


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40]


def search_loc(q, n):
    d = get(f'https://www.loc.gov/photos/?q={urllib.parse.quote(q)}&fo=json&c=100&fa=online-format:image')
    out = []
    for r in d.get('results', []):
        it = r.get('item', {}); adv = it.get('rights_advisory') or ''
        adv = adv[0] if isinstance(adv, list) else adv
        if r.get('access_restricted') or not adv.startswith(OK_ADV): continue
        imgs = [u for u in r.get('image_url', []) if u.split('#')[0].endswith('.jpg')]
        if not imgs: continue
        prev = imgs[-1].split('#')[0]
        res = (r.get('resources') or [{}])[0].get('url') or r['id']
        who = it.get('contributors') or [c.get('title', '') for c in it.get('creators') or [] if isinstance(c, dict)] or ['Library of Congress']
        out.append({'provider': 'loc', 'title': r.get('title', '')[:90], 'date': r.get('date', ''),
                    'author': re.sub(r',? *(photographer|artist|creator)?[.,]*$', '', str(who[0])) or 'Library of Congress',
                    'licence': 'No known restrictions (Library of Congress)', 'source': r.get('url') or r['id'],
                    'resource': res, 'preview': prev, 'w': None, 'h': None,
                    'desc': ' '.join(r.get('description') or [])[:400], 'tags': (r.get('subject') or [])[:30]})
        if len(out) >= n: break
    return out


def search_commons(q, n):
    """Wikimedia Commons (the environment's network secret logs the requests in: per-user limits instead of the shared IP's)."""
    d = get('https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6'
            f'&gsrsearch={urllib.parse.quote(q + " filetype:bitmap")}&gsrlimit={min(50, n * 3)}'
            '&prop=imageinfo&iiprop=url|size|extmetadata&iiurlwidth=500')
    pages = sorted(d.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
    out = []
    for p in pages:
        i = (p.get('imageinfo') or [{}])[0]; m = i.get('extmetadata', {})
        lic = m.get('LicenseShortName', {}).get('value', '')
        if not lic_ok(lic) or (i.get('width') or 0) < 900: continue
        who = html.unescape(re.sub(r'<[^>]+>', '', m.get('Artist', {}).get('value', ''))).strip() or 'unknown'
        desc = html.unescape(re.sub(r'<[^>]+>', ' ', m.get('ImageDescription', {}).get('value', ''))).strip()
        tags = [t for t in m.get('Categories', {}).get('value', '').split('|') if t]
        out.append({'provider': 'commons', 'title': p['title'][5:95], 'date': m.get('DateTimeOriginal', {}).get('value', '')[:10],
                    'author': who[:80], 'licence': lic, 'source': i.get('descriptionurl'), 'orig': i['url'].split('?')[0],
                    'desc': re.sub(r'\s+', ' ', desc)[:400], 'tags': tags[:30],
                    'preview': i.get('thumburl') or i['url'], 'w': i.get('width'), 'h': i.get('height')})
        if len(out) >= n: break
    return out


def search_openverse(q, n, wikimedia=False):
    d = get(f'https://api.openverse.org/v1/images/?q={urllib.parse.quote(q)}&license={",".join(sorted(OK_CC))}&page_size={min(20, n * 2)}&mature=false')
    out = []
    for r in d.get('results', []):
        if r.get('license') not in OK_CC: continue
        if 'wikimedia.org' in (r.get('url') or '') and not wikimedia: continue
        lic = 'Public domain' if r['license'] == 'pdm' else ('CC0' if r['license'] == 'cc0' else f"CC {r['license'].upper()} {r.get('license_version') or ''}".strip())
        out.append({'provider': r.get('source') or r.get('provider'), 'title': (r.get('title') or '')[:90], 'date': '',
                    'author': r.get('creator') or 'unknown', 'licence': lic, 'source': r.get('foreign_landing_url'),
                    'desc': '', 'tags': [t.get('name', '') for t in (r.get('tags') or [])][:30],
                    'url': r['url'], 'preview': r.get('thumbnail') or r['url'], 'w': r.get('width'), 'h': r.get('height')})
        if len(out) >= n: break
    return out


def loc_master(c):
    """Largest file of a LoC resource: IIIF capped at 4000 px when the service has one, else the biggest JPEG/TIFF."""
    d = get(c['resource'].rstrip('/') + '/?fo=json')
    files = [f for f in d.get('page', []) if f.get('mimetype') in ('image/jpeg', 'image/tiff')]
    for f in d.get('resources', [{}])[0].get('files', []) or []:
        files += [x for x in (f if isinstance(f, list) else [f]) if x.get('mimetype') in ('image/jpeg', 'image/tiff')]
    # the TIFF scan master (often 5000-8000 px, 50-250 MB, ~40 s): the best quality there is. (LoC's IIIF render of the
    # master came back black in testing, so the TIFF itself is downloaded and tools/media.py makes the JPEG.)
    tifs = [f for f in files if f['mimetype'] == 'image/tiff' and (f.get('size') or 0) < 400e6]
    if tifs: return max(tifs, key=lambda f: f.get('size') or 0)['url'], max(tifs, key=lambda f: f.get('size') or 0)
    files = [f for f in files if f['mimetype'] == 'image/jpeg' or (f.get('size') or 0) < 150e6]
    if not files: return c['preview'], None
    best = max(files, key=lambda f: (f.get('width') or 0, f.get('size') or 0))
    return best['url'], best


def sheet(cands, path):
    tw, th, cols = 360, 270, 4
    rows = (len(cands) + cols - 1) // cols
    S = Image.new('RGB', (cols * tw, rows * (th + 46)), (20, 20, 20)); D = ImageDraw.Draw(S)
    try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    except Exception: F = ImageFont.load_default()
    for i, c in enumerate(cands):
        x, y = (i % cols) * tw, (i // cols) * (th + 46)
        try:
            im = Image.open(io.BytesIO(get(c['preview'], binary=True, tries=2))).convert('RGB'); im.thumbnail((tw, th))
            S.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
        except Exception: D.text((x + 10, y + 120), 'no preview', fill=(200, 80, 80), font=F)
        D.rectangle([x, y, x + 34, y + 26], fill=(255, 212, 0)); D.text((x + 6, y + 3), str(i), fill=(0, 0, 0), font=F)
        size = f"{c['w']}x{c['h']}" if c.get('w') else 'master'
        D.text((x + 4, y + th + 2), f"{c['provider']} {size} {c['licence'][:18]}", fill=(255, 212, 0), font=F)
        D.text((x + 4, y + th + 23), c['title'][:34], fill=(230, 230, 230), font=F)
    if cands: S.save(path, quality=88)


def main():
    cmd, ep = sys.argv[1], sys.argv[2]
    E = ROOT / 'episodes' / ep; CD = E / 'out' / 'cand'; CD.mkdir(parents=True, exist_ok=True)
    if cmd == 'search':
        q = sys.argv[3]; n = int(arg('--n', 16)); src = arg('--src', 'commons,loc,openverse').split(',')
        cands = []
        for s in src:
            try: cands += {'loc': lambda: search_loc(q, n), 'commons': lambda: search_commons(q, n)}.get(s, lambda: search_openverse(q, n, '--wikimedia' in sys.argv))()
            except Exception as e: print(f'{s}: {e}')
        slug = slugify(q); json.dump(cands, open(CD / f'{slug}.json', 'w'), indent=1)
        sheet(cands, CD / f'{slug}.jpg')
        for i, c in enumerate(cands):
            print(i, c['provider'], c['licence'], c.get('date', ''), '|', c['title'], '|', c['source'])
            if c.get('desc'): print('    desc:', c['desc'][:160])
            if c.get('tags'): print('    tags:', ', '.join(c['tags'][:8])[:160])
        print(f'contact sheet: {CD / (slug + ".jpg")}  (look at it, then: pick {ep} {slug} <n> <asset_id>)')
        return
    MF = E / 'media.json'; M = json.load(open(MF)) if MF.exists() else {'items': []}
    if cmd == 'pick':
        slug, i, aid = sys.argv[3], int(sys.argv[4]), sys.argv[5]
        c = json.load(open(CD / f'{slug}.json'))[i]
        url = c.get('url')
        if c['provider'] == 'loc':
            url, f = loc_master(c); print('master:', url, f and f.get('size'))
        if c['provider'] == 'commons':
            url = wm_thumb(c['orig'], c['w']); print('commons:', url)
        ext = pathlib.Path(urllib.parse.urlparse(url).path).suffix.lower() or '.jpg'
        item = {'id': aid, 'kind': 'photo', 'file': f'{aid}{ext}', 'url': url, 'licence': c['licence'], 'author': c['author'],
                'source': c['source'], 'title': c['title'], 'provider': c['provider'], 'date': c.get('date', ''),
                'desc': c.get('desc', ''), 'tags': c.get('tags', []), 'focus_x': float(arg('--focus', 0.5)),
                'trim': float(arg('--trim', 0.03 if c['provider'] == 'loc' else 0))}
    elif cmd == 'video':
        aid, url = sys.argv[3], sys.argv[4]
        item = {'id': aid, 'kind': 'video', 'file': f'{aid}.mp4', 'url': url, 'licence': arg('--licence', 'Public domain'),
                'author': arg('--author', 'U.S. Department of Defense (DVIDS)'), 'source': arg('--source', url),
                'in': float(arg('--in', 0)), 'dur': float(arg('--dur', 12)), 'focus_x': float(arg('--focus', 0.5))}
    else: sys.exit(__doc__)
    M['items'] = [x for x in M['items'] if x['id'] != item['id']] + [item]
    json.dump(M, open(MF, 'w'), indent=1); print('media.json <-', json.dumps(item))


if __name__ == '__main__':
    main()
