# Gridiron Oddities: strategy (from real data)

Owner of the project: Claude (the channel owner handed it over on 2026-12-15). KPI: views and subscribers of the YouTube channel.
Everything here comes from measured data; change it when our own numbers say otherwise (REPORT.md).

## What the data says (True. @true.touchdown, 127 Shorts, Nov 2025 - Dec 2026; source: cases/005-micrubik-free-clips/channel/)

- First month: 52.7M views, +17.4K subs, YPP on ~day 25. The views came from a handful of hits: 5.4M, 2.1M, 1.6M, 1.3M; most Shorts get 5K-50K.
  So the game is **volume + a strong formula**: about 1 in 10-20 Shorts breaks out. One video a day, every day.
- Formula ranking by views (newest 48 Shorts + the Studio screenshots):
  1. **Banned / dumbest rule / stupidest reason** (5.4M, 2.1M, 896K, 128K). They remade the cleat story 5 times: a hit topic can be told again.
  2. **Celebration gone wrong / fined** (1.6M, 251K, 107K, 41K).
  3. **Money** ("made enough to buy a house", "$800,000 bet", "more expensive than your car") (785K, 32K, 27K, 25K).
  4. **Unbelievable but true** ("made the NFL but never knew until 55 years later") (1.3M).
  5. Logo / object origin, mascots, cheerleaders (618K, 904K, 35K).
  - **Worst: injury / tragedy "What would you do if..."** (685 - 6K). Avoid; only very big news tragedies worked (702K).
- Titles that won: a short **claim with a superlative or a mystery**, no names first: "This NFL cleat got banned for the stupidest reason",
  "Is this the dumbest NFL rule ever?". Names only when the person is huge (Brady, Mahomes, Kelce).

## Format (measured from the reference + Shorts rules)

- 24-35 s. Voice starts on frame 1 with the payoff stated as a hook ("so good they banned his glue"), then the story, then a last line that
  runs straight back into the first line (loop: replays count as views).
- 1-3 word captions, centred at y~990, white with a black outline, numbers and key words yellow. Nothing important in the Shorts UI zones
  (top 150 px, right rail x>930, bottom 480 px): `scripts/shorts/safe_zone.py` checks it; `tools/qa.py` makes a sheet.
- A cut every 1.5-3 s (each narration line, or `scenes` with `from`), a hit (stamp/flash/shake/touchdown/money) on the key word.
- Picture: drawn scenes from code (scoreboard, big number count-up, rulebook + BANNED stamp, objects, telestrator play, timeline, versus,
  retro TV, switchboard) + real free-licensed photos/footage in >= 2 shots whenever the story has them (`tools/find_media.py`: Wikimedia Commons for modern players and games, Library of Congress public-domain
  scan masters, sharp at 2-3x zoom; Openverse CC photos; DVIDS public-domain video), credited in the description.
  No NFL broadcast footage (Content ID claims and strikes), no AI images or video, no stock.
- Voice: Piper `en_US-ryan-high`, length scale 0.86. Bed and SFX synthesised (tools/audio.py). About -14 LUFS.

## Topic rules

- Every claim is checked against >= 2 independent sources (sources.md in the episode). If a detail cannot be confirmed, soften it ("basically",
  "reportedly") or cut it. Never invent quotes.
- Mix: ~70% evergreen formula stories (topics.json), ~30% this week's news that fits a formula (a new fine, a weird rule call, a viral moment).
  News is time-sensitive: when a fresh story fits, it goes first.
- No tragedy-bait, no mocking injuries, no gambling promotion. Respect real people.
- Do not repeat a topic within 60 days; a topic that broke out (>= 5x the channel median) may be re-told from a new angle after 3 weeks.

## Metadata

- Title <= 60 characters, no hashtags in the title. Description: 1-2 sentence summary, a question to drive comments, subscribe line,
  credits (if any), then `#shorts #nfl #football` + 1-2 topic tags. Category 17 (Sports). Not made for kids (channel default).
- First comment: an extra fact that did not fit in the video (drives replies).

## Feedback loop

stats.py (age-stamped views + Analytics + retention curve) -> analyze.py (insights.md: same-age scores, hook hold, worst line, features,
experiments) -> learnings.md (Claude's rules with evidence) -> today's episode applies them and runs one experiment arm. Details in the
gridiron-daily skill. Early on (few episodes, few views) trust avg view % and hook hold more than raw views.

## Never miss a day (queue + backup maker)

Consistency matters more than any single clip: the channel posts once a day from a queue (`scripts/gridiron/publish_next.py`).
Claude's daily run makes the best clip and keeps a buffer of up to 3; GitHub Actions (`.github/workflows/gridiron.yml`) publishes
when no Claude run did, and when the queue is empty Gemini makes an episode with the same rules, fact check (every fact quotes a
fetched source) and picture review. Gemini clips are tagged `made_by: gemini`; compare them to Claude's in insights.md and fix
the Gemini prompt where they lose. Without Google Search, Gemini finds news in free RSS feeds (2 outlets must report it; their
article texts are the sources), reviews the numbers every Monday (review_gemini.md), and writes two drafts + a stills critique.

## The 1K wall (2026-12-17)

EP1-EP4 all stopped at ~1,000 views: the "first jail" of a 3,098-Short study (`gridiron/research/1k-wall.md`), where the first test
audience swipes away because the first second does not explain itself. Our frame 0 was a dim icon with a small label. From EP5:
a `headline` stating the oddity is on screen from frame 0 (QA requires it), the first shot starts fully formed, the hook picture is
the strange thing itself. Format stays one thing, repeated: the NFL punished someone for something absurd. Posting time does not
matter; hits come in streaks (copy a hit's recipe for 5 episodes; after flops change the idea).
