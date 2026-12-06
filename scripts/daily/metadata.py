#!/usr/bin/env python3
"""Title, description, tags and first comment of an episode, in English, from the film's own numbers.

  python3 scripts/daily/metadata.py <date> <info.json> <out metadata.json>

Templates are picked by the episode seed (different days read differently); numbers come from FILM.info()
(the same counts shown on screen). The description says plainly how the video was made.
"""
import json, random, sys, datetime as dt
from zoneinfo import ZoneInfo
from common import ledger, catalogue, config, episode, obj_entry, save

# how the object reads inside a sentence ("Slicing a Watermelon ...", "What's Inside the Moon?")
TITLE_NAME = {'earth': 'Earth', 'mars': 'Mars', 'jupiter': 'Jupiter', 'saturn': 'Saturn', 'neptune': 'Neptune', 'moon': 'the Moon',
              'watermelon': 'a Watermelon', 'kiwi': 'a Kiwi', 'cheese': 'Swiss Cheese', 'cake': 'a Layer Cake', 'jelly': 'a Jelly',
              'chocolate': 'a Chocolate Bar', 'egg': 'a Boiled Egg', 'soap': 'a Bar of Soap', 'candle': 'a Candle', 'wood': 'a Log',
              'stone': 'a Granite Stone', 'crystal': 'an Amethyst Crystal',
              'venus': 'Venus', 'mercury': 'Mercury', 'uranus': 'Uranus', 'pluto': 'Pluto', 'sun': 'the Sun', 'io': 'Io',
              'europa': 'Europa', 'titan': 'Titan', 'ganymede': 'Ganymede', 'orange': 'an Orange', 'avocado': 'an Avocado',
              'dragonfruit': 'a Dragon Fruit', 'potato': 'a Potato', 'geode': 'a Geode', 'diamond': 'a Diamond'}


def big(n):
    """246606197 -> '246 Million'; 33552 -> '33,552'."""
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
    cubes = big(info['finalCubes'])
    cuts = sum(r['cuts'] for r in info['rounds'])
    emoji = o.get('emoji', '')
    titles = [f'Slicing {name} into {cubes} Cubes',
              f"What's Inside {name}? {cubes} Cubes Later",
              f'{cap1(name)} vs {cuts:,} Knife Cuts',
              f'I Cut {name} into {cubes} Pieces']
    title = (rnd.choice(titles) + ' ' + emoji).strip()
    plain = name.split(' ', 1)[1] if name.split(' ', 1)[0].lower() in ('a', 'an', 'the') else name
    hashtag_name = '#' + ''.join(w[0].upper() + w[1:] for w in plain.replace("'", '').split())
    lines = [f'{emoji} {cap1(name)}, sliced {cuts:,} times, round after round, until it is {cubes.replace("Million", "million").replace("Billion", "billion")} tiny cubes.'.strip(), '']
    if o.get('fact'):
        lines += [f'Did you know? {o["fact"]}', '']
    lines += ['Every frame is made with code: no 3D models, no AI images, no stock footage. Even the sound is synthesised.', '',
              ' '.join(cfg['hashtags'] + [hashtag_name])]
    comments = ['What should we slice next? Drop your idea below 👇',
                'Round 1 or round 6: which one was more satisfying? 👇',
                f'Be honest: did you guess what was inside {name}? 👇']
    if o['category'] == 'space':
        comments.append('Which planet should we cut open next? 🪐👇')
    tags = ['satisfying', 'oddly satisfying', 'asmr', 'slicing', 'cutting', 'cubes', 'infinite slice', info['name'].lower()] + o['tags']
    tags = list(dict.fromkeys(tags))
    while len(','.join(tags)) > 450:      # YouTube: 500 characters for all tags
        tags.pop()
    hh, mm = map(int, cfg['publish_time'].split(':'))
    local = dt.datetime.combine(dt.date.fromisoformat(date), dt.time(hh, mm), ZoneInfo(cfg['timezone']))
    md = {'date': date, 'obj': e['obj'], 'title': title[:100], 'description': '\n'.join(lines)[:4900], 'tags': tags,
          'first_comment': rnd.choice(comments), 'made_for_kids': cfg['made_for_kids'], 'category_id': '24',
          'publish_at': local.astimezone(dt.timezone.utc).isoformat(), 'language': cfg['language'],
          'thumbnail_text': {'top': f"WHAT'S INSIDE?", 'bottom': f'{cubes.upper()} CUBES'}}
    return md


if __name__ == '__main__':
    date, info_path, out = sys.argv[1:4]
    md = build(date, json.load(open(info_path)))
    save(out, md)
    print(json.dumps(md, indent=1, ensure_ascii=False))
