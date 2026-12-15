"""Daily numbers for every episode -> gridiron/episodes.json (snapshots with the video's age, so episodes compare at the same age).
  python3 scripts/gridiron/stats.py
Per episode, each run: views/likes/comments (Data API, live) + lifetime Analytics (views, averageViewPercentage, averageViewDuration,
subscribersGained, shares; lags 1-2 days) + once the video is >= 3 days old, its retention curve (audienceWatchRatio by
elapsedVideoTimeRatio), which tools/analyze.py maps onto the script lines. Runs in the Composio workbench (full answers, not previews)."""
import json, sys, time, pathlib, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import composio as C
ROOT = pathlib.Path(__file__).resolve().parents[2]; LED = ROOT / 'gridiron/episodes.json'; CH = json.load(open(ROOT / 'gridiron/channel.json'))
acc = CH['composio_account']; L = json.load(open(LED)); now = dt.datetime.now(dt.timezone.utc)
for e in L['episodes']:
    up = ROOT / 'codefilm/films/gridiron/episodes' / e['id'] / 'upload.json'
    if up.exists() and not e.get('video_id'): u = json.load(open(up)); e.update(video_id=u['video_id'], status='uploaded', uploaded_at=u['uploaded_at'])
eps = [e for e in L['episodes'] if e.get('video_id')]
if not eps: sys.exit('no uploaded episodes yet')
def age_h(e): return (now - dt.datetime.fromisoformat(e['uploaded_at'].replace('Z', '+00:00'))).total_seconds() / 3600
want_curve = [e['video_id'] for e in eps if age_h(e) >= 72 and not e.get('retention')]
code = r'''
import json
acc, ids, curve_ids, start, end = %r, %r, %r, %r, %r
def data(r): return r.get('data', r) if isinstance(r, dict) else {}
out = {'live': {}, 'an': {}, 'curve': {}, 'channel': {}}
for i in range(0, len(ids), 50):
    r, err = run_composio_tool('YOUTUBE_GET_VIDEO_DETAILS_BATCH', {'id': ids[i:i+50], 'parts': ['statistics', 'status']}, account=acc)
    if err: raise SystemExit('details ' + str(err))
    for it in data(r).get('items', []):
        s = it.get('statistics', {}); out['live'][it['id']] = {'views': int(s.get('viewCount', 0)), 'likes': int(s.get('likeCount', 0)),
            'comments': int(s.get('commentCount', 0)), 'kids': it.get('status', {}).get('madeForKids')}
M = 'views,averageViewPercentage,averageViewDuration,subscribersGained,shares,likes,comments'
r, err = run_composio_tool('YOUTUBE_QUERY_ANALYTICS', {'ids': 'channel==MINE', 'startDate': start, 'endDate': end, 'metrics': M,
                           'dimensions': 'video', 'filters': 'video==' + ','.join(ids), 'maxResults': 200}, account=acc)
if not err:
    d = data(r); h = [c['name'] for c in d.get('columnHeaders', [])]
    for row in d.get('rows') or []: out['an'][row[0]] = dict(zip(h[1:], row[1:]))
for v in curve_ids:
    r, err = run_composio_tool('YOUTUBE_QUERY_ANALYTICS', {'ids': 'channel==MINE', 'startDate': start, 'endDate': end,
        'metrics': 'audienceWatchRatio,relativeRetentionPerformance', 'dimensions': 'elapsedVideoTimeRatio', 'filters': 'video==' + v}, account=acc)
    if not err and data(r).get('rows'): out['curve'][v] = data(r)['rows']
r, err = run_composio_tool('YOUTUBE_GET_CHANNEL_STATISTICS', {'mine': True, 'part': 'statistics'}, account=acc)
out['channel'] = (data(r).get('items') or [{}])[0].get('statistics', {})
print('RESULT' + json.dumps(out))
''' % (acc, [e['video_id'] for e in eps], want_curve, min(e['uploaded_at'][:10] for e in eps), now.strftime('%Y-%m-%d'))
C.init(); R = None
for tries in range(3):
    out = C.bench(code, 'STATS')
    so = (json.loads(out).get('data') or {}).get('stdout', '') if out.lstrip().startswith('{') else ''
    if 'RESULT{' in so: R = json.loads(so[so.index('RESULT') + 6:].splitlines()[0]); break
    print('retry, workbench said:', out[:300]); time.sleep(120 if 'quota' in out.lower() else 10)
if not R: sys.exit('stats failed')
stamp = now.strftime('%Y-%m-%dT%H:%MZ')
for e in eps:
    v = e['video_id']; live = R['live'].get(v, {}); an = R['an'].get(v, {})
    e.setdefault('stats', []).append({'at': stamp, 'age_h': round(age_h(e), 1), **{k: live[k] for k in ('views', 'likes', 'comments') if k in live}})
    if an: e['analytics'] = {'at': stamp, 'age_h': round(age_h(e), 1), **an}
    if v in R['curve']: e['retention'] = R['curve'][v]
    e['made_for_kids'] = live.get('kids')
L.setdefault('channel', []).append({'at': stamp, **{k: int(x) for k, x in R['channel'].items() if str(x).isdigit()}})
json.dump(L, open(LED, 'w'), indent=1, ensure_ascii=False)
print('channel', L['channel'][-1])
for e in eps:
    s = e['stats'][-1]; a = e.get('analytics', {})
    print(f"{e['id']:26s} age {s['age_h']:6.1f}h {s.get('views', 0):>8} views  avg% {a.get('averageViewPercentage', '-')}  subs+ {a.get('subscribersGained', '-')}  curve {'yes' if e.get('retention') else '-'}")
if any(e.get('made_for_kids') for e in eps): print('WARNING: a video is marked made for kids')
