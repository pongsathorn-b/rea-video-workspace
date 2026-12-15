"""Read channel + per-episode numbers from YouTube (Composio) into gridiron/episodes.json and print a short table.
  python3 scripts/gridiron/stats.py
Also fills video_id/status from episodes/<ep>/upload.json for episodes that were uploaded but not yet in the ledger."""
import json, re, sys, time, pathlib, statistics
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import composio as C
ROOT = pathlib.Path(__file__).resolve().parents[2]; LED = ROOT / 'gridiron/episodes.json'; CH = json.load(open(ROOT / 'gridiron/channel.json'))
acc = CH.get('composio_account'); assert acc, 'no composio_account in gridiron/channel.json'
L = json.load(open(LED)); now = time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()); C.init()
for e in L['episodes']:
    up = ROOT / 'codefilm/films/gridiron/episodes' / e['id'] / 'upload.json'
    if up.exists() and not e.get('video_id'): u = json.load(open(up)); e.update(video_id=u['video_id'], status='uploaded', uploaded_at=u['uploaded_at'])
ids = [e['video_id'] for e in L['episodes'] if e.get('video_id')]
def find(o, k):
    if isinstance(o, dict):
        if k in o: yield o[k]
        for v in o.values(): yield from find(v, k)
    elif isinstance(o, list):
        for v in o: yield from find(v, k)
for i in range(0, len(ids), 50):
    r = C.run('YOUTUBE_GET_VIDEO_DETAILS_BATCH', {'id': ids[i:i + 50], 'parts': ['statistics', 'status', 'contentDetails']}, acc)
    for item in find(r, 'items'):
        for it in item:
            e = next((x for x in L['episodes'] if x.get('video_id') == it.get('id')), None)
            if not e: continue
            s = it.get('statistics', {}); st = it.get('status', {})
            e.setdefault('stats', []).append({'at': now, 'views': int(s.get('viewCount', 0)), 'likes': int(s.get('likeCount', 0)), 'comments': int(s.get('commentCount', 0))})
            e['made_for_kids'] = st.get('madeForKids'); e['privacy'] = st.get('privacyStatus')
ch = C.run('YOUTUBE_GET_CHANNEL_STATISTICS', {'mine': True, 'part': 'snippet,statistics'}, acc)
cs = next(find(ch, 'statistics'), {})
L.setdefault('channel', []).append({'at': now, **{k: int(v) for k, v in cs.items() if str(v).isdigit()}})
json.dump(L, open(LED, 'w'), indent=1, ensure_ascii=False)
views = [e['stats'][-1]['views'] for e in L['episodes'] if e.get('stats')]
print('channel', L['channel'][-1]); print('median views', statistics.median(views) if views else '-')
for e in L['episodes']:
    s = e['stats'][-1] if e.get('stats') else {}
    print(f"{e['id']:28s} {e.get('formula', ''):32s} {s.get('views', '-'):>8} views {s.get('likes', '-'):>6} likes  kids={e.get('made_for_kids')}")
