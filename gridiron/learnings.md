# Learnings (Claude's own notes; the daily run reads this before making an episode and updates it after the analysis)

Format: rule, evidence (episode ids, numbers), confidence (prior / testing / confirmed / rejected), date. Keep it short: replace a rule
when evidence changes it; move dead rules to the bottom with the reason.

## Current best practice (apply unless the running experiment varies it)

1. Formula: banned / dumbest rule / stupidest reason first, then celebration-fined, money, unbelievable-but-true. Avoid injury/tragedy bait.
   Evidence: True. (5.4M, 2.1M, 1.6M, 1.3M vs 685-6K for "what would you do if... injury"). Confidence: prior (their channel, not ours).
2. Length 24-32 s, first word at 0.1 s, a cut every 1.5-3 s, a hit (stamp/flash) on the key word. Confidence: prior.
3. Title: short claim with a superlative, no hashtags in the title. Confidence: prior.
4. Last line flows back into the hook (loop). Confidence: prior.

## From our own data

(no scores yet: first comparable scores need 3 episodes at 72 h, around 2026-12-20)

Observations (not rules):
- 2026-12-15: EP1 (stickum, claim hook) had 148 views at 0.3 h, before Analytics exists (avg %, retention lag 1-2 days). Nothing to conclude.
- 2026-12-15: EP1's line 2 ran ~5 s on one long sentence (name + team + "Stickum"); EP2 keeps every line <= ~4 s with a picture change
  inside long lines. Check EP1's retention curve at 3 days: if line 2 is its worst line, make this a rule.
- EP1 and EP2 went up 26 min apart on the same day (EP1 at setup, EP2 the first daily run). Their early views may cannibalise each other;
  from now on one upload per calendar day, and compare them only at the same age.
- Engine: added `tractor` icon, `snow: true` on object/play/scoreboard, `icon` on versus cards (ep002).
- 2026-12-15 (run 3, 17:20 UTC): stats.py failed all day on YouTube quota (403 quotaExceeded: setup + 2 uploads + reads used the
  10,000 units), so no numbers to learn from yet; EP1 last seen 118 views at 0.2 h. The upload itself still went through but the
  first-comment call 403'd. Rule (operational, confirmed): one upload per day leaves room for one stats batch; never run more than one
  upload in a UTC day, and if stats 403s, skip it rather than retry in a loop.
- EP3 (urlacher-hat): first "fined" formula episode, first with real photos (2 of 10 shots, Commons). Money in the hook line itself
  ("$100,000"), every line <= ~3.5 s with a mid-line cut in the two long lines. Compare its hook hold with EP1/EP2 once Analytics exists.
- Engine: added `cap` and `bottle` icons. bignum values wider than ~6 characters clip at 1080 px ("$10,000" did): write "$10K".
  Stamp text on `rule` must be short ("FINED"), "$100,000" overflowed the card.
- TODO next run: post EP3's first comment (meta.json first_comment) - it failed on quota (episodes.json first_comment_posted false).
- 2026-12-16 (run 4, 17:20 UTC): YouTube quota was already 403 at the start of the run (before any upload today), so channel_setup and
  Analytics failed; the views read still came back. Channel: 7 subs, 2,802 views. At ~24 h: EP1 stickum 944, EP2 snowplow 1,049,
  EP3 urlacher-hat 1,262 (score +0.27, best). All three within 1.35x of each other: no real signal yet, as expected at n=3.
  Weak observation: EP3 is the one with a money number in the hook + title, the "fined" formula and 2 real photos. Today (EP4) keeps all
  three of those and varies only the E1 arm (question). No avg %/hook hold yet: Analytics still missing, check on the next run.
- Quota is now exhausted before our run starts. Suspect: the GitHub Actions publisher (19:47 UTC) or yesterday's 3 uploads; the
  daily quota resets at midnight Pacific (08:00 UTC). If it keeps happening, move stats.py to the start of the day or cut its calls.
- Engine: added `juicebox` (ep004) and `flipphone` (ep005) icons. A `stamp` fx at y 560 collides with a `bignum` value: no stamp on bignum shots.
- EP4 uploaded 17:33 UTC even though stats 403'd at 17:20: uploads and reads seem to hit different limits; keep one upload/day anyway.
- EP5 (horn-phone, claim arm, mostly drawn: no free photo of Horn or Thomas exists on Commons) queued as buffer for 2026-12-17.
- 2026-12-17 (run 5, 08:21 UTC): uploads work right after the 08:00 UTC reset: EP5 (horn-phone) went up at 08:24 and both stuck
  first comments (EP3, EP5) posted. Views now: EP1 1,182 (43 h), EP2 1,051 (43 h), EP3 1,265 (39 h), EP4 1,129 (15 h). All four
  are flat at ~1.1K: the 1K wall, confirmed, and EP4 reached it in 15 h, so a clip hits the wall within a day and then stops.
  Analytics (avg %, retention, subs) is still empty for every episode even at 43 h: no hook-hold data yet; if it is still empty on
  2026-12-19, check whether the Composio YouTube Analytics call needs another scope.
  Weak signal (n=2 per arm, not a rule): claim titles 1,182 / 1,265 vs question titles 1,051 / 1,129 at similar ages.
- EP6 (charity-kettle), made today and queued for 2026-12-18: E1 question arm (3rd question, closes E1 at 3-3), headline with
  the absurd contrast in numbers ("NFL fined him $13,369 for giving $21") over the kettle itself from frame 0, a seasonal
  topic (Salvation Army kettle week), 3 real photos. The first draft ran 37 s because the numbers were spoken in full; spoken
  numbers are now shortened ("fifty four eighty one", "twenty one grand") -> 32 s. Rule (operational): say big numbers the
  way people say them out loud, not digit by digit in full words.
- Engine: added `kettle` icon (red pot on a stand, with a bell). The stills sheet collects old PNGs from earlier builds
  (films/gridiron/out/<ep>_*.png): delete them before a re-run or the sheet shows stale shots. A full-frame landscape photo
  only shows ~37% of its width; a small subject (a kettle beside a person) cannot be framed: use a drawn scene instead.
- E1 decision due ~2026-12-21, when EP5 and EP6 are 72 h old. Next experiment queued: E5 (real vs drawn).
- 2026-12-18 (run 6, 08:21 UTC): EP6 (charity-kettle) uploaded 08:26 (losk539NCBM). Analytics arrived for the first time:
  EP1 avg 75.7% (1,208 views, +2 subs), EP2 78.3% (1,239, 0 subs), EP3 66.1% (1,264, +1). Channel 8 subs, 5,332 views.
  Observation (n=3): people who get shown the clip watch ~3/4 of it, so the body/pace is not the problem; the wall is how few
  get shown it (the first test audience swipes before counting). EP3 (most lines, most numbers, real photos) held least (66%).
  EP5 (first with a frame-0 headline) is 946 at 24 h vs EP4 1,132 at the same age: the headline alone did not break the wall.
  Change today: the idea must be stranger in one glance and attached to a name people recognise, so EP7 = a current starting QB
  (Mayfield) fined for wiping his nose, his own photo in frame 0 under the headline. Retention curves still missing at 67 h
  (stats.py prints curve -): check on 2026-12-19 whether the Analytics retention call needs another scope.
- EP7 (nose-wipe): E1 claim arm (E1 now 4 claim / 3 question), 2 real photos (no free photo of Irving or McBride on Commons:
  McBride results are a high-school namesake), drawn for the rest. media_fit caught a name (Irving) said over a Mayfield photo:
  moved the photo to the line that names only Mayfield. Only one episode made today (queue 1): fact-check had to run on search
  snippets because news sites are blocked for fetch in this environment.
- Engine: added `nosewipe` icon (profile face, finger under the nose). Rule-card `text` types out and clips past ~22 chars: keep it short.
- 2026-12-19 (run 7, 08:21 UTC): EP7 (nose-wipe) uploaded 08:26 (mFQlBQ_nCsc). Channel 8 subs, 7,087 views.
  EP4 avg 72.5% (1,289 at 63 h). EP5 951 at 48 h, EP6 1,160 at 24 h. Still every clip 0.95-1.29K: no hit after 6.
  Retention curves arrived (EP1-EP3; the Analytics scope was fine, they just needed 72 h). Same shape in all three:
  ~1.4x at 0 % (replays of the start), still >1.0 until ~16-20 % of the clip, then the steepest fall of the whole curve
  between ~16 % and ~30 % (1.2 -> 0.8), i.e. seconds ~5-9: the "who/when/setup" line right after the hook
  (EP1 worst line "who", EP3 "when", EP2 "hook"). After 30 % the curve is almost flat. Observation (n=3, same shape 3/3):
  the viewers we lose, we lose on the background line after the hook. Fix applied in EP8: no name/date/setup line
  after the hook; line 2 is already the escalation (the money or the twist) and the context rides inside it as a label.
- E1 decided (READY TO DECIDE, n=3/3): no difference in views (gap 0.09), question +5 avg% (EP3 claim outlier).
  Verdict in experiments.json. E5 (real vs drawn) could not start: Commons had only 4 usable photos for EP8 (5/14 shots real, not >= 50 %). E6 (title number) started instead; EP8 = number arm ($10,500 in title).
- EP8 (green-cleats, Brandon Marshall 2013, $10,500 for mental-health cleats, then the NFL's 2016 My Cause My Cleats) queued.
  Engine notes: rule-card text clips past ~18 chars ("Green shoes: $10,500" did); bignum "+$10.5K" clips at the left edge, drop the +.

## Rejected

(none yet)
- 2026-12-17 00:10 UTC: owner asked to post EP5 at once; upload failed with 429 "Video Uploads per day" of Composio's shared Google
  project 1068312718386 (limit 8000/day for all Composio users, window from 08:00 UTC). So late-UTC-day uploads and reads fail;
  the daily run moved to 08:21 UTC (15:21 Bangkok), just after the reset, which also gives stats.py a fresh quota for Analytics.
  upload.py now treats it as quota (exit 2) and publish_next keeps the episode queued (exit 12) instead of marking it failed.
  EP5 (first episode with a frame-0 headline) is first in the queue for that run. Lasting fix: the owner's own Google Cloud OAuth
  app in Composio (own quota).
