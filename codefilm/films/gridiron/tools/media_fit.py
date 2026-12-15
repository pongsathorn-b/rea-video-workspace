"""Does every real photo/clip fit what the narration says while it is on screen?   python3 tools/media_fit.py <ep>

1. Automatic checks (hard = the upload is blocked by qa.py):
   - every photo/footage shot says what it shows: scene "shows": "Patrick Mahomes under center, Chiefs vs Commanders 2021";
   - a person named in the narration during the shot (script.json "people": every real person the episode names) must be
     in the photo's own record (title, description, categories): never put a name over someone else's face;
   - a year said during the shot must match the photo's year (within 3), or the scene carries an on-screen "label" saying
     what the picture really is ("THE SAME STADIUM, 2024"); era words (1920s) count too;
   - soft: an NFL team in the photo's record that the episode never mentions (script.json "teams"); a photo with no record.
2. out/fit_sheet.jpg: for each real-media shot, the rendered frames at its start, middle and end (what the viewer sees after
   the crop and zoom) next to the narration, "shows" and the photo's record. Read it.
3. Write episodes/<ep>/media_review.json (skeleton printed below, with the hash of the current shots and media) answering
   per shot: is it the right person / team / era / thing, is the subject inside the frame the whole shot, does nothing in it
   contradict the line, would a fan say "that's not him"? ok:false -> change the shot (another photo, a label, or a drawn scene).
   qa.py fails when the review is missing, stale (hash changed) or has an ok:false.
"""
import json, re, sys, hashlib, pathlib, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent.parent; CF = HERE.parents[1]
REAL = ('photo', 'footage')
TEAMS = ('Cardinals Falcons Ravens Bills Panthers Bears Bengals Browns Cowboys Broncos Lions Packers Texans Colts Jaguars Chiefs Raiders '
         'Chargers Rams Dolphins Vikings Patriots Saints Giants Jets Eagles Steelers 49ers Seahawks Buccaneers Titans Commanders Redskins Oilers').split()


def load(ep):
    E = HERE / 'episodes' / ep
    S = json.load(open(E / 'script.json')); TL = json.load(open(E / 'timeline.json'))
    M = json.load(open(E / 'media.json')) if (E / 'media.json').exists() else {'items': []}
    return E, S, TL, {it['id']: it for it in M['items']}


def shots(S, TL, media):
    out = []
    for i, sh in enumerate(TL['shots']):
        sc = sh['scene']
        if sc.get('type') not in REAL or sc.get('asset') not in media: continue
        words = ' '.join(c['text'] for c in TL['captions'] if sh['start'] - 0.05 <= c['start'] < sh['end'] - 0.05)
        out.append({'key': f"{i}:{sh['line']}", 'shot': sh, 'scene': sc, 'said': words, 'item': media[sc['asset']]})
    return out


def record(it):
    return ' '.join([it.get('title', ''), it.get('desc', ''), ' '.join(it.get('tags', [])), it.get('file', '')]).lower()


def photo_year(it):
    for t in (it.get('date', ''), it.get('title', ''), it.get('desc', ''), ' '.join(it.get('tags', []))):
        m = re.search(r'\b(18[5-9]\d|19\d\d|20[0-3]\d)\b', t or '')
        if m: return int(m.group(1))
    return None


def checks(S, x):
    hard, soft, sc, it, said = [], [], x['scene'], x['item'], x['said']
    rec = record(it)
    if not sc.get('shows'): hard.append('scene has no "shows" (say what the picture shows)')
    for p in S.get('people', []):
        sur = p.split()[-1].lower()
        if re.search(rf"\b{re.escape(sur)}('s)?\b", said.lower()) and sur not in rec:
            hard.append(f'narration names {p} but the photo record does not: is it really {p}?')
    py = photo_year(it)
    said_years = [int(y) for y in re.findall(r'\b(18[5-9]\d|19\d\d|20[0-3]\d)\b', said)]
    said_years += [int(d) + 5 for d in re.findall(r'\b(1[89]\d0|20[0-2]0)s\b', said)]
    for y in said_years:
        if py is None: soft.append(f'narration says {y}; the photo has no date to compare')
        elif abs(py - y) > 3 and not sc.get('label'): hard.append(f'narration says {y}, photo is from {py}: add an on-screen label saying what it is, or use another photo')
    if not rec.strip() or rec.strip() == it.get('file', '').lower(): soft.append('photo has no description/categories: check by eye only')
    named = {t for t in TEAMS if re.search(rf'\b{t.lower()}\b', rec)}
    ep_teams = {t.lower() for t in S.get('teams', [])}
    other = [t for t in named if t.lower() not in ep_teams]
    if other: soft.append(f"photo record mentions {', '.join(sorted(other))}, not in this episode's teams (opponent? wrong game?)")
    return hard, soft


def digest(xs):
    blob = json.dumps([[x['key'], x['scene'], x['said'], x['item'].get('url'), x['item'].get('file')] for x in xs], sort_keys=True)
    return hashlib.sha1(blob.encode()).hexdigest()[:12]


def review_state(ep):
    """-> (hard failures list) used by qa.py"""
    E, S, TL, media = load(ep); xs = shots(S, TL, media); bad = []
    for x in xs:
        bad += [f"{x['key']}: {h}" for h in checks(S, x)[0]]
    if not xs: return bad
    R = E / 'media_review.json'
    if not R.exists(): return bad + ['no media_review.json (run tools/media_fit.py, read out/fit_sheet.jpg, write the review)']
    r = json.load(open(R))
    if r.get('hash') != digest(xs): bad.append('media_review.json is stale (shots or media changed): look again and update it')
    for x in xs:
        v = r.get('shots', {}).get(x['key'])
        if not v: bad.append(f"media_review.json has no verdict for shot {x['key']}")
        elif not v.get('ok'): bad.append(f"shot {x['key']} reviewed as NOT ok: {v.get('why', '')}")
    return bad


def sheet(ep, E, xs):
    ts = []
    for x in xs:
        a, b = x['shot']['start'], x['shot']['end']
        ts += [round(a + 0.12, 2), round((a + b) / 2, 2), round(b - 0.12, 2)]
    subprocess.run(['node', 'engine/render.mjs', 'films/gridiron', '--query', f'ep={ep}', '--prefix', f'{ep}-fit', '--stills', ','.join(map(str, ts))],
                   cwd=CF, check=True, capture_output=True)
    try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    except Exception: F = FB = ImageFont.load_default()
    tw, th, txw = 225, 400, 760
    pages = [xs[i:i + 4] for i in range(0, len(xs), 4)]; files = []
    for pi, page in enumerate(pages):
        img = Image.new('RGB', (3 * tw + txw, len(page) * (th + 10)), (18, 18, 18)); D = ImageDraw.Draw(img)
        for r, x in enumerate(page):
            y = r * (th + 10); a, b = x['shot']['start'], x['shot']['end']
            for k, t in enumerate([round(a + 0.12, 2), round((a + b) / 2, 2), round(b - 0.12, 2)]):
                p = HERE / 'out' / f'{ep}-fit_{t}.png'
                if p.exists(): img.paste(Image.open(p).convert('RGB').resize((tw, th)), (k * tw, y))
            hard, soft = checks(json.load(open(E / 'script.json')), x); it = x['item']
            lines = [('SHOT ' + x['key'], FB, (255, 212, 0)), ('says: ' + x['said'], F, (255, 255, 255)),
                     ('shows: ' + (x['scene'].get('shows') or '-'), F, (140, 220, 255)),
                     ('photo: ' + it.get('title', ''), F, (220, 220, 220)), ('date: ' + str(it.get('date') or photo_year(it) or '?') + '   ' + it.get('licence', ''), F, (220, 220, 220)),
                     ('desc: ' + (it.get('desc') or '-'), F, (180, 180, 180)), ('tags: ' + ', '.join(it.get('tags', [])[:10]), F, (150, 150, 150))]
            lines += [('FAIL ' + h, FB, (255, 90, 90)) for h in hard] + [('warn ' + w, F, (255, 170, 60)) for w in soft]
            ty = y + 6
            for text, font, col in lines:
                for chunk in re.findall(r'.{1,54}(?:\s|$)', text)[:4] or ['']:
                    if ty > y + th - 20: break
                    D.text((3 * tw + 12, ty), chunk.strip(), fill=col, font=font); ty += 25
        f = E / 'out' / (f'fit_sheet.jpg' if pi == 0 else f'fit_sheet_{pi + 1}.jpg'); img.save(f, quality=88); files.append(f)
    for p in (HERE / 'out').glob(f'{ep}-fit_*.png'): p.unlink()
    return files


def main():
    ep = sys.argv[1]; E, S, TL, media = load(ep); xs = shots(S, TL, media)
    if not xs: print('no real-media shots'); return
    nhard = 0
    for x in xs:
        hard, soft = checks(S, x); nhard += len(hard)
        print(f"{x['key']:>10}  {x['scene']['asset']:<12} says: {x['said']}")
        for h in hard: print('            FAIL', h)
        for w in soft: print('            warn', w)
    files = sheet(ep, E, xs)
    print('fit sheet:', *files)
    sk = {'hash': digest(xs), 'shots': {x['key']: {'ok': None, 'why': 'right person/team/era/thing? subject in frame start-middle-end? nothing contradicts the line?'} for x in xs}}
    print('media_review.json skeleton (fill ok true/false + why after reading the sheet):\n' + json.dumps(sk, indent=1))
    sys.exit(1 if nhard else 0)


if __name__ == '__main__':
    main()
