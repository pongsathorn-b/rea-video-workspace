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

## Rejected

(none yet)
