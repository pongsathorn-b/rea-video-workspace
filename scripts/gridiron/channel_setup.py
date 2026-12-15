"""Verify the connected channel, then one-time setup through Composio: banner + description/keywords/country (+ title attempt).
  python3 scripts/gridiron/channel_setup.py            verify (+ setup if channel_setup_done is false)
  python3 scripts/gridiron/channel_setup.py --verify   only check that composio_account is the expected channel; saves channel_id
Exit 2 = YouTube quota error (was transient before: wait and retry), exit 3 = wrong channel (never upload then).
The avatar and handle cannot be set by the API: the owner does them in YouTube Studio."""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import composio as C
ROOT = pathlib.Path(__file__).resolve().parents[2]; CP = ROOT / 'gridiron/channel.json'; CH = json.load(open(CP)); acc = CH['composio_account']
C.init()
def check(r):
    s = json.dumps(r, ensure_ascii=False)
    if 'quotaExceeded' in s: print('QUOTA: YouTube API quota exhausted, wait a few minutes and retry'); sys.exit(2)
    return s
r = C.run('YOUTUBE_GET_CHANNEL_STATISTICS', {'mine': True, 'part': 'snippet,statistics,status'}, acc); s = check(r)
m = re.search(r'"id":\s*"(UC[\w-]{22})"', s); title = re.search(r'"title":\s*"([^"]+)"', s); handle = re.search(r'"customUrl":\s*"([^"]+)"', s)
title, handle = title and title.group(1), handle and handle.group(1)
print('connected channel:', m and m.group(1), title, handle)
exp = CH['expect_channel']
if not m or (title not in exp['titles'] and (handle or '').lower() not in [h.lower() for h in exp['handles']]):
    print('WRONG CHANNEL: not uploading anything. Expected', exp); sys.exit(3)
CH['channel_id'] = m.group(1); json.dump(CH, open(CP, 'w'), indent=1, ensure_ascii=False)
mfk = re.search(r'"madeForKids":\s*(true|false)', s); print('channel madeForKids:', mfk and mfk.group(1))
if '--verify' in sys.argv or CH.get('channel_setup_done'): sys.exit(0)
key = C.stage(ROOT / CH['branding']['banner'])
b = C.run('YOUTUBE_UPLOAD_CHANNEL_BANNER', {'bannerFile': {'name': 'banner.png', 'mimetype': 'image/png', 's3key': key}}, acc); bs_ = check(b); print('banner', bs_[:400])
url = next(iter(re.findall(r'https://yt3\.googleusercontent\.com/[^"\\]+', bs_)), None)
bs = {'channel': {'title': CH['name'], 'description': CH['description'], 'keywords': CH['keywords'], 'country': CH['country'], 'defaultLanguage': CH['language']}}
if url: bs['image'] = {'bannerExternalUrl': url}
r = C.run('YOUTUBE_UPDATE_CHANNEL', {'id': CH['channel_id'], 'part': 'brandingSettings', 'brandingSettings': bs}, acc); s = check(r); print('update', s[:600])
if '"successful": true' in s[:40]:
    CH['channel_setup_done'] = True; json.dump(CH, open(CP, 'w'), indent=1, ensure_ascii=False); print('channel setup done')
