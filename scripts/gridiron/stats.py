"""Read channel + per-episode numbers from YouTube (Composio workbench, so big answers are not cut to a preview) into
gridiron/episodes.json, and check that the channel shows only Gridiron Oddities videos.
  python3 scripts/gridiron/stats.py
Prints: channel totals, per-episode views/likes/comments, made-for-kids flags, and any PUBLIC video that is not in the ledger
(the owner's old videos were hidden on 2026-12-15, see gridiron/hidden_videos.json; report strays to the owner, do not delete)."""
import json, sys, time, pathlib, statistics
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import composio as C
ROOT = pathlib.Path(__file__).resolve().parents[2]; LED = ROOT / 'gridiron/episodes.json'; CH = json.load(open(ROOT / 'gridiron/channel.json'))
acc = CH['composio_account']; L = json.load(open(LED)); now = time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime())
for e in L['episodes']:
    up = ROOT / 'codefilm/films/gridiron/episodes' / e['id'] / 'upload.json'
    if up.exists() and not e.get('video_id'): u = json.load(open(up)); e.update(video_id=u['video_id'], status='uploaded', uploaded_at=u['uploaded_at'])
code = r'''
import json
acc = %r
def data(r): return r.get('data', r) if isinstance(r, dict) else {}
vids, tok = [], None
while True:
    a = {'mine': True, 'part': 'snippet', 'maxResults': 50, **({'pageToken': tok} if tok else {})}
    r, err = run_composio_tool('YOUTUBE_LIST_CHANNEL_VIDEOS', a, account=acc)
    if err: raise SystemExit(err)
    d = data(r); vids += [it['snippet']['resourceId']['videoId'] for it in d.get('items', [])]; tok = d.get('nextPageToken')
    if not tok: break
det = {}
for i in range(0, len(vids), 50):
    r, err = run_composio_tool('YOUTUBE_GET_VIDEO_DETAILS_BATCH', {'id': vids[i:i+50], 'parts': ['snippet', 'statistics', 'status']}, account=acc)
    if err: raise SystemExit(err)
    for it in data(r).get('items', []):
        s, st = it.get('statistics', {}), it.get('status', {})
        det[it['id']] = {'title': it['snippet']['title'], 'privacy': st.get('privacyStatus'), 'kids': st.get('madeForKids'),
                         'views': int(s.get('viewCount', 0)), 'likes': int(s.get('likeCount', 0)), 'comments': int(s.get('commentCount', 0))}
r, err = run_composio_tool('YOUTUBE_GET_CHANNEL_STATISTICS', {'mine': True, 'part': 'statistics'}, account=acc)
ch = (data(r).get('items') or [{}])[0].get('statistics', {})
print('RESULT' + json.dumps({'videos': det, 'channel': ch}))
''' % acc
C.init()
for tries in range(3):
    out = C.bench(code, 'STATS')
    if 'RESULT{' in out: break
    if 'quota' in out.lower(): time.sleep(300)
j = json.loads(out); so = j['data']['stdout']; R = json.loads(so[so.index('RESULT') + 6:].splitlines()[0])
V = R['videos']; ledger_ids = set()
for e in L['episodes']:
    v = V.get(e.get('video_id') or '')
    if not v: continue
    ledger_ids.add(e['video_id'])
    e.setdefault('stats', []).append({'at': now, 'views': v['views'], 'likes': v['likes'], 'comments': v['comments']})
    e['made_for_kids'] = v['kids']; e['privacy'] = v['privacy']
L.setdefault('channel', []).append({'at': now, **{k: int(x) for k, x in R['channel'].items() if str(x).isdigit()}})
json.dump(L, open(LED, 'w'), indent=1, ensure_ascii=False)
views = [e['stats'][-1]['views'] for e in L['episodes'] if e.get('stats')]
print('channel', L['channel'][-1]); print('median views', statistics.median(views) if views else '-')
for e in L['episodes']:
    s = e['stats'][-1] if e.get('stats') else {}
    print(f"{e['id']:28s} {e.get('formula', ''):32s} {s.get('views', '-'):>8} views {s.get('likes', '-'):>6} likes  kids={e.get('made_for_kids')}")
stray = {k: v['title'] for k, v in V.items() if v['privacy'] == 'public' and k not in ledger_ids}
kids = [k for k, v in V.items() if v['kids']]
if stray: print('STRAY PUBLIC VIDEOS (not in ledger, tell the owner):', stray)
if kids: print('MADE FOR KIDS (tell the owner):', kids)
