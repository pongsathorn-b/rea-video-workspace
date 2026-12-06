#!/usr/bin/env python3
"""Self-healing daily YouTube publisher: uploads approved episodes (with automatic buffer fallback if a day
failed QA), posts first comments, harvests viewer comments for the Comment-to-Video flywheel, fetches stats
+ optional YouTube Analytics retention, and refreshes thumbnails after processing.

  python3 scripts/daily/post.py
  python3 scripts/daily/post.py --dry
  python3 scripts/daily/post.py --thumb 2026-12-05,2026-12-06
  python3 scripts/daily/post.py --now 2026-12-06
"""
import datetime as dt, json, os, subprocess, sys
from zoneinfo import ZoneInfo
from common import ledger, config, save, LEDGER, EPISODES_OUT, now_utc
from youtube import Client, YouTubeError, token_data
import comments as comment_harvester

DRY = '--dry' in sys.argv
NOW = sys.argv[sys.argv.index('--now') + 1] if '--now' in sys.argv else None
THUMB = sys.argv[sys.argv.index('--thumb') + 1].split(',') if '--thumb' in sys.argv else []


def apply_buffer_fallback(led, today, cfg):
    """If today or tomorrow has a 'failed' episode (blocked by QA), promote the furthest approved buffer
    episode to fill the gap so the channel never misses a daily post."""
    by_date = {e['date']: e for e in led['episodes']}
    ahead = cfg.get('upload_days_ahead', 2)
    for offset in range(ahead + 1):
        target = (today + dt.timedelta(days=offset)).isoformat()
        cur = by_date.get(target)
        if not cur or cur.get('status') != 'failed' or cur.get('video_id'):
            continue
        # pick the furthest future approved (un-uploaded) buffer episode
        buffers = sorted(
            (e for e in led['episodes'] if e['status'] == 'approved' and not e.get('video_id') and e['date'] > target),
            key=lambda e: e['date'],
            reverse=True,
        )
        if not buffers:
            print(f"::warning::FALLBACK needed for {target} ({cur['obj']}) but no approved buffer episodes available!")
            continue
        donor = buffers[0]
        donor_date = donor['date']
        print(f"FALLBACK {target} ({cur['obj']} failed QA) <- promoted verified buffer {donor_date} ({donor['obj']})")
        if DRY:
            continue
        # swap dates cleanly: donor takes target slot, failed record archived with '-failed' suffix so history stays intact
        cur['date'] = f"{target}-failed-{cur['obj']}"
        donor['promoted_from'] = donor_date
        donor['date'] = target
        led['episodes'].sort(key=lambda x: x['date'])
        save(LEDGER, led)
        by_date[target] = donor


def main():
    cfg, led = config(), ledger()
    tok = token_data()
    if not tok:
        print('YouTube is not connected (no YT_TOKEN_JSON): nothing to do.')
        return 0
    yt = Client(tok)
    cid, title = yt.my_channel()
    print(f'channel: {title} ({cid})')
    if cfg.get('channel_id') and cid != cfg['channel_id']:
        print(f"::error::the token is for channel {cid}, daily/config.json says {cfg['channel_id']}: nothing uploaded")
        return 1
    now = dt.datetime.now(dt.timezone.utc)
    today = now.astimezone(ZoneInfo(cfg['timezone'])).date()
    failed = False

    # 0. Self-healing buffer fallback: never miss a day if an episode failed QA
    apply_buffer_fallback(led, today, cfg)

    if NOW:
        e = next((x for x in led['episodes'] if x['date'] == NOW), None)
        if e and e['status'] == 'scheduled' and e.get('video_id'):
            if DRY:
                print(f"PUBLIC  {NOW} {e['video_id']} (dry run)")
            else:
                yt.make_public(e['video_id'])
                e.update(status='published', published_at=now.isoformat())
                save(LEDGER, led)
                print(f"PUBLIC  {NOW} {e['obj']} -> {e['url']} (was scheduled)")
        elif not e or e['status'] not in ('rendered', 'approved') or e.get('video_id'):
            print(f"::error::{NOW} is not a rendered episode waiting for upload ({e and e['status']})")
            return 1
        else:
            e.update(status='approved', approved_at=now_utc(), publish_now=True)
            if not DRY:
                save(LEDGER, led)

    for date in THUMB:
        e = next((x for x in led['episodes'] if x['date'] == date and x.get('video_id')), None)
        if not e:
            print(f"::warning::{date} has no uploaded video: no cover set")
            continue
        if DRY:
            print(f"THUMB   {date} (dry run)")
            continue
        folder = os.path.join(EPISODES_OUT, date)
        subprocess.run(['gh', 'release', 'download', e.get('release', f"ep-{date}"), '-D', folder, '--clobber', '-p', 'thumb.jpg'], check=True)
        try:
            yt.thumbnail(e['video_id'], os.path.join(folder, 'thumb.jpg'))
            e['thumbnail'] = True
            e['thumb_final'] = now_utc()
            save(LEDGER, led)
            print(f"THUMB   {date} {e['obj']}: new cover set")
        except YouTubeError as err:
            print(f"::error::thumbnail {date}: {err}")
            failed = True

    # 1. uploads
    todo = sorted((e for e in led['episodes'] if e['status'] == 'approved' and not e.get('video_id')), key=lambda e: e['date'])
    budget = cfg.get('uploads_per_run', 2)
    for e in todo:
        if len(e['date']) != 10:
            continue
        d = dt.date.fromisoformat(e['date'])
        if d < today:
            print(f"MISSED  {e['date']} {e['obj']}: approved too late, the day is over")
            if not DRY:
                e['status'] = 'missed'
                save(LEDGER, led)
            continue
        if not e.get('publish_now') and ((d - today).days > cfg.get('upload_days_ahead', 2) or budget <= 0):
            print(f"later   {e['date']} {e['obj']}")
            continue
        budget -= 1
        folder = os.path.join(EPISODES_OUT, e['date'])
        if DRY:
            print(f"UPLOAD  {e['date']} {e['obj']} (dry run)")
            continue
        rel_tag = e.get('release', f"ep-{e.get('promoted_from', e['date'])}")
        subprocess.run(['gh', 'release', 'download', rel_tag, '-D', folder, '--clobber',
                        '-p', 'episode.mp4', '-p', 'thumb.jpg', '-p', 'metadata.json'], check=True)
        md = json.load(open(os.path.join(folder, 'metadata.json')))
        hh, mm = map(int, cfg['publish_time'].split(':'))
        scheduled_at = dt.datetime.combine(d, dt.time(hh, mm), ZoneInfo(cfg['timezone'])).astimezone(dt.timezone.utc)
        at = now if e.pop('publish_now', False) else scheduled_at
        later = at > now + dt.timedelta(minutes=20)
        body = {
            'snippet': {
                'title': md['title'], 'description': md['description'], 'tags': md['tags'],
                'categoryId': md.get('category_id', '24'), 'defaultLanguage': md.get('language', 'en'),
                'defaultAudioLanguage': md.get('language', 'en'),
            },
            'status': {
                'privacyStatus': 'private' if later else 'public',
                'selfDeclaredMadeForKids': bool(md.get('made_for_kids')),
                'embeddable': True, 'containsSyntheticMedia': False,
            },
        }
        if later:
            body['status']['publishAt'] = at.strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            v = yt.upload(os.path.join(folder, 'episode.mp4'), body)
        except YouTubeError as err:
            print(f"::error::upload {e['date']} failed: {err}")
            failed = True
            if err.quota:
                print('quota used up for today: the next run continues')
                break
            continue
        e.update(
            video_id=v['id'], url=f"https://youtube.com/shorts/{v['id']}", uploaded_at=now_utc(),
            published_at=at.isoformat(), status='scheduled' if later else 'published',
            first_comment=md.get('first_comment'), title=md['title'],
        )
        save(LEDGER, led)
        try:
            yt.thumbnail(v['id'], os.path.join(folder, 'thumb.jpg'))
            e['thumbnail'] = True
        except YouTubeError as err:
            e['thumbnail'] = False
            print(f"::warning::thumbnail {e['date']}: {err}")
        save(LEDGER, led)
        print(f"UPLOADED {e['date']} {e['obj']} -> {e['url']} ({e['status']}, {body['status'].get('publishAt', 'now')})")

    # 2. first comments, once public
    for e in led['episodes']:
        if not e.get('video_id') or e.get('comment_id') or not e.get('first_comment'):
            continue
        if dt.datetime.fromisoformat(e['published_at']) > now:
            continue
        if DRY:
            print(f"COMMENT {e['date']} (dry run)")
            continue
        try:
            e['comment_id'] = yt.comment(e['video_id'], e['first_comment'])
            e['status'] = 'published'
            save(LEDGER, led)
            print(f"COMMENTED {e['date']}: {e['first_comment']}")
        except YouTubeError as err:
            print(f"::warning::comment {e['date']}: {err}")

    # 3. stats + optional YouTube Analytics retention + viewer comment harvesting
    live = [e for e in led['episodes'] if e.get('video_id')]
    if live and not DRY:
        items = yt.stats([e['video_id'] for e in live])
        ret = yt.analytics_retention((today - dt.timedelta(days=60)).isoformat(), today.isoformat())
        for e in live:
            it = items.get(e['video_id'])
            if not it:
                continue
            st, s = it.get('statistics', {}), e.setdefault('stats', {})
            for k, n in (('viewCount', 'views'), ('likeCount', 'likes'), ('commentCount', 'comments')):
                if k in st:
                    s[n] = int(st[k])
            if e['video_id'] in ret:
                s['avg_view_pct'] = ret[e['video_id']]['avg_view_pct']
            if it.get('status', {}).get('privacyStatus') == 'public' and e['status'] == 'scheduled':
                e['status'] = 'published'
            age = (now - dt.datetime.fromisoformat(e['published_at'])).total_seconds() / 3600
            if age >= cfg['score_after_hours'] and 'views_48h' not in s:
                s['views_48h'] = s.get('views', 0)
            s['updated'] = now_utc()
        save(LEDGER, led)
        print(f'stats: {len(items)} videos (analytics retention: {len(ret)} videos)')

        # 3b. Comment-to-Video harvester
        try:
            comment_harvester.harvest(yt=yt, cfg=cfg, led=led)
        except Exception as err:
            print(f'::warning::comment harvest failed: {err}')

        # 4. cover, again after YouTube finishes processing
        for e in live:
            it = items.get(e['video_id'])
            if e.get('thumb_final') or not it or it.get('status', {}).get('uploadStatus') != 'processed':
                continue
            folder = os.path.join(EPISODES_OUT, e['date'])
            try:
                rel_tag = e.get('release', f"ep-{e.get('promoted_from', e['date'])}")
                subprocess.run(['gh', 'release', 'download', rel_tag, '-D', folder, '--clobber',
                                '-p', 'thumb.jpg'], check=True)
                yt.thumbnail(e['video_id'], os.path.join(folder, 'thumb.jpg'))
                e['thumb_final'] = now_utc()
                save(LEDGER, led)
                print(f"COVER   {e['date']} {e['obj']}: set again after processing")
            except (YouTubeError, subprocess.CalledProcessError) as err:
                print(f"::warning::cover {e['date']}: {err}")

    # 5. Buffer health check (warn if approved buffer < 4 days ahead)
    buf_count = sum(1 for e in led['episodes'] if e['status'] in ('approved', 'scheduled') and len(e['date']) == 10 and dt.date.fromisoformat(e['date']) >= today)
    print(f'buffer: {buf_count} verified days ready from {today}')
    if buf_count < 3:
        print(f'::warning::Low verified buffer ({buf_count} days)! Trigger daily.yml soon.')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
