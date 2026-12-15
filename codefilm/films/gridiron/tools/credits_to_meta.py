"""Make sure every credit line of credits.txt (written by tools/media.py) is in meta.json's description, before the hashtags.
Usage: python3 tools/credits_to_meta.py <ep>   (build.sh runs it after the media step; idempotent).
The "Photos/footage: ..." paragraph is rebuilt on every run, so a photo dropped from the episode loses its credit too."""
import json, sys, pathlib
EP = pathlib.Path(__file__).resolve().parent.parent / 'episodes' / sys.argv[1]
cr, mf = EP / 'credits.txt', EP / 'meta.json'
if not mf.exists(): sys.exit(0)
lines = [l for l in cr.read_text().splitlines()[1:] if l.strip()] if cr.exists() else []
meta = json.load(open(mf)); old = meta.get('description', '')
paras = [p for p in old.rstrip().split('\n\n') if not p.startswith('Photos/footage: ')]
rest = '\n\n'.join(paras)
missing = [l for l in lines if l.split(': ')[-1] not in rest]   # credits written by hand elsewhere in the text count
if missing:
    block = 'Photos/footage: ' + '; '.join(l.lstrip('- ') for l in missing)
    if paras and paras[-1].lstrip().startswith('#'): paras.insert(len(paras) - 1, block)  # keep the hashtags last
    else: paras.append(block)
meta['description'] = '\n\n'.join(paras)[:4900]
if meta['description'] != old.rstrip():
    json.dump(meta, open(mf, 'w'), indent=1, ensure_ascii=False); print(f'description credits: {len(missing)}')
