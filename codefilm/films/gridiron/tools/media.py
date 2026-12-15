"""episodes/<ep>/media.json + out/raw/<file> -> assets/<id>/ frames (video) or p.jpg (photo) + blurred backgrounds + assets/assets.json,
and the credit lines -> credits.txt.  Usage: python3 tools/media.py <ep>  (fetch first: python3 tools/media.py <ep> --fetch).
Only free-licensed media (CC BY / CC BY-SA / CC0 / public domain / LoC 'no known restrictions'; find them with tools/find_media.py). Every item records author, licence, source."""
import json, os, sys, time, pathlib, subprocess, shutil, urllib.request, urllib.parse, hashlib
EP = pathlib.Path(__file__).resolve().parent.parent / 'episodes' / sys.argv[1]; RAW = EP / 'out' / 'raw'; OUT = EP / 'assets'
MF = EP / 'media.json'
M = json.load(open(MF)) if MF.exists() else {'items': []}
OK_LIC = ('CC BY', 'CC0', 'Public domain', 'PD', 'No known copyright', 'No known restrictions')
UA = {'User-Agent': 'codefilm-shorts/1.0 (educational short videos; low volume)'}
def hdrs(u):  # + Wikimedia token from the env in GitHub Actions (WIKIMEDIA_TOKEN secret); the Claude proxy adds its own
    h = dict(UA); tok = os.environ.get('WIKIMEDIA_TOKEN', '').strip()
    if tok and (urllib.parse.urlparse(u).hostname or '').endswith('wikimedia.org'): h['Authorization'] = 'Bearer ' + tok
    return h
def commons_url(name, width=None):
    n = name.replace(' ', '_'); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    if width: return f'https://thumb.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{width}px-{q}' + ('.jpg' if n.lower().endswith(('.webm', '.ogv', '.tif', '.tiff')) else '')
    return f'https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}'
if '--fetch' in sys.argv:
    RAW.mkdir(parents=True, exist_ok=True)
    for it in M['items']:
        lic = it.get('licence', ''); assert lic.startswith(OK_LIC) and not any(x in lic for x in ('NC', 'ND')), f"{it['id']}: licence not allowed: {lic}"
        dst = RAW / it['file']
        if dst.exists(): continue
        if it.get('range'):  # a byte slice of a long film (Internet Archive MPEG2), via curl (ffmpeg cannot use the proxy)
            a, b = it['range']; subprocess.run(['curl', '-sfL', '--retry', '3', '-r', f'{a}-{b}', '-o', str(dst), it['url']], check=True, timeout=600)
            print('fetched', it['id'], f'{(b - a) / 1e6:.1f} MB slice'); continue
        urls = [it['url']] if it.get('url') else []
        if it['kind'] == 'video':
            q = urllib.parse.quote(it['file'].replace(' ', '_')); n = it['file'].replace(' ', '_'); h = hashlib.md5(n.encode()).hexdigest()
            urls += [f'https://upload.wikimedia.org/wikipedia/commons/transcoded/{h[0]}/{h[:2]}/{q}/{q}.{r}.vp9.webm' for r in ('720p', '480p')] + [commons_url(it['file'])]
        else: urls += [commons_url(it['file'], 1280), commons_url(it['file'])]
        for u in urls:
            for tries in range(3):
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, headers=hdrs(u)), timeout=300) as r: dst.write_bytes(r.read())
                    print('fetched', it['id'], u); break
                except Exception as e:
                    print('  ', getattr(e, 'code', e), u); time.sleep(8 * (tries + 1))
                    if getattr(e, 'code', 0) == 404: break
            if dst.exists(): break
        time.sleep(3)
shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True); avail = {}
for it in M['items']:
    src = RAW / it['file']
    if not src.exists(): print('missing (scene falls back to drawn art):', it['id']); continue
    d = OUT / it['id']; d.mkdir()
    blur = 'scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=12:2,eq=brightness=-0.12'
    if it['kind'] == 'video':
        cut = ['-ss', str(it.get('in', 0)), '-t', str(it.get('dur', 12))]
        subprocess.run(['ffmpeg', '-v', 'fatal', *cut, '-i', str(src), '-vf', 'fps=30,scale=trunc(iw*sar/2)*2:ih,setsar=1,scale=-2:1120:flags=lanczos,unsharp=5:5:0.5', '-q:v', '3', str(d / 'f%04d.jpg')], check=True)
        subprocess.run(['ffmpeg', '-v', 'fatal', *cut, '-i', str(src), '-vf', 'fps=30,' + blur, '-q:v', '5', str(d / 'b%04d.jpg')], check=True)
        n = len(list(d.glob('f*.jpg'))); probe = d / 'f0001.jpg'
    else:
        tr = it.get('trim', 0); crop = f'crop=iw*{1 - 2 * tr}:ih*{1 - 2 * tr},' if tr else ''  # scan borders off
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-vf', crop + r'scale=-2:min(2400\,ih):flags=lanczos,format=yuvj444p', '-q:v', '2', str(d / 'p.jpg')], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-vf', crop + blur, '-q:v', '5', str(d / 'b.jpg')], check=True)
        n = 1; probe = d / 'p.jpg'
    w, h = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(probe)]).decode().split(','))
    avail[it['id']] = {'kind': it['kind'], 'frames': n, 'w': w, 'h': h, 'focus_x': it.get('focus_x', 0.5), 'focus_y': it.get('focus_y', 0.5)}
    print('ok', it['id'], avail[it['id']])
json.dump(avail, open(OUT / 'assets.json', 'w'), indent=1)
used = [it for it in M['items'] if it['id'] in avail]
(EP / 'credits.txt').write_text(('Footage/photos:\n' + ''.join(f"- {it['author']}, {it['licence']}: {it['source']}\n" for it in used)) if used else '')
