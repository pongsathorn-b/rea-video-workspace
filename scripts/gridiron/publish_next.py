"""The episode queue: make an episode now, publish it on a later day. Runs in GitHub Actions (.github/workflows/gridiron.yml)
and in Claude sessions alike; it uses no AI.

  python3 scripts/gridiron/publish_next.py add <ep> --by claude|gemini     put a finished episode folder in the queue
  python3 scripts/gridiron/publish_next.py status                         queue length, last upload
  python3 scripts/gridiron/publish_next.py publish [--min-gap-h 12]       build + QA + upload the oldest queued episode

publish exit codes: 0 published, 10 skipped (something went up less than --min-gap-h ago: one Short a day), 11 queue empty,
  12 YouTube quota exhausted (the episode stays queued; the quota resets 08:00 UTC),
1 every queued episode failed (each failure is written to the ledger, the episode marked failed).
An episode in the queue = a folder codefilm/films/gridiron/episodes/<ep>/ with script.json, meta.json, sources.md
(+ media.json and media_review.json when it uses real media), and a ledger entry with status "queued".
Renders are deterministic, so the episode is built from those files on the day it is published."""
import json, sys, time, subprocess, pathlib, datetime as dt, argparse
ROOT = pathlib.Path(__file__).resolve().parents[2]; FILM = ROOT / 'codefilm/films/gridiron'; EPD = FILM / 'episodes'
LED = ROOT / 'gridiron/episodes.json'


def now(): return dt.datetime.now(dt.timezone.utc)
def iso(t): return t.strftime('%Y-%m-%dT%H:%M:%SZ')
def load(): return json.load(open(LED))
def save(L): json.dump(L, open(LED, 'w'), indent=1, ensure_ascii=False); open(LED, 'a').write('\n')


def ready_problems(ep):
    d = EPD / ep; bad = [f for f in ('script.json', 'meta.json', 'sources.md') if not (d / f).exists()]
    if (d / 'media.json').exists() and not (d / 'media_review.json').exists(): bad.append('media_review.json')
    return bad


def last_upload(L):
    ts = [e['uploaded_at'] for e in L['episodes'] if e.get('uploaded_at')]
    return max(dt.datetime.fromisoformat(t.replace('Z', '+00:00')) for t in ts) if ts else None


def add(ep, by):
    bad = ready_problems(ep)
    if bad: sys.exit(f'{ep} is not ready: missing {", ".join(bad)}')
    L = load(); meta = json.load(open(EPD / ep / 'meta.json')); S = json.load(open(EPD / ep / 'script.json'))
    media = json.load(open(EPD / ep / 'media.json'))['items'] if (EPD / ep / 'media.json').exists() else []
    e = next((x for x in L['episodes'] if x['id'] == ep), None)
    if e and e.get('video_id'): sys.exit(f'{ep} is already published')
    if not e: e = {'id': ep}; L['episodes'].append(e)
    e.update({'title': meta['title'], 'topic': meta.get('topic', meta.get('hook', '')), 'formula': meta.get('topic_formula', ''),
              'mood': S.get('mood', ''), 'media': f'{len(media)} real' if media else 'drawn only', 'status': 'queued',
              'made_by': by, 'queued_at': iso(now())})
    save(L); print(f'queued {ep} ({by}); queue length {sum(1 for x in L["episodes"] if x.get("status") == "queued")}')


def status():
    L = load(); q = [e for e in L['episodes'] if e.get('status') == 'queued']; lu = last_upload(L)
    print(f'queue: {len(q)} -> ' + ', '.join(f"{e['id']} ({e.get('made_by', '?')})" for e in q))
    print('last upload:', iso(lu) if lu else 'never', f'({(now() - lu).total_seconds() / 3600:.1f} h ago)' if lu else '')


def run(cmd, **kw):
    print('$', ' '.join(map(str, cmd)), flush=True)
    return subprocess.run(cmd, **kw)


def publish(min_gap_h):
    L = load(); lu = last_upload(L)
    if lu and (now() - lu).total_seconds() < min_gap_h * 3600:
        print(f'skip: last upload {(now() - lu).total_seconds() / 3600:.1f} h ago (< {min_gap_h} h)'); return 10
    q = sorted([e for e in L['episodes'] if e.get('status') == 'queued'], key=lambda e: e.get('queued_at', ''))
    if not q: print('queue empty'); return 11
    for e in q:
        ep = e['id']; bad = ready_problems(ep)
        if bad: e.update(status='failed', failed=f'not ready: {bad}', failed_at=iso(now())); save(L); continue
        b = run(['bash', str(FILM / 'build.sh'), ep], capture_output=True, text=True)
        print(b.stdout[-3000:], b.stderr[-2000:])
        if b.returncode:
            why = [l for l in (b.stdout + b.stderr).splitlines() if 'FAIL' in l or 'Error' in l or 'error' in l][-6:]
            e.update(status='failed', failed='build/QA: ' + ' | '.join(why)[:600], failed_at=iso(now())); save(L); continue
        for attempt in range(4):
            u = run([sys.executable, str(ROOT / 'scripts/gridiron/upload.py'), ep], capture_output=True, text=True)
            print(u.stdout[-1500:], u.stderr[-1500:])
            if u.returncode != 2: break
            print('YouTube quota error, waiting 5 min'); time.sleep(300)
        if u.returncode == 2:   # quota: not the episode's fault, keep it first in the queue for the next run
            e.update(last_error='YouTube quota ' + iso(now())); save(L); print('YouTube quota still exhausted: stays queued'); return 12
        if u.returncode:
            e.update(status='failed', failed='upload: ' + (u.stdout + u.stderr)[-400:], failed_at=iso(now())); save(L); return 1
        up = json.load(open(EPD / ep / 'upload.json')); tl = json.load(open(EPD / ep / 'timeline.json'))
        e.update(status='uploaded', video_id=up['video_id'], url=up['url'], uploaded_at=up['uploaded_at'], privacy=up.get('privacy'),
                 date=up['uploaded_at'][:10], duration=tl['duration'], stats=e.get('stats', []))
        save(L); print(f"published {ep}: {up['url']}"); return 0
    return 1


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['add', 'status', 'publish']); ap.add_argument('ep', nargs='?')
    ap.add_argument('--by', default='claude'); ap.add_argument('--min-gap-h', type=float, default=12); a = ap.parse_args()
    if a.cmd == 'add': add(a.ep, a.by)
    elif a.cmd == 'status': status()
    else: sys.exit(publish(a.min_gap_h))
