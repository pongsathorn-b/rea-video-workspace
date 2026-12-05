"""Shared helpers for the daily pipeline: paths, the ledger, the catalogue, the config."""
import json, os, datetime as dt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DAILY = os.path.join(ROOT, 'daily')
LEDGER = os.path.join(DAILY, 'episodes.json')
CATALOGUE = os.path.join(DAILY, 'catalogue.json')
CONFIG = os.path.join(DAILY, 'config.json')
WEIGHTS = os.path.join(DAILY, 'weights.json')
EPISODES_OUT = os.path.join(ROOT, 'out', 'episodes')     # gitignored: renders live in GitHub Releases


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    os.replace(tmp, path)        # atomic: a crash never leaves half a ledger


def ledger():
    return load(LEDGER, {'episodes': []})


def episode(led, date):
    return next((e for e in led['episodes'] if e['date'] == date), None)


def catalogue():
    return load(CATALOGUE)


def config():
    return load(CONFIG)


def obj_entry(cat, obj_id):
    return next(o for o in cat['objects'] if o['id'] == obj_id)


def day(s):
    return dt.date.fromisoformat(s)


def seed_for(date):
    """The variation seed of a day: the same date always gives the same episode."""
    return int(date.replace('-', '')) % 1000003


def now_utc():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
