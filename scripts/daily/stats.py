#!/usr/bin/env python3
"""Audience numbers for the feedback loop, stored in each episode's `stats` in daily/episodes.json.

  python3 scripts/daily/stats.py set 2026-12-07 views_48h=1234 avg_view_pct=72.5     # by hand (from YouTube Studio)
  python3 scripts/daily/stats.py fetch                                               # from YouTube (needs YT_API_KEY)

`fetch` reads public counters (views, likes, comments) with the YouTube Data API v3 for every episode that has a
`video_id`. The first reading taken at least `score_after_hours` after publishing is also kept as `views_48h`, so
videos are compared at the same age. Average % watched is not public: it needs the YouTube Analytics API with the
channel's OAuth token (step P2); until then it can be entered by hand with `set`.
"""
import json, os, sys, urllib.request, urllib.parse, datetime as dt
from common import ledger, config, save, LEDGER, now_utc


def set_stats(date, pairs):
    led = ledger()
    e = next((x for x in led['episodes'] if x['date'] == date), None)
    if e is None:
        raise SystemExit(f'no episode on {date}')
    s = e.setdefault('stats', {})
    for p in pairs:
        k, v = p.split('=', 1)
        s[k] = float(v) if '.' in v else int(v)
    s['updated'] = now_utc()
    save(LEDGER, led)
    print(date, s)


def fetch():
    key = os.environ.get('YT_API_KEY')
    if not key:
        raise SystemExit('YT_API_KEY is not set (step P2). Nothing fetched.')
    led, cfg = ledger(), config()
    eps = [e for e in led['episodes'] if e.get('video_id')]
    now = dt.datetime.now(dt.timezone.utc)
    for i in range(0, len(eps), 50):
        batch = eps[i:i + 50]
        q = urllib.parse.urlencode({'part': 'statistics', 'id': ','.join(e['video_id'] for e in batch), 'key': key})
        with urllib.request.urlopen(f'https://www.googleapis.com/youtube/v3/videos?{q}', timeout=30) as r:
            items = {it['id']: it['statistics'] for it in json.load(r).get('items', [])}
        for e in batch:
            st = items.get(e['video_id'])
            if not st:
                continue
            s = e.setdefault('stats', {})
            for k in ('viewCount', 'likeCount', 'commentCount'):
                if k in st:
                    s[{'viewCount': 'views', 'likeCount': 'likes', 'commentCount': 'comments'}[k]] = int(st[k])
            if e.get('published_at') and 'views_48h' not in s:
                age = (now - dt.datetime.fromisoformat(e['published_at'])).total_seconds() / 3600
                if age >= cfg['score_after_hours']:
                    s['views_48h'] = s.get('views', 0)
            s['updated'] = now_utc()
    save(LEDGER, led)
    print(f'updated {len(eps)} episodes')


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'set':
        set_stats(sys.argv[2], sys.argv[3:])
    elif len(sys.argv) == 2 and sys.argv[1] == 'fetch':
        fetch()
    else:
        raise SystemExit(__doc__)
