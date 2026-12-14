# DJ Gor Gai channel: operations handbook (for any Claude session)

Channel: Instagram `@itsgorgai` (was `@claudw.island`, renamed 2026-12; same ig_user_id 29146100821689288) (Creator account, Composio connection `instagram_deer-burgle`). One Reel a day at **18:00 Asia/Bangkok**.
Dev branch for everything: `claude/nifty-bell-uu3e7b` (the media must stay pushed on it, see "Hosting"). The user writes Thai: answer in Thai.

## The user's rules (never break)
1. **The user approves every clip before it goes out.** `approved` in the queue is set only from the user's own yes (or their explicit "post it at <time>"). A session never approves for them and never posts anything that is not in the queue.
2. No AI image/video, no stock assets, no third-party Suno downloaders (Suno terms). The Composio key is a network secret of the environment, **never** pasted in chat or written to a file.
3. Subtitles must match what is sung, with the English translation on every sung line, no dead air, the animation tied to the sung words (not just people jumping), a set that matches the line. Details: `.claude/skills/gorgai-auto/SKILL.md`.

## How a post happens
Instagram's API cannot schedule Reels (Composio rejects `scheduled_publish_time`; checked 2026-12-13; Meta's scheduling only exists in the app / Business Suite). So we keep our own queue and publish with the official API at the slot:

| Piece | Where | Job |
|---|---|---|
| Queue | `gorgai/schedule.json` | clips with `publish_at`, `approved`, `status` (queued / published / failed / cancelled) |
| CLI | `scripts/gorgai/schedule.py` | `list`, `add <slug> [--at ISO] [--approve "who/when"]`, `approve`, `cancel`, `check` (pre-flight, posts nothing), `due [--dry]` (posts ONE due + approved clip) |
| Publisher | `scripts/gorgai/publish_ig.py` | uploads via Composio `INSTAGRAM_POST_IG_USER_MEDIA` -> polls -> publish -> first comment -> ledger `gorgai/episodes.json` |
| Triggers | Claude scheduled tasks bound to session `session_01FzwyyXV6eDvg5nGvFefsUX` | see below |
| Hosting | `media/<slug>.mp4` + `-cover.jpg` committed and pushed | Meta downloads from `raw.githubusercontent.com/pongsathorn-b/rea-video-workspace/claude/nifty-bell-uu3e7b/media/…` (the repo is public; creating GitHub Releases is refused in cloud sessions, `publish_ig.py` falls back to this URL) |

Triggers (list them with `list_triggers`; they say "scheduled tasks" to the user):
- `trig_017WBDbk1MGS758xPBkwsaWE` `CRON_TZ=Asia/Bangkok 0 17 * * *`: pre-flight, runs `schedule.py check`, tells the user if anything is wrong or the queue is nearly empty. Posts nothing.
- `trig_01DvzvbMCZwrkAn5ArY2kD6a` `CRON_TZ=Asia/Bangkok 0 18 * * *`: `git pull`, `schedule.py due`, commit + push `gorgai/schedule.json` and `gorgai/episodes.json`, report the permalink (it may start a few minutes late).
- (2026-12-13 only) one-shot at 18:40 checking that the 18:00 post happened.
If a trigger is gone (`list_triggers`), recreate it with `create_trigger` (same cron, `persistent_session_id` = the session that will run it, prompts as above) and tell the user.

## Making clips ahead (batch)
For each clip: the normal flow in `.claude/skills/gorgai-auto/SKILL.md` with `--skip-publish` -> send the MP4 -> the user watches. On their yes: `python3 scripts/gorgai/schedule.py add <slug> --approve "user, <date>"` (without `--at` it takes the next free 18:00), then **commit and push** the clip's media, episode folder, `gorgai/schedule.json`. Keep at least 2 approved clips queued; the pre-flight says when the queue is nearly empty. Reliability plan agreed with the user: confirm two successful days before queueing a whole week.

## Failure playbook
- `due` printed `FAILED <slug>`: do **not** retry blindly, the Reel may already be live. Check Instagram (`INSTAGRAM_GET_IG_USER_MEDIA`, account `instagram_deer-burgle`), then fix `schedule.json` by hand (`published` + permalink, or `queued` to retry) and tell the user.
- Composio 401/403: the key was revoked. Ask the user to re-save it with `request_credential` (host `connect.composio.dev`, header `x-consumer-api-key`). The user was told to regenerate the key once because it was pasted in chat earlier.
- Media differs from origin / not pushed: `git add media/<slug>* && git commit && git push -u origin claude/nifty-bell-uu3e7b`.
- Do not delete or force-push the branch while clips are queued (their video URLs break). Instagram access tokens expire after ~60 days: a login failure in `check` is the first sign.
- Never run two publishes for one slug: `schedule.py` and the ledger refuse a slug already `published`.

## TikTok and YouTube Shorts through Buffer (added 2026-12-13)

- Buffer (user's account, org "My organization", Free plan) holds three channels: claudw.island (Instagram), mintpaiyaaa (TikTok), Catnap Jazz (YouTube; replaced King-ling on 2026-12-13).
  Composio has one Buffer connection (`buffer_try-gentle`, user's own Buffer OAuth app). Instagram still goes through our own queue (`schedule.py`), not Buffer.
- Tool: `scripts/gorgai/buffer_post.py` (`draft`, `schedule <slug> <tiktok|youtube> --at ISO`, `list`, `status`, `cancel`). Ledger: `gorgai/buffer_queue.json`.
  It calls Buffer's GraphQL `createPost` through `COMPOSIO_PROXY_EXECUTE`, because the ready-made `BUFFER_CREATE_CONTENT_ITEM` tool returns "Internal server error" (its enums are snake_case, Buffer wants camelCase).
- Only clips already published on Instagram qualify, and only with the user's yes. The user approved all 8 clips with media in `media/` on 2026-12-13 for TikTok and YouTube.
  Schedule: one per day per channel at 19:00 Bangkok, 2026-12-14 .. 12-21 (clam-bear, bowl-flip, giant-chase, soldier-cement-suno, tatee-palm, police-bars, taro-yam, silk-burn). Buffer posts them itself.
- Buffer pulls the video from `https://raw.githubusercontent.com/pongsathorn-b/rea-video-workspace/<branch>/media/<slug>.mp4`. Keep `media/*.mp4` on branch `claude/nifty-bell-uu3e7b` until all are sent.
  If the branch is merged or deleted before then, run `status`; failed posts need `cancel` + `schedule` again with the new branch.
- AI-generated flag is always on (TikTok `isAiGenerated`, YouTube `isAiGenerated`). YouTube category is 27 (Education), made-for-kids false.
- Free plan caps scheduled posts per channel (about 10). Check `status` daily; a new Instagram clip goes to TikTok/YouTube only after the user says so.
- bear-pig and giraffe-drawing have no mp4 in `media/`, so they are not queued.
- TikTok through Composio's own TikTok connection cannot post publicly (unaudited app); Buffer is the route that works.

### Instagram Reels through Buffer too (added 2026-12-13)

- `buffer_post.py schedule <slug> instagram --at ISO` queues a Reel on claudw.island (type reel, share to feed, AI flag on, caption + hashtags from `ig.md`);
  `schedule <slug> all --at ISO` queues Instagram, TikTok and YouTube together. Draft test passed (video attached, Reel type accepted); no Reel has been *published* through Buffer yet.
- **Free plan cannot set the Instagram first comment** ("First comment requires a paid plan"), so the comment is not posted by this path. Post it by hand, or after the Reel is out via Composio `INSTAGRAM_POST_IG_MEDIA_COMMENTS` using the media id.
- A clip goes through exactly ONE Instagram path: either our own queue (`schedule.py`, 18:00 trigger) or Buffer. Never both, or it posts twice.
  The 8 old clips are already on Instagram: only TikTok and YouTube were queued for them.
- Instagram only posts the user has approved, like every other channel.

### Covers on Buffer posts (2026-12-13)

- Buffer takes no cover image, only a frame: `buffer_post.py` sets `thumbnailOffset` = `drop_t` of the episode's `script.json` (the same frame as `media/<slug>-cover.jpg`),
  or 60% of the duration for old clips without `script.json` (soldier-cement-suno, bowl-flip, giant-chase). Instagram and TikTok only.
- YouTube: Buffer cannot set a thumbnail. Composio `YOUTUBE_UPDATE_THUMBNAIL` (videoId + public jpg URL) answers 403 "channel not verified": the YouTube channel needs phone verification at youtube.com/verify first.
  After that run it with the raw GitHub URL of `media/<slug>-cover.jpg` after each YouTube post.
- Cover set through the app for tatee-palm on TikTok was NOT possible via API (post was already sent before this change).

### YouTube thumbnails (2026-12-13)

- `buffer_post.py yt-thumb <slug>` calls Composio `YOUTUBE_UPDATE_THUMBNAIL` (video id from the ledger permalink, `media/<slug>-cover.jpg` via raw GitHub URL).
- **Works but flaky (user confirmed the cover was set on tatee-palm, 2026-12-13).** On tatee-palm (A-3s5FhY7t8) one call answered `successful: true` with thumbnail URLs, but repeating it answered "quota exceeded" or "channel not verified" for the same account.
  The `--account` value does not seem to pin the account reliably (the three Composio YouTube accounts are: Moneycraft Podcast, and two others that hit the YouTube quota).
  So: if a call fails with quota/not-verified, call again a few times; the sandbox cannot fetch i.ytimg.com, so ask the user to confirm in YouTube Studio; last resort is setting it by hand there.

### YouTube daily cap on Buffer (2026-12-15)

- Buffer's cap is 2 YouTube posts per **calendar day in Bangkok time**, counting sent and scheduled posts (not a rolling 24 h): a post at 00:00 counts for that day.
  On 2026-12-15 the medley (`twister-medley`, 16:9, `yt.json` type `regularVideo`) took the 07:00 slot, so the bowl-flip Short moved from 12-15 to 12-18 19:00.
