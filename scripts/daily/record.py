#!/usr/bin/env python3
"""Write render results (and approvals) into daily/episodes.json.

  python3 scripts/daily/record.py <results dir> <preset>     after the render jobs: rendered / failed (+ release tag)
  python3 scripts/daily/record.py --approve <preset>        after a person approved: rendered -> approved
Test renders (preset other than daily) never change a day's status: they only note the check.
"""
import glob, json, os, sys
from common import ledger, save, LEDGER, now_utc

led = ledger()
if sys.argv[1] == '--approve':
    preset = sys.argv[2]
    for e in led['episodes']:
        if preset == 'daily' and e['status'] == 'rendered':
            e['status'] = 'approved'; e['approved_at'] = now_utc()
            print('APPROVED', e['date'], e['obj'])
else:
    rdir, preset = sys.argv[1:3]
    for f in sorted(glob.glob(os.path.join(rdir, 'result-*.json'))):
        r = json.load(open(f))
        e = next((x for x in led['episodes'] if x['date'] == r['date']), None)
        if e is None:
            continue
        if preset != 'daily':
            e.setdefault('checks', []).append({'preset': preset, 'ok': r['ok'], 'at': now_utc(), 'run': r['run']})
        elif r['ok']:
            e.update(status='rendered', release=f"ep-{r['date']}", rendered_at=now_utc(), run=r['run'])
        else:
            e.update(status='failed', run=r['run'], failed_at=now_utc())
        print(('OK    ' if r['ok'] else 'FAILED') + f" {r['date']} {e['obj']} ({preset})")
save(LEDGER, led)
