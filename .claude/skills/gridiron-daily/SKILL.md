---
name: gridiron-daily
description: Make and publish today's Gridiron Oddities YouTube Short end to end, with no one asking - pick a topic (this week's NFL news or the evergreen bank), fact-check it, write the script, render with the gridiron engine, QA, upload through Composio, log stats, commit. Also the weekly analytics review. Use when the daily scheduled task fires, or when asked for a new Gridiron Oddities episode, the channel's numbers, or the weekly report.
---

# Gridiron Oddities: daily episode

Claude owns this channel (handed over by the owner on 2026-12-15). KPI: views and subscribers. The owner does not know American football and
does not want to be asked; decide and ship. Read `gridiron/strategy.md` first (formulas from real data), then do every step below.
Reply to the owner in Thai; everything published (script, title, description, comment) is English.

## 0. Setup (fresh session)

`bash scripts/gridiron/setup.sh` (Piper + voice + ffmpeg + playwright). Composio: the environment proxy injects the key for
`connect.composio.dev`; use `scripts/gridiron/composio.py` (never write a key anywhere). Account: `gridiron/channel.json` `composio_account`.
Then `python3 scripts/gridiron/channel_setup.py`: it checks that `composio_account` really is our channel (saves `channel_id`) and, the first
time, uploads the banner and sets description/keywords. Exit 3 = wrong channel: upload nothing, tell the owner. Exit 2 = a YouTube quota error:
it has been transient before, so wait 5 minutes and retry (up to 3 times); only if it persists, commit the episode as "rendered"
(it is uploaded first next run) and tell the owner one line.
If the connection is missing or not ACTIVE (list it with `'{"toolkits":[{"name":"youtube","action":"list"}]}'`; toolkits are objects, a bare
string means "add" and creates a new pending link), make the episode anyway and give the owner a fresh link (`"action":"add"`).
Keep YouTube API calls few (one stats batch a day, no repeated reads): an upload costs ~1600 of the app's 10,000 daily units.

Check push access before any other work: `git push --dry-run origin HEAD:claude/vibrant-thompson-x11kww`. The repo is this channel's
memory: a run that uploads but cannot push makes the next run blind (it may repeat a topic). If push is refused, tell the owner in your
first line that the repository must be added to the scheduled task's sources, do the episode anyway, and end your reply with the commit
as a patch (`git format-patch -1 --stdout -- . ':(exclude)*timeline.json' ':(exclude)*voice_timing.json'`) so it can be saved later.

## 0b. Backlog first

If `gridiron/episodes.json` has an episode with status "rendered" and no `episodes/<ep>/upload.json` (made while YouTube was not connected),
and the connection is now active: rebuild it (`codefilm/films/gridiron/build.sh <ep>`, renders are deterministic), upload it, and count it
as today's episode (one upload per day; the next run makes the next one).

## 1. Feedback loop first: learn from what is already published (10 min)

The point of the daily run is not only to post: each clip must be better than the last because of what the numbers said.
1. `python3 scripts/gridiron/stats.py`: age-stamped views/likes/comments for every episode, YouTube Analytics (avg view %, avg view
   duration, subs gained, shares; lags 1-2 days) and, from 3 days old, the retention curve.
2. `python3 scripts/gridiron/analyze.py` -> `gridiron/insights.md`: every episode compared at the same age (score = log2 views / channel
   median), hook hold (% still watching at 3 s), the narration line that loses viewers fastest, feature values vs median, experiment state.
3. Read `insights.md`, `gridiron/learnings.md`, `gridiron/experiments.json` and `gridiron/review_gemini.md` (Gemini's weekly review,
   written by GitHub Actions on Mondays: a second opinion; correct it in learnings.md where the numbers say otherwise), then update `learnings.md` in your own words:
   - a clip with low hook hold: what was its first line/visual; a steep drop line: what was said/shown there (too slow? jargon? no picture change?);
   - a clip that beat the median (score >= +1): what is different about it (formula, hook, title, pace) -> a rule to test or reuse;
   - an experiment marked READY TO DECIDE: write the verdict (rule in experiments.json note), set status done + winner, start the next queued one.
   Only claim what the numbers show; with < 3 comparable episodes, write observations, not rules.
4. Decide today's levers from it: the formula that scores best (or least tested), the arm of the running experiment with the fewest
   episodes, and one concrete fix for the last clip's worst line (e.g. cut that beat shorter, change the picture, put the number earlier).
5. Hits and streaks (insights.md, "Hits and streaks"): a hit = 3x the channel median at the same age. After a hit, make the next
   5 episodes with its recipe (formula, hook form, first-frame look) and a new story each; after a run of flops change the idea,
   not the posting time (posting time, day, daily frequency and short breaks made no difference in the 3,098-Short study).
   Do not judge the format before ~10 episodes; 25+ episodes with no hit means change the format.
6. Mondays: a weekly entry in `gridiron/REPORT.md` (views and subs for the week, best/worst episode with why, what changed in learnings).

## 2. Pick today's topic (10 min)

1. News check, 2-3 WebSearch queries (standard mode) for the last 7 days: "NFL fined", "NFL rule controversy", "NFL viral moment", "NFL weird".
   A fresh story wins if it fits a strong formula (banned / fined / rule / celebration / money / unbelievable) and is confirmed by 2 outlets.
   Prefer stories most people have not heard: a famous story "everyone has heard 100 times" is a death sentence in the study.
2. Otherwise take the highest-weighted `idea` in `gridiron/topics.json` whose formula scores best in insights.md (or is least tested), not used in 60 days
   (check `episodes.json`). Add any good leads found while searching to topics.json.
3. Avoid: injury/tragedy bait, gambling promotion, mocking real people, anything you cannot confirm.

## 3. Fact-check (10 min)

Confirm every number, date, name and claim with >= 2 independent sources (Wikipedia + a news/league/SI/ESPN page). Write
`codefilm/films/gridiron/episodes/<ep>/sources.md` (claim -> links). Soften or drop what is not confirmed. No invented quotes.
Episode id: `epNNN-<slug>` (next number in episodes.json, hyphens only).

## 4. Script (`episodes/<ep>/script.json`), 24-35 s spoken

Copy the shape of `episodes/ep001-stickum/script.json`. 7-10 lines:
- Apply learnings.md best practice, today's experiment arm, and the fix decided in step 1.4. Record in meta.json:
  `experiment` {id, arm}, `hook_form` claim|question, `source_type` news|evergreen, `ending` loop|question, `lesson_applied` (one line).
- `headline` (top level, <= 42 chars, required by QA): the whole oddity in a few words, on screen from frame 0 until the hook line ends
  ("NFL fined him for a juice box", "NFL fined him $30,000 for a phone call"). Sound-off test: from frame 0 alone, with no sound,
  a non-fan must see what happened and why it is strange. A study of 3,098 Shorts (gridiron/research/1k-wall.md) found ~1 in 10
  Shorts stuck at ~1,000 views: the first test audience swipes away when the first second does not explain itself. EP1-EP4 all
  stalled at ~1K with a dim icon and no text in frame 0; the engine now starts the first shot fully formed with the headline.
- The hook's picture is the strange thing itself (the juice box, the phone, the player's face), never a setup shot (a stadium, a date).
  Put the craziest moment first and explain it after.
- `hook` (<= 2.8 s): the payoff as a claim (or a question, if that is today's arm), the title's idea ("This NFL player was so good, they banned his glue."). Its scene shows the object.
- setup -> escalation (numbers!) -> twist/consequence -> a last line that flows back into the hook when the video loops ("All because...").
- Numbers as digits in `text` and as words in `say` ("13" / "thirteen"). `hot` lists key words (numbers are hot automatically).
- One scene per line, or `scenes` with `"from": "<word>"` to cut inside a long line: cut every 1.5-3 s (QA warns > 4.2 s).
- Scenes (`codefilm/films/gridiron/scenes.js`): `object` {icon: cleat helmet jersey trophy ball flag whistle phone money clock camera house car
  hospital gavel mic tv jar, label, sub, number, color}, `bignum` {value, label, sub, icon, color}, `rule` {title, text, stamp, stamp_at},
  `scoreboard` {date, teams[{abbr,name,score,color}], clock, period}, `play` {kind pass|run|kick, td_at, endzone, score}, `timeline` {items[{year,label}]},
  `quote` {text, who} (real quotes only), `versus` {left, right, winner}, `tv` {screen game|static|movie|text}, `city`, `switchboard` {crash_at},
  `footage`/`photo` {asset, zoom, focus, focus_y, full, label, fallback} for real media (below).
- `fx` on words: stamp {text}, flash, shake, touchdown {text}, money, static. `sfx`: whistle, ding, scratch, riser, boom, crowd, drop {until}, ring {until}.
- `mood`: tension | mystery | wholesome | funny | hype.
- Keep labels short (<= 20 chars) and anything big out of y 900-1080 (captions live there).

Real media (default since 2026-12-15; quality matters): use real, free-licensed photos/footage in at least 2 shots whenever the
story has them, drawn scenes for the rest. `tools/find_media.py` (run from `codefilm/films/gridiron`):
1. `python3 tools/find_media.py search <ep> "<query>"`: Wikimedia Commons first (modern NFL: star players, real games, stadiums,
   up to 3840 px; the environment's Wikimedia token makes it work, a 401 means the token expired: tell the owner, carry on with LoC),
   then Library of Congress (public domain, TIFF scan masters 5000-8000 px: zoom
   2-3x on a face stays sharp; mostly 1900s-1960s football, NFL players of the 1930s-60s, stadiums by Carol Highsmith) + Openverse
   (CC BY / BY-SA / CC0 Flickr photos, 1024 px: wide shots only, no deep zoom). Read the numbered contact sheet it writes.
   Try 2-4 queries (player name, team + decade, stadium, "football 1920s"). Openverse allows only a few anonymous searches a day
   from this IP: if it says 429, carry on with LoC.
2. `python3 tools/find_media.py pick <ep> <query-slug> <n> <asset_id> [--focus 0.5]`: writes media.json with licence, author and
   source (LoC masters ~40 s each to download; 2-4 photos per episode).
3. Real NFL game film of the 1940s-60s (Universal Newsreels, public domain): `search <ep> "football Rams" --src archive`
   (the desc says which story of the reel is football, usually the last), then `strip <ep> <slug> <n> --from <s> --to <s>`
   (20 timestamped frames; read it to find the game), then `pick <ep> <slug> <n> <id> --in <s> --dur <s>` (only those seconds
   are downloaded). 640x480 film: use the normal 1120 px band, not `full`. Only that era: never as "the 2024 game".
4. Public-domain video you found yourself (DVIDS military pages: the HTML has a d34w7g4gy10iej.cloudfront.net .mp4 link):
   `python3 tools/find_media.py video <ep> <id> <mp4> --source <page> --author "..." [--in s --dur s]`.
5. Scene: `{"type": "photo", "asset": "<id>", "zoom": [1.0, 1.15], "focus": 0.5, "focus_y": 0.3, "full": true}` (`focus`/`focus_y`
   = the point to keep in frame, 0..1; `full` fills the whole 1080x1920 frame instead of the 1120 px band; a punch-in on a face:
   `"zoom": [2.2, 2.6]` with focus on the face, only on LoC masters). Always set `fallback` (a drawn scene) in case a fetch fails.
Picking a photo that fits (read each candidate's desc/tags/date printed by `search`, not only the thumbnail):
- the photo's own record must name the person the line names (title, description or categories). Same jersey number or
  "looks like him" is not enough. No photo of the right person -> a drawn scene, or a line that does not name him.
- same team and, for a specific game, the same game or at least the same season; the opponent in the photo must not
  contradict the story (a Chiefs-Bills story over a Chiefs-Commanders photo is fine only for a line about Mahomes himself).
- same era: a line about 1982 over a 2026 photo needs an on-screen `label` saying what it really is ("FOXBORO TODAY");
  a 1920s college game is "football in the 1920s", never "the 1925 Bears".
- the subject stays in the vertical crop for the whole shot (set `focus`/`focus_y`); nothing in the frame mocks, injures or
  embarrasses a real person; no minors as the subject; no sponsor or logo as the point of the shot.
In script.json list every real person the episode names in `"people": ["Patrick Mahomes", ...]` and the teams in
`"teams": ["Chiefs", ...]`, and give every photo/footage scene `"shows"`: what is really in the picture
("Mahomes under center, Chiefs at Washington, Oct 2021"). Credits: BY / BY-SA need the author + licence + link in the description (credits.txt; qa.py checks). Do not retry 429s in a loop.
Never use NFL broadcast footage, NFL Films, team logos as the subject, or anything not clearly free.

## 5. Build + look (10 min)

The first still of the sheet is frame 0: cover the captions with your hand and ask the sound-off question. If it fails, fix the
headline or the hook picture before anything else.

`codefilm/films/gridiron/build.sh <ep> --stills` then Read `episodes/<ep>/out/stills_sheet.jpg`: text inside the green box, nothing under the
captions, labels not clipped, every scene says what the narration says. Fix and repeat. Then `codefilm/films/gridiron/build.sh <ep>`
(full render + `tools/qa.py`). QA must PASS; read `out/qa_sheet.jpg` once more.

Real media: `build.sh --stills` also runs `tools/media_fit.py` (automatic checks: a name said over a photo whose record does
not have it, a year said over a photo from another era without a label) and writes `out/fit_sheet.jpg`: for every real shot,
its frames at start / middle / end after the crop, next to what is said, `shows` and the photo's record. Read it and write
`episodes/<ep>/media_review.json` from the printed skeleton: per shot `ok` true/false + `why` (right person, team, era, thing?
subject in frame the whole shot? anything that contradicts the line or that a fan would call out?). Be strict: when unsure,
ok:false and change the shot. qa.py blocks the upload when the review is missing, stale (shots changed after it) or has an
ok:false; the full build stops on an automatic FAIL.

## 6. Metadata (`episodes/<ep>/meta.json`)

Like ep001: title <= 60 chars, curiosity + superlative, no hashtags in the title; description = 1-2 sentences, a question, subscribe line,
credits from `credits.txt` if any, `#shorts #nfl #football` + 1-2 tags; tags list; categoryId "17"; `first_comment` = an extra true fact;
`topic_formula`; `hook`; plus the step-4 fields (experiment, hook_form, source_type, ending, lesson_applied).

## 7. Queue + publish

Episodes go through a queue so the channel keeps posting when no Claude session runs (GitHub Actions `gridiron.yml`, 10:47 UTC daily,
publishes the next queued episode and, if the queue is empty, has Gemini make one: `scripts/gridiron/gemini_episode.py`).
1. `python3 scripts/gridiron/publish_next.py add <ep> --by claude` (checks script/meta/sources and a current media review; ledger status "queued").
2. `python3 scripts/gridiron/publish_next.py publish`: builds and uploads the oldest queued episode unless something was uploaded in the last
   12 h (exit 10 = skipped, fine; 11 = queue empty; 12 = YouTube quota exhausted, the episode stays queued and goes up next run;
   1 = failed: report one line to the owner). This run starts at 08:21 UTC, right after the quota resets (08:00 UTC): Composio's
   shared Google project runs out of uploads late in the UTC day. It retries quota errors and writes upload.json
   and the ledger. Never upload the same episode twice (upload.json exists = done). Every video stays `selfDeclaredMadeForKids: false`.
3. Keep a buffer: if `publish_next.py status` shows fewer than 3 queued after publishing, make one more episode (steps 2-6) and `add` it
   (at most 2 episodes per run). A Claude-made buffer means a lapse in Claude runs is covered by Claude-quality clips before Gemini takes over.
4. Gemini episodes (`made_by: gemini` in the ledger) are a different maker: analyze.py reports `maker` as a feature. When you review the
   numbers, compare them and fix the Gemini prompt (`gemini_episode.py` `write_episode`) where its clips do worse.

## 8. Log + commit

Add/update the entry in `gridiron/episodes.json` (id, date, title, topic, formula, mood, media, duration, status, video_id); mark the topic
`done` in topics.json. Commit learnings.md, insights.md, experiments.json too: they are the memory of the next run. Commit `episodes/<ep>/` (script, sources, meta, timeline, voice_timing, credits, upload.json; out/ and assets/ are
gitignored) + gridiron/*.json + REPORT.md, push to the working branch. Final message to the owner (Thai, 3-4 lines): what was posted (link), how
yesterday's clips did (views, avg %), what you learned and changed today because of it.
