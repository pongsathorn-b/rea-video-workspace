#!/usr/bin/env python3
"""Upload one finished film (media/<film>.mp4) to the channel, once.

  YT_TOKEN_JSON=... python3 scripts/post-film.py wizard-castle [--dry]

Metadata comes from media/<film>.youtube.json (title, description, tags, category_id, privacy). After the upload the
video id and URL are written back into that file; a file that already has a video_id is never uploaded again.
The token's channel must match channel_id in daily/config.json.
"""
import json, os, sys, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'daily'))
from youtube import Client, token_data

film = sys.argv[1]; dry = '--dry' in sys.argv
mp4 = os.path.join(ROOT, 'media', f'{film}.mp4'); meta_p = os.path.join(ROOT, 'media', f'{film}.youtube.json')
md = json.load(open(meta_p)); cfg = json.load(open(os.path.join(ROOT, 'daily', 'config.json')))
if md.get('video_id'):
    print(f"already uploaded: {md['url']}"); sys.exit(0)
tok = token_data()
if not tok:
    print('::error::no YT_TOKEN_JSON'); sys.exit(1)
yt = Client(tok)
cid, name = yt.my_channel()
print(f'channel: {name} ({cid})')
if cfg.get('channel_id') and cid != cfg['channel_id']:
    print(f"::error::token is for {cid}, daily/config.json says {cfg['channel_id']}"); sys.exit(1)
body = {'snippet': {'title': md['title'], 'description': md['description'], 'tags': md.get('tags', []),
                    'categoryId': md.get('category_id', '24'), 'defaultLanguage': md.get('language', 'en'),
                    'defaultAudioLanguage': md.get('language', 'en')},
        'status': {'privacyStatus': md.get('privacy', 'private'), 'selfDeclaredMadeForKids': bool(md.get('made_for_kids')),
                   'embeddable': True, 'containsSyntheticMedia': False}}
print(json.dumps(body, ensure_ascii=False, indent=1))
if dry:
    print('dry run: nothing uploaded'); sys.exit(0)
v = yt.upload(mp4, body)
md.update(video_id=v['id'], url=f"https://youtube.com/shorts/{v['id']}", uploaded_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'))
json.dump(md, open(meta_p, 'w'), indent=2, ensure_ascii=False); open(meta_p, 'a').write('\n')
print(f"UPLOADED {md['url']}")
