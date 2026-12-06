#!/usr/bin/env python3
"""Choose the object and viral story mode for each day and write the plan into daily/episodes.json.

  python3 scripts/daily/pick.py --start 2026-12-07 --days 7      # plan a week (idempotent: planned days are kept)
  python3 scripts/daily/pick.py --start 2026-12-07 --days 7 --dry

Selection hierarchy:
  1. Viewer Request Priority (Comment-to-Video flywheel): if daily/requests.json has an unused matched
     viewer request for an approved object not on cooldown, schedule it with mode='request' + requester handle!
  2. Cooldown + Category Streak + Learned Weights (score.py): pick category via softmax(score) + explore%,
     then pick unused or top-tag-affinity object inside that category.
  3. Automatic Story Mode assignment:
     - unbreakable objects -> mode='unbreakable' (steel blade shatters -> Plasma Blade climax!)
     - cake_eligible objects -> ~18% surprise chance of mode='cake' ("Is This Real or Cake?!")
     - otherwise -> mode='standard' (with Real-World Scale Fact + Chef Chop reaction)
"""
import argparse, os, random, datetime as dt
from common import DAILY, ledger, catalogue, config, load, save, LEDGER, WEIGHTS, day, seed_for, now_utc

REQUESTS = os.path.join(DAILY, 'requests.json')


def weighted(rnd, items):
    total = sum(w for _, w in items)
    x = rnd.random() * total
    for k, w in items:
        x -= w
        if x <= 0:
            return k
    return items[-1][0]


def choose_mode(rnd, obj_entry, weights, past_modes):
    if obj_entry.get('unbreakable'):
        return 'unbreakable', 'unbreakable object -> steel shatter + plasma blade mode'
    # never run cake twist two days in a row; keep it a genuine surprise (~18%, boosted slightly if cake outperforms)
    if obj_entry.get('cake_eligible') and (not past_modes or past_modes[-1] != 'cake'):
        mode_w = (weights or {}).get('modes', {})
        cake_prob = min(0.32, max(0.14, 0.18 + 0.08 * mode_w.get('cake', 0.0)))
        if rnd.random() < cake_prob:
            return 'cake', f'surprise plot twist ({cake_prob:.0%} cake_eligible chance)'
    return 'standard', 'standard escalating slice + scale fact'


def pick_day(date, episodes, cat, cfg, weights, reqs=None):
    rnd = random.Random(seed_for(date))
    approved = [o for o in cat['objects'] if o.get('approved')]
    approved_map = {o['id']: o for o in approved}
    past = sorted((e for e in episodes if e['date'] < date), key=lambda e: e['date'])
    last_used = {e['obj']: e['date'] for e in past}
    past_modes = [e.get('mode', 'standard') for e in past[-3:]]
    cd = cfg['cooldown_days']
    why = []

    # 1. Check Comment-to-Video viewer requests first (at most 2 request episodes per 5 days to keep variety)
    recent_reqs = sum(1 for m in past_modes if m == 'request')
    if reqs and recent_reqs < 2:
        for r in reqs.get('matched', []):
            if r.get('used'):
                continue
            oid = r.get('obj')
            if oid not in approved_map:
                continue
            if oid in last_used and (day(date) - day(last_used[oid])).days <= cd:
                continue
            chosen = approved_map[oid]
            r['used'] = True
            r['scheduled_date'] = date
            why.append(f'viewer request by {r["author"]} ({r.get("likes", 0)} likes): "{r.get("text", "")[:60]}"')
            mode = 'unbreakable' if chosen.get('unbreakable') else 'request'
            return {
                'date': date, 'obj': chosen['id'], 'category': chosen['category'], 'seed': seed_for(date),
                'mode': mode, 'requester': r['author'], 'scale_fact': chosen.get('scale_fact', ''),
                'status': 'planned', 'planned_at': now_utc(), 'why': why,
            }

    # 2. Normal weighted pool selection
    fresh = [o for o in approved if o['id'] not in last_used or (day(date) - day(last_used[o['id']])).days > cd]
    if fresh:
        pool = fresh
    else:
        pool = sorted(approved, key=lambda o: last_used.get(o['id'], ''))[: max(1, len(approved) // 2)]
        why.append(f'every object was used in the last {cd} days: picking among oldest')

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
               + (' (learned)' if w else ' (equal: no audience data yet)'))

    tag_score = (weights or {}).get('tags', {})
    def affinity(o):
        return sum(tag_score.get(t, 0.0) for t in o['tags']) / max(1, len(o['tags']))

    in_cat = [o for o in pool if o['category'] == category]
    # avoid running unbreakable objects two days in a row when non-unbreakable objects exist in the category
    if past_modes and past_modes[-1] == 'unbreakable':
        non_unb = [o for o in in_cat if not o.get('unbreakable')]
        if non_unb:
            in_cat = non_unb
    # prioritize never-used viral-tagged objects first, then tag affinity
    in_cat.sort(key=lambda o: (o['id'] in last_used, 'viral' not in o['tags'], -affinity(o), rnd.random()))
    chosen = in_cat[0]
    why.append(f'{chosen["id"]}: ' + ('never used' if chosen['id'] not in last_used else f'last used {last_used[chosen["id"]]}')
               + (f', tag score {affinity(chosen):+.2f}' if tag_score else ''))
    mode, mode_why = choose_mode(rnd, chosen, weights, past_modes)
    why.append(mode_why)
    return {
        'date': date, 'obj': chosen['id'], 'category': category, 'seed': seed_for(date),
        'mode': mode, 'scale_fact': chosen.get('scale_fact', ''),
        'status': 'planned', 'planned_at': now_utc(), 'why': why,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', default=(dt.date.today() + dt.timedelta(days=1)).isoformat())
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    led, cat, cfg, weights = ledger(), catalogue(), config(), load(WEIGHTS)
    reqs = load(REQUESTS)
    out = []
    for i in range(a.days):
        date = (day(a.start) + dt.timedelta(days=i)).isoformat()
        e = next((x for x in led['episodes'] if x['date'] == date), None)
        if e is None:
            e = pick_day(date, led['episodes'], cat, cfg, weights, reqs)
            led['episodes'].append(e)
            led['episodes'].sort(key=lambda x: x['date'])
            new = True
        else:
            new = False
        out.append(e)
        print(f"{date}  {e['obj']:<12} {e['category']:<10} mode={e.get('mode', 'standard'):<11} {'NEW ' if new else 'kept'}  " + ' | '.join(e.get('why', [])))
    if not a.dry:
        save(LEDGER, led)
        if reqs is not None:
            save(REQUESTS, reqs)
    print('DATES=' + ','.join(e['date'] for e in out if e['status'] in ('planned', 'failed')))


if __name__ == '__main__':
    main()
