"""Upload an episode to YouTube through Composio.
  python3 scripts/gridiron/upload.py <ep> [--privacy public|unlisted|private] [--account <composio account id>]
Stages episodes/<ep>/out/episode.mp4 in Composio storage (composio.stage), calls YOUTUBE_MULTIPART_UPLOAD_VIDEO with meta.json
(title, description, tags, category 17 Sports), posts meta.first_comment, writes episodes/<ep>/upload.json.
"Made for kids" cannot be set through this API: the channel default (Studio > Settings > Channel > Advanced) applies."""
import json, re, sys, time, pathlib, argparse
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import composio as C
ROOT = pathlib.Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument('ep'); ap.add_argument('--privacy', default='public'); ap.add_argument('--account'); a = ap.parse_args()
EP = ROOT / 'codefilm/films/gridiron/episodes' / a.ep; CH = json.load(open(ROOT / 'gridiron/channel.json'))
account = a.account or CH.get('composio_account'); assert account, 'set gridiron/channel.json composio_account first'
assert CH.get('channel_id'), 'channel not verified yet: run scripts/gridiron/channel_setup.py first'
if (EP / 'upload.json').exists(): raise SystemExit(f'already uploaded: {(EP / "upload.json").read_text()}')
meta = json.load(open(EP / 'meta.json')); C.init()
s3key = C.stage(EP / 'out' / 'episode.mp4'); print('s3key', s3key)
r = C.run('YOUTUBE_MULTIPART_UPLOAD_VIDEO', {'title': meta['title'], 'description': meta['description'], 'tags': meta.get('tags', []),
          'categoryId': meta.get('categoryId', '17'), 'privacyStatus': a.privacy,
          'videoFile': {'name': f'{a.ep}.mp4', 'mimetype': 'video/mp4', 's3key': s3key}}, account)
out = json.dumps(r); print(out[:2000])
# quota: the API's daily units (quotaExceeded) or the per-project upload count (429 rateLimitExceeded "Video Uploads per day";
# Composio's shared Google project hits it late in the UTC day, it resets at midnight Pacific = 08:00 UTC)
if any(k in out for k in ('quotaExceeded', 'rateLimitExceeded', 'Quota exceeded', 'RESOURCE_EXHAUSTED')):
    print('QUOTA: YouTube quota exhausted (resets 08:00 UTC); the episode stays queued'); sys.exit(2)
m = re.search(r'"id":\s*"([\w-]{11})"', out)
if not m: raise SystemExit('upload failed (no video id)')
vid = m.group(1)
rec = {'video_id': vid, 'url': f'https://youtube.com/shorts/{vid}', 'uploaded_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'privacy': a.privacy}
json.dump(rec, open(EP / 'upload.json', 'w'), indent=1); print(rec)
if meta.get('first_comment') and CH.get('channel_id'):
    print('comment', json.dumps(C.run('YOUTUBE_POST_COMMENT', {'videoId': vid, 'channelId': CH['channel_id'], 'textOriginal': meta['first_comment']}, account))[:400])
