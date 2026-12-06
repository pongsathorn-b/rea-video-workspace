#!/usr/bin/env python3
"""Put approved episodes on YouTube, then look after them. Safe to run as often as you like (idempotent).

  python3 scripts/daily/post.py            upload, first comments, stats
  python3 scripts/daily/post.py --dry      say what would happen, change nothing
  python3 scripts/daily/post.py --thumb 2026-12-05,2026-12-06   set the cover again from the release's thumb.jpg (after replacing it)
  python3 scripts/daily/post.py --now 2026-12-06    that day's episode goes public right now (uploads it, or unschedules it if already up)

1. Upload: each `approved` episode whose day is today or within `upload_days_ahead` days, at most `uploads_per_run`
   per run (YouTube gives 10,000 quota units a day; one upload + thumbnail costs about 1,650). The video goes up
   private with `publishAt` = its day at `publish_time`, so YouTube makes it public on time; if that time has
   already passed it goes up public. Its custom thumbnail is set. An approved day that is already over is `missed`.
2. First comment: YouTube refuses comments on private videos, so the comment is posted on the first run after the
   video went public. (Pinning is not possible through the API: pin it in YouTube Studio if you want.)
3. Stats: views, likes, comments for the feedback loop (scripts/daily/score.py); `views_48h` is kept once a video
   is `score_after_hours` old.
4. Cover again: once YouTube has finished processing a video, its thumb.jpg is set a second time (`thumb_final`):
   a cover set right after the upload is often dropped for Shorts.
The channel is checked first: if `channel_id` in daily/config.json does not match the token's channel, nothing
is uploaded. Needs YT_TOKEN_JSON (or YT_TOKEN_FILE) and the gh CLI (release download).
"""
import datetime as dt, json, os, subprocess, sys
from zoneinfo import ZoneInfo
from common import ledger, config, save, LEDGER, EPISODES_OUT, now_utc
from youtube import Client, YouTubeError, token_data

DRY = '--dry' in sys.argv
NOW = sys.argv[sys.argv.index('--now') + 1] if '--now' in sys.argv else None
THUMB = sys.argv[sys.argv.index('--thumb') + 1].split(',') if '--thumb' in sys.argv else []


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

    if NOW:      # by hand: this day goes up now, public
        e = next((x for x in led['episodes'] if x['date'] == NOW), None)
        if e and e['status'] == 'scheduled' and e.get('video_id'):       # already up, waiting for its time: public now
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

    for date in THUMB:       # by hand: a new cover for videos already up
        e = next((x for x in led['episodes'] if x['date'] == date and x.get('video_id')), None)
        if not e:
            print(f"::warning::{date} has no uploaded video: no cover set"); continue
        if DRY:
            print(f"THUMB   {date} (dry run)"); continue
        folder = os.path.join(EPISODES_OUT, date)
        subprocess.run(['gh', 'release', 'download', e.get('release', f"ep-{date}"), '-D', folder, '--clobber', '-p', 'thumb.jpg'], check=True)
        try:
            yt.thumbnail(e['video_id'], os.path.join(folder, 'thumb.jpg'))
            e['thumbnail'] = True; e['thumb_final'] = now_utc(); save(LEDGER, led)
            print(f"THUMB   {date} {e['obj']}: new cover set")
        except YouTubeError as err:
            print(f"::error::thumbnail {date}: {err}"); failed = True

    # 1. uploads
    todo = sorted((e for e in led['episodes'] if e['status'] == 'approved' and not e.get('video_id')), key=lambda e: e['date'])
    budget = cfg.get('uploads_per_run', 2)
    for e in todo:
        d = dt.date.fromisoformat(e['date'])
        if d < today:
            print(f"MISSED  {e['date']} {e['obj']}: approved too late, the day is over")
            if not DRY:
                e['status'] = 'missed'; save(LEDGER, led)
            continue
        if not e.get('publish_now') and ((d - today).days > cfg.get('upload_days_ahead', 2) or budget <= 0):
            print(f"later   {e['date']} {e['obj']}")
            continue
        budget -= 1
        folder = os.path.join(EPISODES_OUT, e['date'])
        if DRY:
            print(f"UPLOAD  {e['date']} {e['obj']} (dry run)")
            continue
        subprocess.run(['gh', 'release', 'download', e.get('release', f"ep-{e['date']}"), '-D', folder, '--clobber',
                        '-p', 'episode.mp4', '-p', 'thumb.jpg', '-p', 'metadata.json'], check=True)
        md = json.load(open(os.path.join(folder, 'metadata.json')))
        at = now if e.pop('publish_now', False) else dt.datetime.fromisoformat(md['publish_at'])
        later = at > now + dt.timedelta(minutes=20)
        body = {'snippet': {'title': md['title'], 'description': md['description'], 'tags': md['tags'],
                            'categoryId': md.get('category_id', '24'), 'defaultLanguage': md.get('language', 'en'),
                            'defaultAudioLanguage': md.get('language', 'en')},
                'status': {'privacyStatus': 'private' if later else 'public', 'selfDeclaredMadeForKids': bool(md.get('made_for_kids')),
                           'embeddable': True, 'containsSyntheticMedia': False}}
        if later:
            body['status']['publishAt'] = at.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            v = yt.upload(os.path.join(folder, 'episode.mp4'), body)
        except YouTubeError as err:
            print(f"::error::upload {e['date']} failed: {err}")
            failed = True
            if err.quota:
                print('quota used up for today: the next run continues')
                break
            continue
        e.update(video_id=v['id'], url=f"https://youtube.com/shorts/{v['id']}", uploaded_at=now_utc(),
                 published_at=at.astimezone(dt.timezone.utc).isoformat(), status='scheduled' if later else 'published',
                 first_comment=md.get('first_comment'), title=md['title'])
        save(LEDGER, led)          # saved at once: a crash later must never cause a second upload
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
            print(f"COMMENT {e['date']} (dry run)"); continue
        try:
            e['comment_id'] = yt.comment(e['video_id'], e['first_comment'])
            e['status'] = 'published'
            save(LEDGER, led)
            print(f"COMMENTED {e['date']}: {e['first_comment']}")
        except YouTubeError as err:
            print(f"::warning::comment {e['date']}: {err}")

    # 3. stats for the feedback loop
    live = [e for e in led['episodes'] if e.get('video_id')]
    if live and not DRY:
        items = yt.stats([e['video_id'] for e in live])
        for e in live:
            it = items.get(e['video_id'])
            if not it:
                continue
            st, s = it.get('statistics', {}), e.setdefault('stats', {})
            for k, n in (('viewCount', 'views'), ('likeCount', 'likes'), ('commentCount', 'comments')):
                if k in st:
                    s[n] = int(st[k])
            if it.get('status', {}).get('privacyStatus') == 'public' and e['status'] == 'scheduled':
                e['status'] = 'published'
            age = (now - dt.datetime.fromisoformat(e['published_at'])).total_seconds() / 3600
            if age >= cfg['score_after_hours'] and 'views_48h' not in s:
                s['views_48h'] = s.get('views', 0)
            s['updated'] = now_utc()
        save(LEDGER, led)
        print(f'stats: {len(items)} videos')

        # 4. cover, again: a thumbnail set seconds after the upload, while YouTube is still processing the video,
        #    is often dropped for Shorts (the grid shows a random frame). Set it once more after processing is done.
        for e in live:
            it = items.get(e['video_id'])
            if e.get('thumb_final') or not it or it.get('status', {}).get('uploadStatus') != 'processed':
                continue
            folder = os.path.join(EPISODES_OUT, e['date'])
            try:
                subprocess.run(['gh', 'release', 'download', e.get('release', f"ep-{e['date']}"), '-D', folder, '--clobber',
                                '-p', 'thumb.jpg'], check=True)
                yt.thumbnail(e['video_id'], os.path.join(folder, 'thumb.jpg'))
                e['thumb_final'] = now_utc(); save(LEDGER, led)
                print(f"COVER   {e['date']} {e['obj']}: set again after processing")
            except (YouTubeError, subprocess.CalledProcessError) as err:
                print(f"::warning::cover {e['date']}: {err}")
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
