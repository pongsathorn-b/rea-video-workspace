#!/usr/bin/env python3
"""Choose the object of each day and write the plan into daily/episodes.json.

  python3 scripts/daily/pick.py --start 2026-12-07 --days 7      # plan a week (idempotent: planned days are kept)
  python3 scripts/daily/pick.py --start 2026-12-07 --days 7 --dry  # show what would be picked

How a day is chosen (every choice is written to the episode's `why`, so it can be checked):
  1. Candidates: approved objects (daily/catalogue.json) not used in the last `cooldown_days`.
     If every object was used recently, the ones used longest ago.
  2. Category: drawn with the weights in daily/weights.json (written by score.py from how past videos did;
     equal weights until there is data). A share `explore` is always spread over every category, so a
     category that started badly still gets tried again. Never more than `max_category_streak` days in a row
     of the same category.
  3. Object inside the category: never-used first, then the one whose tags did best (tag scores from score.py).
  4. Ties are broken by a random draw seeded with the date: the same date always gives the same pick.
"""
import argparse, math, random, datetime as dt
from common import ledger, catalogue, config, load, save, LEDGER, WEIGHTS, day, seed_for, now_utc


def weighted(rnd, items):
    total = sum(w for _, w in items)
    x = rnd.random() * total
    for k, w in items:
        x -= w
        if x <= 0:
            return k
    return items[-1][0]


def pick_day(date, episodes, cat, cfg, weights):
    rnd = random.Random(seed_for(date))
    approved = [o for o in cat['objects'] if o.get('approved')]
    past = sorted((e for e in episodes if e['date'] < date), key=lambda e: e['date'])
    last_used = {}
    for e in past:
        last_used[e['obj']] = e['date']
    why = []

    cd = cfg['cooldown_days']
    fresh = [o for o in approved if o['id'] not in last_used or (day(date) - day(last_used[o['id']])).days > cd]
    if fresh:
        pool = fresh
    else:      # everything was used recently: take the half used longest ago
        pool = sorted(approved, key=lambda o: last_used.get(o['id'], ''))[: max(1, len(approved) // 2)]
        why.append(f'every object was used in the last {cd} days: picking among the ones used longest ago')

    cats = sorted({o['category'] for o in pool})
    streak = cfg['max_category_streak']
    recent = [e['category'] for e in past[-streak:]]
    if len(recent) == streak and len(set(recent)) == 1 and len(cats) > 1 and recent[0] in cats:
        cats.remove(recent[0])
        why.append(f'"{recent[0]}" ran {streak} days in a row: skipped today')

    w = (weights or {}).get('categories', {})
    explore = cfg['explore']
    learned = [(c, w.get(c, 1.0 / len(cats))) for c in cats]
    s = sum(x for _, x in learned) or 1.0
    mix = [(c, (1 - explore) * x / s + explore / len(cats)) for c, x in learned]
    category = weighted(rnd, mix)
    why.append('category ' + category + ' drawn from ' + ', '.join(f'{c} {p:.0%}' for c, p in mix)
               + (' (learned from past videos)' if w else ' (equal: no audience data yet)'))

    tag_score = (weights or {}).get('tags', {})
    def affinity(o):
        return sum(tag_score.get(t, 0.0) for t in o['tags']) / max(1, len(o['tags']))
    in_cat = [o for o in pool if o['category'] == category]
    in_cat.sort(key=lambda o: (o['id'] in last_used, -affinity(o), rnd.random()))
    chosen = in_cat[0]
    why.append(f'{chosen["id"]}: ' + ('never used' if chosen['id'] not in last_used else f'last used {last_used[chosen["id"]]}')
               + (f', tag score {affinity(chosen):+.2f}' if tag_score else ''))
    return {'date': date, 'obj': chosen['id'], 'category': category, 'seed': seed_for(date),
            'status': 'planned', 'planned_at': now_utc(), 'why': why}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', default=(dt.date.today() + dt.timedelta(days=1)).isoformat())
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    led, cat, cfg, weights = ledger(), catalogue(), config(), load(WEIGHTS)
    out = []
    for i in range(a.days):
        date = (day(a.start) + dt.timedelta(days=i)).isoformat()
        e = next((x for x in led['episodes'] if x['date'] == date), None)
        if e is None:
            e = pick_day(date, led['episodes'], cat, cfg, weights)
            led['episodes'].append(e)
            led['episodes'].sort(key=lambda x: x['date'])
            new = True
        else:
            new = False
        out.append(e)
        print(f"{date}  {e['obj']:<11} {e['category']:<10} seed {e['seed']:<7} {'NEW ' if new else 'kept'}  " + ' | '.join(e.get('why', [])))
    if not a.dry:
        save(LEDGER, led)
    # for GitHub Actions: the dates to render, as JSON
    print('DATES=' + ','.join(e['date'] for e in out if e['status'] in ('planned', 'failed')))


if __name__ == '__main__':
    main()
