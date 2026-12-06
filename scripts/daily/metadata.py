#!/usr/bin/env python3
"""Viral-grade title, description, tags, on-screen hook and first comment from the film's numbers & story mode.

  python3 scripts/daily/metadata.py <date> <info.json> <out metadata.json>
"""
import json, random, sys, datetime as dt
from zoneinfo import ZoneInfo
from common import ledger, catalogue, config, episode, obj_entry, save

TITLE_NAME = {
    'earth': 'Earth', 'mars': 'Mars', 'jupiter': 'Jupiter', 'saturn': 'Saturn', 'neptune': 'Neptune', 'moon': 'the Moon',
    'watermelon': 'a Watermelon', 'kiwi': 'a Kiwi', 'cheese': 'Swiss Cheese', 'cake': 'a Layer Cake', 'jelly': 'a Jelly',
    'chocolate': 'a Chocolate Bar', 'egg': 'a Boiled Egg', 'soap': 'a Bar of Soap', 'candle': 'a Candle', 'wood': 'a Log',
    'stone': 'a Granite Stone', 'crystal': 'an Amethyst Crystal', 'venus': 'Venus', 'mercury': 'Mercury',
    'uranus': 'Uranus', 'pluto': 'Pluto', 'sun': 'the Sun', 'io': 'Io', 'europa': 'Europa', 'titan': 'Titan',
    'ganymede': 'Ganymede', 'orange': 'an Orange', 'avocado': 'an Avocado', 'dragonfruit': 'a Dragon Fruit',
    'potato': 'a Potato', 'geode': 'a Geode', 'diamond': 'a Diamond',
    'onion': 'One Onion', 'pomegranate': 'One Pomegranate', 'mango': 'This Mango', 'apple': 'an Apple',
    'pumpkin': 'a Pumpkin', 'donut': 'a Glazed Donut', 'burger': 'a Cheeseburger', 'bedrock': 'Minecraft Bedrock',
    'meteorite': 'a Meteorite', 'gold_bar': 'a $1M Gold Bar', 'rubiks_cube': "a Rubik's Cube", 'nokia': 'a Nokia 3310',
}


def big(n):
    if n >= 1e9:
        return f'{n / 1e9:.1f} Billion'.replace('.0 ', ' ')
    if n >= 1e6:
        return f'{n / 1e6:.0f} Million' if n >= 1e7 else f'{n / 1e6:.1f} Million'.replace('.0 ', ' ')
    return f'{n:,}'


def cap1(s):
    return s[0].upper() + s[1:]


def build(date, info):
    led, cat, cfg = ledger(), catalogue(), config()
    e = episode(led, date)
    o = obj_entry(cat, e['obj'])
    rnd = random.Random(e['seed'])
    name = TITLE_NAME.get(e['obj'], info['name'])
    mode = e.get('mode') or info.get('mode') or ('unbreakable' if o.get('unbreakable') else 'standard')
    requester = e.get('requester', '')
    cubes = big(info['finalCubes'])
    cuts = sum(r['cuts'] for r in info['rounds'])
    emoji = o.get('emoji', '')
    scale_fact = o.get('scale_fact', '')

    if mode == 'cake':
        titles = [
            f'Is {cap1(name)} Real or Cake? 🍰',
            f'Wait Until Cut #1 on {cap1(name)}… 🍰',
            f'Chef Chop Cut {name} and Found Cake?! 🍰',
        ]
        hook = f'Is {name} REAL or CAKE?! Watch cut #1!'
        badge = 'REAL OR CAKE?!'
    elif mode == 'unbreakable':
        titles = [
            f'Chef Chop Tried to Cut {name} (Blade Shattered) 💀',
            f'Can a Steel Knife Cut {name}? Wait for the Plasma Blade ⚡',
            f'0 Cuts on {name} Until the Plasma Blade Came Out ⚡',
        ]
        hook = f'Steel vs {name}… watch what snaps first!'
        badge = '0 CUTS?! 💀'
    elif mode == 'request' and requester:
        titles = [
            f'Slicing {name} Into {cubes} Pieces, Because {requester} Asked {emoji}',
            f'{requester} Dared Chef Chop to Cut {name} {cuts:,} Times {emoji}',
        ]
        hook = f'Requested by {requester}! Going to {cubes} cubes!'
        badge = 'VIEWER PICK 💬'
    elif e['obj'] == 'onion':
        titles = [
            f'{cuts:,} Chops Into One Onion (Chef Chop Cried) 🧅😭',
            f'Slicing One Onion Into {cubes} Pieces — Instant Tears 🧅',
        ]
        hook = 'One onion vs 1,000+ cuts… watch Chef Chop cry!'
        badge = ''
    elif e['obj'] == 'pomegranate':
        titles = [
            f'How Many Seeds Are Inside One Pomegranate? ({cubes} Pieces) 🍎',
            f'Slicing a Pomegranate Into {cubes} Ruby Cubes 🍎',
        ]
        hook = 'How many ruby seeds are hidden inside?'
        badge = ''
    else:
        titles = [
            f'{cap1(name)} in {cubes} Pieces ({cuts:,} Knife Cuts) {emoji}',
            f"What's Inside {name}? {cubes} Cubes Later {emoji}",
            f'{cuts:,} Chops Into {name} — Wait for Round 5 {emoji}',
            f'I Sliced {name} Into {cubes} Microscopic Cubes {emoji}',
        ]
        hook = e.get('hook') or f'Wait until {name} hits {cubes} cubes!'
        badge = ''

    title = rnd.choice(titles).strip()
    plain = name.split(' ', 1)[1] if name.split(' ', 1)[0].lower() in ('a', 'an', 'the', 'this', 'one') else name
    hashtag_name = '#' + ''.join(w[0].upper() + w[1:] for w in plain.replace("'", '').replace('$', '').split())

    lines = [f'{emoji} Chef Chop sliced {name} {cuts:,} times until it became {cubes.replace("Million", "million").replace("Billion", "billion")} tiny cubes.'.strip(), '']
    if mode == 'cake':
        lines += ['Plot twist: did you guess it was cake before cut #1? 🍰', '']
    elif mode == 'unbreakable':
        lines += [f'The steel cleaver shattered with 0 cuts on {name} — so Chef Chop brought out the Plasma Blade ⚡', '']
    elif requester:
        lines += [f'Shoutout to {requester} for suggesting this slice! Drop your idea in the comments and you might be next 👇', '']
    if o.get('fact'):
        lines += [f'Did you know? {o["fact"]}', '']
    lines += ['100% procedural code animation & synthesized ASMR audio — zero stock footage.', '',
              ' '.join(cfg['hashtags'] + [hashtag_name])]

    comments = [
        'Comment what Chef Chop should slice next — top liked comment gets featured on screen! 👇🔥',
        f'Be honest: did you expect what was inside {name}? Drop your next object below 👇',
        'Round 1 chunky cubes or Round 5 dust — which one felt more satisfying? 👇',
    ]
    if mode == 'cake':
        comments.insert(0, 'Be honest — did it fool you before the first cut?! 🍰👇 Comment what should be CAKE next!')
    elif mode == 'unbreakable':
        comments.insert(0, 'Name something EVEN HARDER than this for Chef Chop to test next! ⚡👇')
    elif o['category'] == 'space':
        comments.insert(0, 'Which planet or moon should Chef Chop slice open next? 🪐👇')

    tags = ['satisfying', 'oddly satisfying', 'asmr', 'slicing', 'cutting', 'cubes', 'infinite slice',
            'chef chop', mode, info['name'].lower()] + o['tags']
    tags = list(dict.fromkeys(tags))
    while len(','.join(tags)) > 450:
        tags.pop()

    hh, mm = map(int, cfg['publish_time'].split(':'))
    local = dt.datetime.combine(dt.date.fromisoformat(date), dt.time(hh, mm), ZoneInfo(cfg['timezone']))
    md = {
        'date': date, 'obj': e['obj'], 'mode': mode, 'requester': requester,
        'hook': hook, 'scale_fact': scale_fact,
        'title': title[:100], 'description': '\n'.join(lines)[:4900], 'tags': tags,
        'first_comment': rnd.choice(comments), 'made_for_kids': cfg['made_for_kids'], 'category_id': '24',
        'publish_at': local.astimezone(dt.timezone.utc).isoformat(), 'language': cfg['language'],
        'thumbnail_text': {'top': "WHAT'S INSIDE?", 'bottom': f'{cubes.upper()} CUBES', 'badge': badge},
    }
    return md


if __name__ == '__main__':
    date, info_path, out = sys.argv[1:4]
    md = build(date, json.load(open(info_path)))
    save(out, md)
    print(json.dumps(md, indent=1, ensure_ascii=False))
