"""YouTube Data API v3 with the channel's OAuth token, standard library only.

The token is the same JSON that youtube-publish keeps in ~/.config/yt-publish/tokens/<channel>.json
({client_id, client_secret, refresh_token, token_uri}). In GitHub Actions it comes from the secret YT_TOKEN_JSON;
locally YT_TOKEN_FILE can point at the file instead.
"""
import json, os, time, urllib.error, urllib.parse, urllib.request

API = 'https://www.googleapis.com/youtube/v3/'
UPLOAD = 'https://www.googleapis.com/upload/youtube/v3/'


class YouTubeError(RuntimeError):
    def __init__(self, code, body):
        super().__init__(f'YouTube HTTP {code}: {body[:400]}')
        self.code, self.body = code, body

    @property
    def quota(self):
        return self.code == 403 and 'quota' in self.body.lower()


def token_data():
    raw = os.environ.get('YT_TOKEN_JSON')
    if not raw and os.environ.get('YT_TOKEN_FILE'):
        raw = open(os.path.expanduser(os.environ['YT_TOKEN_FILE'])).read()
    if not raw:
        return None
    return json.loads(raw)


class Client:
    def __init__(self, tok):
        body = urllib.parse.urlencode({'client_id': tok['client_id'], 'client_secret': tok['client_secret'],
                                       'refresh_token': tok['refresh_token'], 'grant_type': 'refresh_token'}).encode()
        req = urllib.request.Request(tok.get('token_uri', 'https://oauth2.googleapis.com/token'), data=body)
        self.access = json.loads(urllib.request.urlopen(req, timeout=30).read())['access_token']

    def _do(self, req, timeout=60):
        req.add_header('Authorization', 'Bearer ' + self.access)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode()
                return (json.loads(raw) if raw else {}), r.headers
        except urllib.error.HTTPError as e:
            raise YouTubeError(e.code, e.read().decode(errors='ignore')) from None

    def call(self, method, path, body=None):
        req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={'Content-Type': 'application/json; charset=UTF-8'})
        return self._do(req)[0]

    def my_channel(self):
        items = self.call('GET', 'channels?part=snippet&mine=true').get('items', [])
        return (items[0]['id'], items[0]['snippet']['title']) if items else (None, None)

    def upload(self, mp4, body):
        """Resumable upload in one PUT (retried); returns the video resource."""
        size = os.path.getsize(mp4)
        q = 'uploadType=resumable&part=snippet,status&notifySubscribers=true'
        req = urllib.request.Request(UPLOAD + 'videos?' + q, method='POST', data=json.dumps(body).encode(), headers={
            'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Length': str(size), 'X-Upload-Content-Type': 'video/mp4'})
        url = self._do(req)[1]['Location']
        data = open(mp4, 'rb').read()
        for attempt in range(4):
            try:
                put = urllib.request.Request(url, method='PUT', data=data, headers={'Content-Type': 'video/mp4', 'Content-Length': str(size)})
                return self._do(put, timeout=900)[0]
            except (YouTubeError, OSError) as e:
                if isinstance(e, YouTubeError) and e.code < 500 or attempt == 3:
                    raise
                time.sleep(10 * (attempt + 1))

    def make_public(self, video_id, made_for_kids=False):
        """A scheduled (private + publishAt) video goes public now."""
        return self.call('PUT', 'videos?part=status', {'id': video_id, 'status': {
            'privacyStatus': 'public', 'selfDeclaredMadeForKids': made_for_kids, 'embeddable': True, 'containsSyntheticMedia': False}})

    def thumbnail(self, video_id, jpg):
        req = urllib.request.Request(UPLOAD + f'thumbnails/set?videoId={video_id}&uploadType=media', method='POST',
                                     data=open(jpg, 'rb').read(), headers={'Content-Type': 'image/jpeg'})
        return self._do(req)[0]

    def comment(self, video_id, text):
        r = self.call('POST', 'commentThreads?part=snippet',
                      {'snippet': {'videoId': video_id, 'topLevelComment': {'snippet': {'textOriginal': text}}}})
        return r.get('id')

    def stats(self, ids):
        out = {}
        for i in range(0, len(ids), 50):
            r = self.call('GET', 'videos?part=statistics,status&id=' + ','.join(ids[i:i + 50]))
            out.update({it['id']: it for it in r.get('items', [])})
        return out

    def comments(self, video_id, limit=25):
        """Fetch top-level comments ordered by relevance (viewer requests for Comment-to-Video flywheel)."""
        q = urllib.parse.urlencode({'part': 'snippet', 'videoId': video_id, 'order': 'relevance', 'maxResults': limit, 'textFormat': 'plainText'})
        try:
            items = self.call('GET', f'commentThreads?{q}').get('items', [])
        except YouTubeError:
            return []
        out = []
        for it in items:
            sn = (it.get('snippet') or {}).get('topLevelComment', {}).get('snippet', {})
            if sn.get('textDisplay'):
                out.append({
                    'id': it.get('id'),
                    'author': sn.get('authorDisplayName', ''),
                    'channel_id': (sn.get('authorChannelId') or {}).get('value', ''),
                    'text': sn.get('textDisplay', ''),
                    'likes': int(sn.get('likeCount', 0)),
                    'published_at': sn.get('publishedAt', ''),
                })
        return out

    def analytics_retention(self, start_date, end_date):
        """Optional YouTube Analytics API v2 fetch for averageViewPercentage per video (gracefully skips if scope absent)."""
        q = urllib.parse.urlencode({
            'ids': 'channel==MINE',
            'startDate': start_date,
            'endDate': end_date,
            'metrics': 'views,averageViewPercentage,averageViewDuration',
            'dimensions': 'video',
            'maxResults': 200,
        })
        req = urllib.request.Request(f'https://youtubeanalytics.googleapis.com/v2/reports?{q}', method='GET')
        try:
            data = self._do(req, timeout=30)[0]
        except YouTubeError:
            return {}
        out = {}
        for row in data.get('rows', []):
            if len(row) >= 3:
                out[row[0]] = {'views': int(row[1]), 'avg_view_pct': round(float(row[2]), 1)}
        return out
