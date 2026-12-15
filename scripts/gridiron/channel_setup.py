"""One-time channel setup through Composio: banner upload + description/keywords/country (+ title attempt).
  python3 scripts/gridiron/channel_setup.py
Needs gridiron/channel.json composio_account and channel_id. The avatar and handle cannot be set by the API: do them in YouTube Studio."""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import composio as C
ROOT = pathlib.Path(__file__).resolve().parents[2]; CH = json.load(open(ROOT / 'gridiron/channel.json')); acc = CH['composio_account']
C.init()
key = C.stage(ROOT / CH['branding']['banner'])
b = C.run('YOUTUBE_UPLOAD_CHANNEL_BANNER', {'bannerFile': {'name': 'banner.png', 'mimetype': 'image/png', 's3key': key}}, acc); print('banner', json.dumps(b)[:600])
url = next(iter(__import__('re').findall(r'https://yt3\.googleusercontent\.com/[^"\\]+', json.dumps(b))), None)
bs = {'channel': {'title': CH['name'], 'description': CH['description'], 'keywords': CH['keywords'], 'country': CH['country'], 'defaultLanguage': CH['language']}}
if url: bs['image'] = {'bannerExternalUrl': url}
r = C.run('YOUTUBE_UPDATE_CHANNEL', {'id': CH['channel_id'], 'part': 'brandingSettings', 'brandingSettings': bs}, acc); print('update', json.dumps(r)[:800])
