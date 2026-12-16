"""Make one queued Gridiron Oddities episode with Gemini, no Claude needed (GitHub Actions runs it when the queue is empty).

  GEMINI_API_KEY=... python3 scripts/gridiron/gemini_episode.py [--topic <topics.json id>] [--no-queue] [--no-media]

Steps (each output is checked by code; Gemini gets the errors back to fix them, up to 2 times):
 1. topic: Google Search grounding for this week's NFL news when the key allows it (paid keys), else the best unused idea in
    gridiron/topics.json. Sources are FETCHED, not remembered: the Wikipedia article + one reference it cites (when reachable).
 2. script.json + meta.json from those texts only; every fact must quote its source (the quote is searched in the text).
 3. real photos: tools/find_media.py search -> Gemini looks at the contact sheet + each photo's record -> pick or none.
 4. build.sh --stills, tools/media_fit.py (automatic checks), Gemini reviews out/fit_sheet.jpg like Claude does -> media_review.json.
    Any shot that fails becomes its drawn fallback scene. Then publish_next.py add <ep> --by gemini.
Everything Gemini writes goes through the same gates as Claude's episodes (media_fit, qa.py) before it can be uploaded."""
import json, os, re, sys, time, html, pathlib, subprocess, argparse, datetime as dt, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gemini as G
ROOT = pathlib.Path(__file__).resolve().parents[2]; FILM = ROOT / 'codefilm/films/gridiron'; EPD = FILM / 'episodes'; GD = ROOT / 'gridiron'
sys.path.insert(0, str(FILM / 'tools'))
UA = {'User-Agent': 'codefilm-shorts/1.0 (educational short videos; low volume)'}
SCENES = {'tv', 'scoreboard', 'bignum', 'rule', 'object', 'play', 'footage', 'photo', 'timeline', 'quote', 'versus', 'city', 'switchboard'}
def _icons():  # the engine's icon set (Claude adds icons to scenes.js; read them so Gemini can use them too)
    js = (pathlib.Path(__file__).resolve().parents[2] / 'codefilm/films/gridiron/scenes.js').read_text()
    blk = js[js.index('const ICON = {'):]; blk = blk[:blk.index('\n  };')]
    return set(re.findall(r'^    (\w+): ', blk, re.M))
ICONS = _icons()
FX = {'stamp', 'flash', 'shake', 'touchdown', 'money', 'static'}
SFX = {'static', 'whoosh', 'boom', 'slam', 'crowd', 'crash', 'whistle', 'ding', 'scratch', 'riser', 'tick', 'ring', 'drop'}
MOODS = {'tension', 'mystery', 'wholesome', 'funny', 'hype'}
LOG = []


def log(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def fetch(url, timeout=40, tries=4):
    """GET as text; Wikimedia hosts get the WIKIMEDIA_TOKEN secret (GitHub Actions: anonymous requests from shared IPs get 429)."""
    h = dict(UA); tok = os.environ.get('WIKIMEDIA_TOKEN', '').strip(); host = urllib.parse.urlparse(url).hostname or ''
    if tok and (host.endswith('wikipedia.org') or host.endswith('wikimedia.org')): h['Authorization'] = 'Bearer ' + tok
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                return r.read().decode('utf-8', errors='replace')
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == tries - 1: raise
            time.sleep(min(60, int(e.headers.get('Retry-After') or 0) or 15 * (i + 1)))


def wiki(params):
    return json.loads(fetch('https://en.wikipedia.org/w/api.php?format=json&' + urllib.parse.urlencode(params)))


def text_of(htm):
    htm = re.sub(r'(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>', ' ', htm)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', htm))).strip()


GOOD_REF = ('nfl.com', 'espn.', 'si.com', 'vault.si.com', 'nytimes.com', 'washingtonpost.com', 'latimes.com', 'apnews.com', 'cbssports.com',
            'pro-football-reference.com', 'profootballhof.com', 'usatoday.com', 'chicagotribune.com', 'bostonglobe.com', 'nbcsports.com',
            'foxsports.com', 'theathletic.com', 'sbnation.com', 'upi.com', 'newspapers.com', 'history.com', 'smithsonianmag.com')


def gather(query):
    """Wikipedia article (plain text) + the first cited reference that can be fetched -> [{name, url, text}]"""
    hits = wiki({'action': 'query', 'list': 'search', 'srsearch': query, 'srlimit': 5}).get('query', {}).get('search', [])
    if not hits: raise RuntimeError(f'no Wikipedia article for: {query}')
    title = hits[0]['title']
    d = wiki({'action': 'query', 'prop': 'extracts|info', 'explaintext': 1, 'inprop': 'url', 'redirects': 1, 'titles': title})
    pg = next(iter(d['query']['pages'].values()))
    srcs = [{'name': 'wikipedia', 'url': pg['fullurl'], 'title': pg['title'], 'text': pg.get('extract', '')[:24000]}]
    links = wiki({'action': 'parse', 'page': pg['title'], 'prop': 'externallinks'}).get('parse', {}).get('externallinks', [])
    links = sorted({l if l.startswith('http') else 'https:' + l for l in links}, key=lambda u: (not any(g in u for g in GOOD_REF), len(u)))
    for u in links[:12]:
        if 'archive.org/web' in u or 'wikipedia.org' in u or u.endswith('.pdf'): continue
        try:
            t = text_of(fetch(u, 25))
            if len(t) > 1500: srcs.append({'name': 'ref', 'url': u, 'title': u.split('/')[2], 'text': t[:9000]}); break
        except Exception as e:
            log('  ref not fetched:', u[:80], str(e)[:60])
    srcs[0]['cited'] = [u for u in links if any(g in u for g in GOOD_REF)][:6]   # listed in sources.md even when not fetched
    return srcs


def ledger():
    return json.load(open(GD / 'episodes.json'))


def next_id(slug):
    L = ledger(); nums = [int(m.group(1)) for e in L['episodes'] for m in [re.match(r'ep(\d+)', e['id'])] if m]
    nums += [int(m.group(1)) for p in EPD.iterdir() for m in [re.match(r'ep(\d+)', p.name)] if m]
    return f"ep{max(nums or [0]) + 1:03d}-{re.sub(r'[^a-z0-9]+', '-', slug.lower()).strip('-')[:24]}"


def experiment_arm():
    X = json.load(open(GD / 'experiments.json')); L = ledger()
    run = [e for e in X['experiments'] if e.get('status') == 'running']
    if not run: return None
    e = run[0]; cnt = {a: 0 for a in e['arms']}
    for ep in L['episodes']:
        mf = EPD / ep['id'] / 'meta.json'
        if mf.exists():
            m = json.load(open(mf)).get('experiment') or {}
            if m.get('id') == e['id'] and m.get('arm') in cnt: cnt[m['arm']] += 1
    arm = min(e['arms'], key=lambda a: cnt[a])
    return {'id': e['id'], 'arm': arm, 'name': e['name'], 'variable': e['variable'], 'example': (e.get('example') or {}).get(arm)}


def skill_section():
    s = (ROOT / '.claude/skills/gridiron-daily/SKILL.md').read_text()
    return s[s.index('## 4. Script'):s.index('## 5. Build')]


def examples():
    out = []
    for ep in ('ep001-stickum', 'ep002-snowplow'):
        d = EPD / ep
        out.append(f'--- {ep}/script.json ---\n' + (d / 'script.json').read_text() + f'\n--- {ep}/meta.json ---\n' + (d / 'meta.json').read_text())
    return '\n'.join(out)


# ---------------------------------------------------------------- 1. topic
def refill_topics(T, used, n=12):
    """The bank is running out: Gemini proposes famous evergreen stories that have their own Wikipedia article
    (a made-up story then fails at gather/check_facts, so nothing unverified can be published)."""
    known = '\n'.join(f"- {t['lead']}" for t in T['topics'])
    try:
        r = G.ask(f'''List {n} NEW weird, funny or surprising TRUE NFL stories for a YouTube Shorts channel (the audience does not know
football). Each must be well documented and have its OWN English Wikipedia article (a famous game, play, rule, incident,
trade or record). Formulas: banned, fined, rule, celebration, money, unbelievable. Avoid injuries, deaths, crimes against
people, gambling, and anything already in this list:
{known}
Return JSON {{"topics": [{{"id": "<kebab-case-id>", "lead": "<one-line story with the year>", "formula": "...", "wikipedia_title": "..."}}]}}''',
                  temperature=0.7)
    except Exception as e:
        log('topic refill failed:', str(e)[:120]); return []
    have = {t['id'] for t in T['topics']}; new = []
    for t in r.get('topics', []):
        tid = re.sub(r'[^a-z0-9]+', '-', str(t.get('id', '')).lower()).strip('-')[:40]
        if tid and tid not in have and t.get('lead'):
            new.append({'id': tid, 'lead': t['lead'], 'formula': t.get('formula', ''), 'status': 'idea', 'by': 'gemini',
                        'wikipedia_title': t.get('wikipedia_title', '')}); have.add(tid)
    T['topics'] += new; json.dump(T, open(GD / 'topics.json', 'w'), indent=1, ensure_ascii=False)
    log(f'topic bank refilled: +{len(new)}')
    return new


def pick_topic(force=None):
    T = json.load(open(GD / 'topics.json')); L = ledger(); used = {e.get('topic', '') + ' ' + e.get('title', '') for e in L['episodes']}
    ideas = [t for t in T['topics'] if t.get('status') == 'idea' and not t.get('claimed')]
    if force:
        t = next((x for x in T['topics'] if x['id'] == force), None)
        if t: return dict(t, query=t['lead'])
        return {'id': force, 'lead': force, 'formula': '', 'query': force}
    news = None
    if os.environ.get('GEMINI_SEARCH') == '1':
        try:  # needs a key with Search grounding quota (free keys answer 429): then this week's news can win
            r = G.ask(f"Today is {dt.date.today()}. Find ONE weird, funny or surprising NFL story from the last 7 days that fits one of these "
                      "formulas: banned, fined, strange rule, celebration, money, unbelievable record. It must be confirmed by 2 outlets. "
                      'Answer in a ```json block: {"found": true|false, "story": "...", "wikipedia_query": "...", "urls": ["...", "..."]}', search=True)
            if r.get('found') and len(r.get('urls', [])) >= 2: news = r; log('news story:', r.get('story', '')[:120])
        except Exception as e:
            log('no Search grounding (', str(e)[:80], ') -> evergreen idea from topics.json')
    if news: return {'id': 'news', 'lead': news['story'], 'formula': 'news', 'query': news.get('wikipedia_query') or news['story'], 'news_urls': news['urls'][:4]}
    arm = experiment_arm() or {}
    if not (arm.get('name') == 'topic source' and arm.get('arm') == 'evergreen'):
        try:  # free: RSS feeds of big outlets, story confirmed by 2 of them, their article texts become the sources
            import news as N
            st = N.pick_story(G.ask, used, log=log)
            if st: return st
        except Exception as e:
            log('news feeds failed:', str(e)[:120])
    if len(ideas) < 8: ideas += refill_topics(T, used)
    ins = (GD / 'insights.md').read_text()[:3000] if (GD / 'insights.md').exists() else ''
    r = G.ask('You run a YouTube Shorts channel of weird true NFL stories. Pick the best next topic from this list for views: a clear, '
              'surprising, easy-to-explain story (the audience does not know football), a formula that scores well in the insights, '
              'not similar to anything already published.\n\nIDEAS:\n' + json.dumps(ideas, indent=1) + '\n\nALREADY PUBLISHED:\n' +
              '\n'.join(sorted(used)) + '\n\nINSIGHTS:\n' + ins + '\n\nWEEKLY REVIEW:\n' +
              ((GD / 'review_gemini.md').read_text()[:2000] if (GD / 'review_gemini.md').exists() else '(none)') +
              '\n\nReturn JSON {"id": "<idea id>", "wikipedia_query": "<search words for the Wikipedia article of this story>", "why": "..."}')
    t = next((x for x in ideas if x['id'] == r.get('id')), ideas[0])
    t = dict(t); t['query'] = t.get('wikipedia_title') or r.get('wikipedia_query') or t['lead']; log('topic:', t['id'], '-', r.get('why', '')[:140])
    return t


# ---------------------------------------------------------------- 2. script
def norm(w): return re.sub(r'[^\w$]', '', w).lower()


def validate(S, M):
    err = []
    if not isinstance(S.get('lines'), list) or not 6 <= len(S['lines']) <= 12: err.append('need 6-12 lines')
    if S.get('mood') not in MOODS: err.append(f'mood must be one of {sorted(MOODS)}')
    if not S.get('people') and not S.get('teams'): err.append('script needs "people" (every real person named) and "teams"')
    hl = str(S.get('headline', ''))
    if not hl or len(hl) > 42: err.append('script needs "headline": the oddity in <= 42 chars, shown from frame 0 (e.g. "NFL fined him for a juice box")')
    ids, words = set(), 0
    for L in S.get('lines', []):
        lid = L.get('id', '?')
        if not re.fullmatch(r'[a-z0-9_]+', lid or '') or lid in ids: err.append(f'line id "{lid}" must be unique snake_case')
        ids.add(lid); tw = [norm(w) for w in L.get('text', '').split()]; words += len(tw)
        scs = L.get('scenes') or ([L['scene']] if L.get('scene') else [])
        if not scs: err.append(f'{lid}: no scene')
        for i, sc in enumerate(scs):
            ty = sc.get('type', 'object')
            if ty not in SCENES: err.append(f'{lid}: unknown scene type {ty}')
            if ty == 'object' and sc.get('icon') and sc['icon'] not in ICONS: err.append(f'{lid}: icon {sc["icon"]} not in {sorted(ICONS)}')
            for k in ('label', 'sub'):
                if len(str(sc.get(k, ''))) > (20 if k == 'label' else 28): err.append(f'{lid}: {k} too long ({sc[k]})')
            if i and norm(sc.get('from', '')) not in tw: err.append(f'{lid}: scene "from" word "{sc.get("from")}" is not a word of the line')
            if ty in ('photo', 'footage'):
                if not sc.get('asset'): err.append(f'{lid}: photo scene without asset id')
                if not isinstance(sc.get('fallback'), dict): err.append(f'{lid}: photo scene needs a drawn "fallback" scene')
        for f in (L.get('fx') or []) + (L.get('sfx') or []):
            w = str(f.get('word', '@start'))
            if not w.startswith('@') and norm(w.split('#')[0]) not in tw: err.append(f'{lid}: fx/sfx word "{w}" is not a word of the line')
        for f in L.get('fx') or []:
            if f.get('type') not in FX: err.append(f'{lid}: fx type {f.get("type")} not in {sorted(FX)}')
        for f in L.get('sfx') or []:
            if f.get('type') not in SFX: err.append(f'{lid}: sfx type {f.get("type")} not in {sorted(SFX)}')
    if S.get('lines') and len(S['lines'][0].get('text', '').split()) > 12: err.append('hook line too long (max 12 words, <= 2.8 s)')
    if not 60 <= words <= 115: err.append(f'spoken text is {words} words: aim 70-100 (24-35 s)')
    for k in ('title', 'description', 'tags', 'first_comment', 'topic', 'topic_formula', 'hook_form', 'source_type', 'ending', 'lesson_applied'):
        if not M.get(k): err.append(f'meta.{k} missing')
    if len(M.get('title', '')) > 70: err.append('meta.title > 70 chars')
    if '#shorts' not in M.get('description', '').lower(): err.append('meta.description must end with hashtags incl. #shorts')
    return err


def check_facts(facts, srcs):
    blob = ' '.join(norm(w) for s in srcs for w in s['text'].split()); bad = []
    for f in facts:
        q = ' '.join(norm(w) for w in str(f.get('quote', '')).split())
        if len(q) < 12 or q not in blob: bad.append(f.get('claim', '')[:120])
    return bad


def write_episode(topic, srcs, arm, fix=None, prev=None, variant=''):
    srctext = '\n\n'.join(f"=== SOURCE {s['name']}: {s['url']} ===\n{s['text']}" for s in srcs)
    learn = (GD / 'learnings.md').read_text()[:6000] if (GD / 'learnings.md').exists() else ''
    if (GD / 'review_gemini.md').exists(): learn += '\n\nLATEST WEEKLY REVIEW OF OUR NUMBERS (apply the writer tips):\n' + (GD / 'review_gemini.md').read_text()[:3000]
    prompt = f"""You write one YouTube Short for "Gridiron Oddities": weird TRUE NFL stories for people who do not know football.
Write ONLY from the SOURCE texts below. Every number, date, name and claim must be in them. No invented quotes. If a detail
is not in the sources, leave it out.

TOPIC: {topic['lead']}  (formula: {topic.get('formula')})
EXPERIMENT ARM for today: {json.dumps(arm)}  (follow it: e.g. hook_form claim vs question; record it in meta.experiment)

HOW TO WRITE IT (the channel's own rules; ignore the shell commands, you only write JSON):
{skill_section()}
Engine vocabulary (use only these): scene types {sorted(SCENES)}; object icons {sorted(ICONS)}; fx {sorted(FX)}; sfx {sorted(SFX)}; moods {sorted(MOODS)}.

LEARNINGS SO FAR:
{learn}

TWO PUBLISHED EPISODES AS EXAMPLES OF THE EXACT FORMAT:
{examples()}

Use real photos where they help (type "photo" with an "asset" id like "p1", "p2"...; 2-4 of them), each with a drawn
"fallback" scene, and a "shows" field saying what the photo must show. For each photo asset add a media_wish with a short
search query (a player's full name, "<team> <year>", a stadium name...) that will find it on Wikimedia Commons / Library of Congress.
Only ask for a photo of a named person when the story is about that person.

SOURCES:
{srctext}

Return JSON:
{{"slug": "<2-3 word slug>",
  "script": {{"title": "...", "headline": "<the oddity in <= 42 chars, on screen from frame 0, must make sense with the sound off>", "mood": "...", "length_scale": 0.86, "people": ["Full Name", ...], "teams": ["Nickname", ...], "lines": [...]}},
  "meta": {{"title": "...", "description": "... #shorts #nfl ...", "tags": [...], "categoryId": "17", "first_comment": "<one more true fact from the sources>",
           "first_comment_quote": "<exact words from a source that prove first_comment>", "topic": "...", "topic_formula": "...", "hook": "...", "experiment": {{"id": "...", "arm": "..."}}, "hook_form": "claim|question",
           "source_type": "evergreen|news", "ending": "loop|question", "lesson_applied": "..."}},
  "facts": [{{"claim": "...", "source": "wikipedia|ref", "quote": "<exact words copied from that source, 6-25 words>"}}],
  "media_wishes": [{{"asset": "p1", "line": "<line id>", "query": "...", "alt_queries": ["<broader query>", "<broadest: a name or a place>"], "must_show": "..."}}]}}"""
    if variant: prompt += '\n\n' + variant
    if fix: prompt += f'\n\nYOUR PREVIOUS ANSWER:\n{json.dumps(prev)[:12000]}\n\nFIX THESE PROBLEMS and return the whole JSON again:\n- ' + '\n- '.join(fix)
    return G.ask(prompt, temperature=0.6 if not fix else 0.3)


# ---------------------------------------------------------------- 3. media
def fm(*args, check=True):
    return subprocess.run([sys.executable, str(FILM / 'tools/find_media.py'), *args], capture_output=True, text=True, cwd=FILM, check=check)


def pick_media(ep, S, wishes):
    """-> {asset_id: picked} ; scenes whose asset was not found become their fallback"""
    got = {}
    for w in wishes[:4]:
        aid, q = w.get('asset'), w.get('query', '')
        if not aid or not q: continue
        cands = []
        for q in [q] + [x for x in (w.get('alt_queries') or []) if x][:2] + [' '.join(q.split()[:2])]:
            slug = re.sub(r'[^a-z0-9]+', '-', q.lower()).strip('-')[:40]
            fm('search', ep, q, '--src', 'commons,loc', '--n', '8', check=False)
            cf = EPD / ep / 'out/cand' / f'{slug}.json'
            cands = json.load(open(cf)) if cf.exists() else []
            if cands: break
            log(f'  {aid}: no candidates for "{q}"')
        if not cands: continue
        meta = [{'n': i, 'title': c['title'], 'date': c.get('date'), 'licence': c['licence'], 'size': f"{c.get('w')}x{c.get('h')}",
                 'desc': (c.get('desc') or '')[:300], 'tags': (c.get('tags') or [])[:12]} for i, c in enumerate(cands)]
        line = next((L for L in S['lines'] if L['id'] == w.get('line')), {})
        a = G.ask(f"""Pick the photo for one shot of a vertical (9:16) YouTube Short, or none.
The narration during the shot: "{line.get('text', '')}"
The photo must show: {w.get('must_show', '')}
People the episode names: {S.get('people')}; teams: {S.get('teams')}
Rules: if the narration names a person, the photo's own record (title/desc/tags) must name that person. Same team; same era as
the story (a 1970s story needs a 1970s photo, or a modern photo of the same place only if it is described as such). Prefer sharp,
large, clear subject, action over posed. Never pick a photo that mocks/embarrasses someone, shows an injury or a child as subject.
The contact sheet numbers each candidate (yellow number). Records:
{json.dumps(meta, indent=1)}
Return JSON {{"pick": <n or -1>, "focus_x": 0..1, "focus_y": 0..1, "shows": "<what is really in the picture, with names/teams/year>", "why": "..."}}
(focus = the point to keep in the vertical crop, e.g. the person's face).""", images=[EPD / ep / 'out/cand' / f'{slug}.jpg'], temperature=0.2)
        n = a.get('pick', -1)
        if not isinstance(n, int) or not 0 <= n < len(cands): log(f'  {aid}: Gemini picked none ({a.get("why", "")[:100]})'); continue
        p = fm('pick', ep, slug, str(n), aid, '--focus', str(round(float(a.get('focus_x', 0.5)), 2)), check=False)
        if p.returncode: log(f'  {aid}: pick failed {p.stderr[-200:]}'); continue
        got[aid] = {'focus_y': round(float(a.get('focus_y', 0.4)), 2), 'shows': a.get('shows', '')}
        log(f'  {aid}: #{n} {cands[n]["title"][:60]} ({cands[n]["licence"]})')
    for L in S['lines']:
        for key in ('scene',) if L.get('scene') else ():
            L['scene'] = apply_pick(L['scene'], got)
        if L.get('scenes'): L['scenes'] = [apply_pick(sc, got) for sc in L['scenes']]
    return got


def apply_pick(sc, got):
    if sc.get('type') not in ('photo', 'footage'): return sc
    if sc.get('asset') not in got: log(f'  {sc.get("asset")}: no photo -> drawn fallback')
    if sc.get('asset') in got:
        sc = dict(sc); sc.setdefault('focus_y', got[sc['asset']]['focus_y']); sc['shows'] = got[sc['asset']]['shows'] or sc.get('shows', ''); return sc
    return drop(sc)


def drop(sc):
    fb = dict(sc.get('fallback') or {'type': 'object', 'icon': 'ball', 'label': sc.get('label', '')})
    fb.setdefault('type', 'object')
    if sc.get('from'): fb['from'] = sc['from']
    return fb


def drop_assets(S, assets):
    for L in S['lines']:
        if L.get('scene') and L['scene'].get('asset') in assets: L['scene'] = drop(L['scene'])
        if L.get('scenes'): L['scenes'] = [drop(sc) if sc.get('asset') in assets else sc for sc in L['scenes']]


# ---------------------------------------------------------------- 4. build + reviews
def stills(ep):
    return subprocess.run(['bash', str(FILM / 'build.sh'), ep, '--stills'], capture_output=True, text=True)


def review_media(ep, S):
    import importlib, media_fit as MF
    importlib.reload(MF)
    for rnd in range(3):
        E, S2, TL, media = MF.load(ep); xs = MF.shots(S2, TL, media)
        if not xs: (EPD / ep / 'media_review.json').unlink(missing_ok=True); return 'no real shots'
        hard = {x['scene']['asset'] for x in xs if MF.checks(S2, x)[0]}
        if hard:
            log('  media_fit FAIL ->', hard, '-> drawn fallback'); drop_assets(S, hard); save_script(ep, S); stills(ep); continue
        sheets = sorted((EPD / ep / 'out').glob('fit_sheet*.jpg'))
        info = [{'shot': x['key'], 'says': x['said'], 'shows': x['scene'].get('shows'), 'photo': x['item'].get('title'),
                 'date': x['item'].get('date'), 'desc': (x['item'].get('desc') or '')[:250]} for x in xs]
        a = G.ask("""You are the strict picture editor of a fact-checked YouTube Short. Each row of the sheet is one shot: the frames the
viewer sees at its start, middle and end (after the vertical crop), next to what is SAID and the photo's record.
For each shot decide ok true/false. ok only if ALL hold: it is the right person (the record names them) / right team / right era /
the thing the line talks about; the main subject is inside the frame in all three frames (not cut off, not just a crowd blur);
nothing in the picture contradicts the line; a fan would not say "that's not him" or "wrong game". When unsure: false.
Shots: """ + json.dumps(info, indent=1) + '\nReturn JSON {"shots": {"<shot>": {"ok": true|false, "why": "..."}}}', images=sheets, temperature=0.1)
        v = a.get('shots', {}); bad = {x['scene']['asset'] for x in xs if not (v.get(x['key']) or {}).get('ok')}
        if bad:
            log('  review: not ok ->', {k: (v.get(k) or {}).get('why', '')[:80] for k in v if not (v.get(k) or {}).get('ok')})
            drop_assets(S, bad); save_script(ep, S); stills(ep); continue
        json.dump({'hash': MF.digest(xs), 'by': 'gemini', 'shots': {x['key']: {'ok': True, 'why': v[x['key']].get('why', '')} for x in xs}},
                  open(EPD / ep / 'media_review.json', 'w'), indent=1)
        return f'{len(xs)} real shots reviewed ok'
    raise RuntimeError('media review did not converge')


def save_script(ep, S):
    json.dump(S, open(EPD / ep / 'script.json', 'w'), indent=1, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--topic'); ap.add_argument('--no-queue', action='store_true'); ap.add_argument('--no-media', action='store_true')
    ap.add_argument('--sources', help='JSON [{name, url, text}] prepared in advance (skips Wikipedia); needs --topic')
    a = ap.parse_args()
    topic = pick_topic(a.topic)
    try: srcs = json.load(open(a.sources)) if a.sources else (topic.get('srcs') or gather(topic['query']))
    except BaseException: mark_failed(topic, a); raise
    try: make(topic, srcs, a)
    except BaseException: mark_failed(topic, a); raise


def mark_failed(topic, a):
    """A topic Gemini could not source or verify is not tried again every day."""
    if a.no_queue: return
    T = json.load(open(GD / 'topics.json'))
    for t in T['topics']:
        if t['id'] == topic.get('id') and t.get('status') == 'idea': t['status'] = 'gemini_failed'
    json.dump(T, open(GD / 'topics.json', 'w'), indent=1, ensure_ascii=False)


VARIANTS = ['',
            'Write a DIFFERENT version from the obvious one: open with the single most shocking detail or number of the story '
            '(not the setup), and use a different visual plan (other scene types, a real photo where it helps).']


def draft(topic, srcs, arm, variant):
    """One script that passes every automatic check (format, quoted facts, photo ids), or None after 3 tries."""
    out, errs = None, None
    for attempt in range(3):
        try: out = write_episode(topic, srcs, arm, errs, out, variant)
        except Exception as e:
            log('  draft failed:', str(e)[:120]); return None
        S, M = out.get('script', {}), out.get('meta', {})
        fc = [{'claim': 'meta.first_comment: ' + str(M.get('first_comment', '')), 'quote': M.get('first_comment_quote', '')}]
        want = {sc.get('asset') for L in S.get('lines', []) for sc in (L.get('scenes') or [L.get('scene') or {}]) if sc.get('type') in ('photo', 'footage')}
        wish = {w.get('asset') for w in out.get('media_wishes') or []}
        idx = [f'photo scene asset "{x}" has no media_wish with the same "asset" id' for x in sorted(want - wish, key=str)]
        idx += [f'media_wish "{x}" is used by no photo scene' for x in sorted(wish - want, key=str)]
        errs = idx + validate(S, M) + [f'fact not found in the sources (quote must be copied exactly): {c}' for c in check_facts(out.get('facts', []) + fc, srcs)]
        if not errs: return out
        log(f'  draft{" B" if variant else " A"} attempt {attempt + 1}: {len(errs)} problems:', errs[:6])
    return None


def judge(drafts):
    """Two valid drafts -> the one a viewer is more likely to watch to the end (the channel's rules and the latest review)."""
    tips = (GD / 'review_gemini.md').read_text()[:3000] if (GD / 'review_gemini.md').exists() else ''
    show = [{'title': d['meta'].get('title'), 'lines': [L.get('text') for L in d['script']['lines']],
             'scenes': [(L.get('scenes') or [L.get('scene') or {}])[0].get('type') for L in d['script']['lines']]} for d in drafts]
    try:
        r = G.ask('You are the editor of a YouTube Shorts channel of weird true NFL stories for people who do not know football. Which draft '
                  'gets more viewers to watch to the end and subscribe? Judge: the first line (would you stop scrolling?), clarity for a '
                  'non-fan, a payoff/number early, no slow setup, a picture change every line, the title (curiosity, <= 60 chars), the '
                  'ending (loops back to the hook or asks a question).\nTIPS FROM THE NUMBERS:\n' + tips + '\n\nDRAFTS:\n' +
                  json.dumps(show, indent=1) + '\n\nReturn JSON {"best": <index>, "why": "..."}', temperature=0.1)
        i = r.get('best', 0); i = i if isinstance(i, int) and 0 <= i < len(drafts) else 0
        log(f'  judge: draft {"AB"[i]} ({str(r.get("why", ""))[:140]})'); return drafts[i]
    except Exception as e:
        log('  judge failed:', str(e)[:100]); return drafts[0]


def new_claims(old, new, srcs):
    """Numbers and Names in the new narration that are neither in the old narration nor in the sources (a rewrite must not add facts)."""
    known = ' '.join(L.get('text', '') for L in old['lines']) + ' ' + ' '.join(x['text'] for x in srcs)
    kn = {norm(w) for w in known.split()}
    out = set()
    for L in new.get('lines', []):
        ws = L.get('text', '').split()
        for i, w in enumerate(ws):
            starts = i == 0 or ws[i - 1][-1:] in '.!?:'   # a capital at a sentence start is not a name
            if (re.search(r'\d', w) or (w[:1].isupper() and not starts)) and norm(w) and norm(w) not in kn: out.add(norm(w))
    return sorted(out)


def critique(ep, S, M, srcs):
    """Look at the stills like a viewer; if the clip is weak, rewrite it once (same facts, same photos) and keep the rewrite only if
    it still passes every check. -> the script to use."""
    sheet = EPD / ep / 'out/stills_sheet.jpg'
    if not sheet.exists(): return S
    tips = (GD / 'review_gemini.md').read_text()[:2500] if (GD / 'review_gemini.md').exists() else ''
    try:
        r = G.ask('This sheet shows one still per shot of a vertical YouTube Short (left to right, in order), the script is below. '
                  'Rate it 1-10 as a viewer who does not know football, then list concrete fixes. Most important: the FIRST still (frame 0, sound off) '
                  'must show what is strange about this story before a word is said, or people swipe away at ~1,000 views. Other fixes: '
                  'two shots in a row that look the same, on-screen text that is cut off or too small, a key number/name never shown on '
                  'screen, a slow or confusing line, a weak last line. Fixes must not add facts.\nTIPS FROM THE NUMBERS:\n' + tips +
                  '\nSCRIPT:\n' + json.dumps(S)[:9000] + '\n\nReturn JSON {"score": <1-10>, "fixes": ["..."]}', images=[sheet], temperature=0.1)
    except Exception as e:
        log('  critique failed:', str(e)[:100]); return S
    fixes = [str(f) for f in r.get('fixes', [])][:6]; log(f'  critique: {r.get("score")}/10', fixes[:3])
    if not fixes or (isinstance(r.get('score'), (int, float)) and r['score'] >= 8): return S
    keep = {json.dumps(sc, sort_keys=True) for L in S['lines'] for sc in (L.get('scenes') or [L.get('scene') or {}]) if sc.get('type') in ('photo', 'footage')}
    try:
        r2 = G.ask('Improve this YouTube Short script with these fixes. Keep the story and the facts; do NOT add any new fact, number or name. '
                   'Keep every photo/footage scene object exactly as it is (same fields). Return the whole script JSON.\nFIXES:\n- ' +
                   '\n- '.join(fixes) + '\nSCRIPT:\n' + json.dumps(S), temperature=0.3)
    except Exception as e:
        log('  rewrite failed:', str(e)[:100]); return S
    S2 = r2.get('script', r2)
    got = {json.dumps(sc, sort_keys=True) for L in S2.get('lines', []) for sc in (L.get('scenes') or [L.get('scene') or {}]) if sc.get('type') in ('photo', 'footage')}
    errs = [e for e in validate(S2, M) if not e.startswith('meta.')] + ([f'new facts: {new_claims(S, S2, srcs)}'] if new_claims(S, S2, srcs) else []) + (['photo scenes changed'] if got != keep else [])
    if errs: log('  rewrite rejected:', errs[:4]); return S
    log('  rewrite kept'); return S2


def make(topic, srcs, a):
    log('sources:', [f"{s['name']} {s['url'][:70]} ({len(s['text'])} chars)" for s in srcs])
    arm = experiment_arm()
    drafts = [d for d in (draft(topic, srcs, arm, v) for v in VARIANTS) if d]
    if not drafts: raise SystemExit('Gemini could not write a valid script')
    out = judge(drafts) if len(drafts) > 1 else drafts[0]
    S, M = out['script'], out['meta']
    ep = next_id(out.get('slug') or topic['id']); d = EPD / ep; d.mkdir(parents=True); log('episode', ep)
    (d / 'out').mkdir(exist_ok=True); json.dump(out, open(d / 'out/gemini_answer.json', 'w'), indent=1, ensure_ascii=False)
    M['experiment'] = M.get('experiment') or ({'id': arm['id'], 'arm': arm['arm']} if arm else None); M['made_by'] = 'gemini'
    if topic.get('news_urls'): M['source_type'] = 'news'
    json.dump(M, open(d / 'meta.json', 'w'), indent=1, ensure_ascii=False); save_script(ep, S)
    src_lines = [f"# Sources for {ep} (made by Gemini from fetched texts; every fact quotes its source)", '']
    for f in out.get('facts', []):
        s = next((x for x in srcs if x['name'] == f.get('source')), srcs[0])
        src_lines.append(f"- {f['claim']}\n  > \"{f['quote']}\"\n  {s['url']}")
    src_lines += ['', 'Sources fetched:'] + [f"- {s['url']}" for s in srcs] + [f'- {u}' for u in topic.get('news_urls', []) if u not in {x['url'] for x in srcs}]
    src_lines += ['', 'Cited by the Wikipedia article (not fetched):'] + [f'- {u}' for u in srcs[0].get('cited', [])]
    (d / 'sources.md').write_text('\n'.join(src_lines) + '\n')
    if not a.no_media and out.get('media_wishes'): pick_media(ep, S, out['media_wishes'])
    else: drop_assets(S, {sc.get('asset') for L in S['lines'] for sc in (L.get('scenes') or [L.get('scene') or {}])})
    save_script(ep, S)
    for attempt in range(3):
        b = stills(ep)
        if b.returncode == 0 or 'media fit: FAIL' in b.stdout: break
        err = (b.stdout + b.stderr)[-1500:]; log('  build error:', err[-300:])
        out2 = G.ask('This script.json fails to build. Fix it (keep the story, the facts and every photo scene) and return the whole '
                     'script JSON.\nERROR:\n' + err + '\nSCRIPT:\n' + json.dumps(S), temperature=0.2)
        S2 = out2.get('script', out2); nc = new_claims(S, S2, srcs)
        if nc: log('  build fix added facts, ignored:', nc[:5]); continue
        S = S2; save_script(ep, S)
    else: raise SystemExit('build --stills keeps failing')
    S2 = critique(ep, S, M, srcs)
    if S2 is not S:
        save_script(ep, S2); b = stills(ep)
        if b.returncode == 0 or 'media fit: FAIL' in b.stdout: S = S2
        else: log('  rewrite does not build -> keep the first version'); save_script(ep, S); stills(ep)
    log('media:', review_media(ep, S) if (d / 'media.json').exists() else 'drawn only')
    if not (d / 'media_review.json').exists(): (d / 'media.json').unlink(missing_ok=True)
    elif (d / 'media.json').exists():  # dropped photos must not stay in media.json (credits)
        used = {sc.get('asset') for L in S['lines'] for sc in (L.get('scenes') or [L.get('scene') or {}])}
        MJ = json.load(open(d / 'media.json')); MJ['items'] = [x for x in MJ['items'] if x['id'] in used]
        json.dump(MJ, open(d / 'media.json', 'w'), indent=1)
    b = stills(ep)
    if b.returncode: raise SystemExit('final stills failed: ' + (b.stdout + b.stderr)[-800:])
    (d / 'gemini_log.txt').write_text('\n'.join(LOG) + '\n')
    if not a.no_queue:
        subprocess.run([sys.executable, str(ROOT / 'scripts/gridiron/publish_next.py'), 'add', ep, '--by', 'gemini'], check=True)
        T = json.load(open(GD / 'topics.json'))
        for t in T['topics']:
            if t['id'] == topic['id']: t.update(status='queued', ep=ep)
        json.dump(T, open(GD / 'topics.json', 'w'), indent=1, ensure_ascii=False)
    print('EPISODE', ep)


if __name__ == '__main__':
    main()
