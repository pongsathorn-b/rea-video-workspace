# Instagram reel DhSZeqfP8r5 — not analysed yet

Reference: <https://www.instagram.com/reel/DhSZeqfP8r5/> · Instagram · 9:16 (unconfirmed: duration, resolution, fps and creator unknown).
Remake: — (nothing made yet).

**Status: blocked, waiting for the file.** This sandbox can only reach a short list of hosts (github.com, npm, pypi).
Every route to Instagram is refused at the network level, so the reel has not been seen yet:

| Attempt | Result |
|---|---|
| `curl https://www.instagram.com/reel/DhSZeqfP8r5/` | `SSL_ERROR_SYSCALL` (TLS handshake closed) |
| `curl https://www.instagram.com/reel/DhSZeqfP8r5/embed/captioned/` | TLS closed, same |
| `curl https://api.instagram.com/oembed/?url=…` | HTTP 403 (oEmbed needs an app token, which we do not have) |
| `yt-dlp -F https://www.instagram.com/reel/DhSZeqfP8r5/` | `Unable to download webpage: TLS/SSL connection has been closed (EOF)` |
| web search for the shortcode `DhSZeqfP8r5` | no indexed page, no caption, no mirror |

Per `CLAUDE.md` step 1 we stop here instead of trying to get around the site's protections (no scraper
proxies, no logged-in cookies, no mirror sites).

## How to unblock it

Any one of these is enough to finish the case:

1. **Send the MP4** (best — everything below is automatic). A screen recording works too, as long as the
   Instagram UI stays out of the frame and the sound is captured.
2. **Send a public mirror link** on a host this sandbox can reach (YouTube/TikTok mirror of the same reel),
   or paste the caption + hashtags + a sentence per shot.
3. **Describe it**: creator, what is on screen, is it filmed / AI / 3D / 2D / code, the overlays, the music,
   and what happens in the first second.

Tooling is already installed and waiting (inside this sandbox: `rea-video` + `ffmpeg` + `yt-dlp`), so once
the file lands in `refs/005-instagram-reel-dhszeqfp8r5/ref.mp4` the pipeline is:

```bash
rea-video decompose refs/005-instagram-reel-dhszeqfp8r5/ref.mp4 -o out/005-instagram-reel-dhszeqfp8r5 --lang en
rea-video review    out/005-instagram-reel-dhszeqfp8r5      # shot by shot, then apply-review
scripts/beat/analyse.py refs/005-instagram-reel-dhszeqfp8r5/ref.mp4 -o out/005-instagram-reel-dhszeqfp8r5/beat   # if the music matters
```

## 1. What rea-video says about the reference

Not run yet (no video). This table gets filled from `rea-video decompose` + the shot-by-shot review:

| | Result |
|---|---|
| Picture | |
| Structure | |
| Overlays | |
| Camera | |
| Audio | |
| Hook | |

## 2. The remake

| File | What it does |
|---|---|
| — | nothing yet |

## 3. Lessons

- Instagram is not reachable from this environment at all (TLS egress refused, not a cookie/bot check), so an
  Instagram link alone can never start a case here. Asking for the MP4 first saves a round trip.
- The `?evlk=…` query parameter in the shared link is a share-tracking token, not part of the reel's identity;
  the shortcode `DhSZeqfP8r5` is what identifies it.
