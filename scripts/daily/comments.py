#!/usr/bin/env python3
"""Comment Harvester (Comment-to-Video flywheel): reads viewer comments across published Shorts,
matches object requests against daily/catalogue.json, and logs popular unbuilt requests for
the weekly auto-object-builder workflow into daily/requests.json.

  python3 scripts/daily/comments.py          # needs YT_TOKEN_JSON (or YT_TOKEN_FILE); no-op if absent
"""
import os, re, sys
from common import DAILY, ledger, catalogue, config, load, save, now_utc
from youtube import Client, token_data

REQUESTS = os.path.join(DAILY, 'requests.json')

ALIASES = {
    'earth': ['earth', 'planet earth'],
    'mars': ['mars'],
    'jupiter': ['jupiter'],
    'saturn': ['saturn'],
    'neptune': ['neptune'],
    'moon': ['moon'],
    'venus': ['venus'],
    'mercury': ['mercury'],
    'uranus': ['uranus'],
    'pluto': ['pluto'],
    'sun': ['the sun', 'sun'],
    'io': ['io moon', 'jupiter io'],
    'europa': ['europa'],
    'titan': ['titan'],
    'ganymede': ['ganymede'],
    'meteorite': ['meteorite', 'meteor', 'asteroid'],
    'watermelon': ['watermelon', 'melon'],
    'kiwi': ['kiwi', 'kiwifruit'],
    'cheese': ['cheese', 'swiss cheese'],
    'cake': ['cake', 'birthday cake'],
    'jelly': ['jelly', 'jello', 'gelatin'],
    'chocolate': ['chocolate', 'choco'],
    'egg': ['egg', 'boiled egg'],
    'orange': ['orange', 'tangerine'],
    'avocado': ['avocado'],
    'potato': ['potato'],
    'dragonfruit': ['dragon fruit', 'dragonfruit', 'pitaya'],
    'onion': ['onion'],
    'pomegranate': ['pomegranate'],
    'mango': ['mango'],
    'apple': ['apple'],
    'pumpkin': ['pumpkin'],
    'donut': ['donut', 'doughnut'],
    'burger': ['burger', 'cheeseburger', 'hamburger'],
    'red_cabbage': ['cabbage', 'red cabbage', 'purple cabbage'],
    'butter': ['butter', 'stick of butter'],
    'wagyu': ['wagyu', 'steak', 'a5 wagyu', 'beef'],
    'mille_crepe': ['mille crepe', 'crepe cake', 'matcha', 'matcha cake'],
    'honeycomb': ['honeycomb', 'honey comb', 'honey'],
    'tanghulu': ['tanghulu', 'candied strawberry', 'sugar fruit'],
    'soap': ['soap'],
    'candle': ['candle', 'wax'],
    'wood': ['wood', 'log', 'tree'],
    'stone': ['stone', 'rock', 'granite'],
    'bedrock': ['bedrock', 'minecraft'],
    'rubiks_cube': ['rubik', "rubik's", 'rubiks'],
    'nokia': ['nokia', '3310', 'brick phone', 'phone'],
    'crystal': ['crystal', 'amethyst'],
    'geode': ['geode'],
    'diamond': ['diamond'],
    'gold_bar': ['gold', 'gold bar', 'bullion'],
}

REQUEST_VERBS = re.compile(r'\b(slice|cut|chop|do|next|try|please|pls|make|can you)\b', re.I)


def match_object(text, approved_ids):
    low = ' ' + re.sub(r'[^a-z0-9\s\']+', ' ', text.lower()) + ' '
    for oid in approved_ids:
        words = ALIASES.get(oid, [oid.replace('_', ' ')])
        for w in words:
            if f' {w} ' in low:
                return oid
    return None


def harvest(yt=None, cfg=None, led=None, cat=None):
    cfg = cfg or config()
    led = led or ledger()
    cat = cat or catalogue()
    if yt is None:
        tok = token_data()
        if not tok:
            print('comments: no YT_TOKEN_JSON, skipping')
            return None
        yt = Client(tok)
    my_cid = cfg.get('channel_id')
    approved_ids = [o['id'] for o in cat['objects'] if o.get('approved')]
    store = load(REQUESTS, {'updated': '', 'matched': [], 'unbuilt': []})
    seen_ids = {r.get('comment_id') for r in store.get('matched', []) + store.get('unbuilt', [])}

    live = [e for e in led['episodes'] if e.get('video_id') and e.get('status') == 'published']
    added_matched, added_unbuilt = 0, 0
    for e in live[-15:]:
        for c in yt.comments(e['video_id'], limit=25):
            if c['channel_id'] == my_cid or c['id'] in seen_ids:
                continue
            seen_ids.add(c['id'])
            txt = c['text'].strip()
            if not txt or len(txt) > 160:
                continue
            oid = match_object(txt, approved_ids)
            handle = c['author'] if c['author'].startswith('@') else '@' + re.sub(r'\s+', '', c['author'])[:18]
            if oid and oid != e['obj']:
                store['matched'].append({
                    'comment_id': c['id'], 'obj': oid, 'author': handle,
                    'likes': c['likes'], 'text': txt[:120], 'video_id': e['video_id'],
                    'found_at': now_utc(), 'used': False,
                })
                added_matched += 1
            elif REQUEST_VERBS.search(txt) and len(txt.split()) <= 14:
                store['unbuilt'].append({
                    'comment_id': c['id'], 'author': handle, 'likes': c['likes'],
                    'text': txt[:120], 'video_id': e['video_id'], 'found_at': now_utc(),
                })
                added_unbuilt += 1

    store['matched'].sort(key=lambda r: (bool(r.get('used')), -r.get('likes', 0)))
    store['unbuilt'].sort(key=lambda r: -r.get('likes', 0))
    store['unbuilt'] = store['unbuilt'][:60]
    store['updated'] = now_utc()
    save(REQUESTS, store)
    print(f'comments: +{added_matched} matched requests, +{added_unbuilt} unbuilt ideas (total pending: {sum(1 for r in store["matched"] if not r.get("used"))})')
    return store


if __name__ == '__main__':
    harvest()
