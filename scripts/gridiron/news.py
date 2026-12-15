"""This week's NFL news without Google Search: free RSS feeds of big outlets -> Gemini picks one weird/fun story that at least
two different outlets reported -> the article texts are fetched and become the sources (every fact is then checked against them).

  python3 scripts/gridiron/news.py            list this week's headlines (no Gemini)
  python3 scripts/gridiron/news.py --pick     also let Gemini pick (needs GEMINI_API_KEY) and fetch the articles
Used by gemini_episode.py (pick_topic). GitHub Actions has open internet; a Claude cloud session needs these hosts allowed."""
import datetime as dt, email.utils, html, json, re, sys, urllib.request, xml.etree.ElementTree as ET

FEEDS = {  # outlet -> RSS feed of its NFL news
    'ESPN': 'https://www.espn.com/espn/rss/nfl/news',
    'CBS Sports': 'https://www.cbssports.com/rss/headlines/nfl/',
    'Yahoo Sports': 'https://sports.yahoo.com/nfl/rss.xml',
    'ProFootballTalk': 'https://profootballtalk.nbcsports.com/feed/',
    'The Guardian': 'https://www.theguardian.com/sport/nfl/rss',
}
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) GridironOddities/1.0 (news reader)'}
AVOID = re.compile(r'\b(dies|died|death|dead|killed|shooting|arrest\w*|charged|assault|domestic|suicide|cancer|injur\w+|torn|acl|concussion|'
                   r'betting|gambl\w+|sportsbook|odds)\b', re.I)


def get(url, timeout=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def parse_feed(xml, outlet):
    """RSS 2.0 or Atom -> [{outlet, title, link, date, summary}]"""
    out = []
    root = ET.fromstring(re.sub(r'^\s*<\?xml[^>]*\?>', '', xml.strip()).encode())
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    items = root.findall('.//item') or root.findall('.//a:entry', ns)
    for it in items:
        def tx(*tags):
            for t in tags:
                e = it.find(t, ns)
                if e is not None:
                    return (e.text or e.get('href') or '').strip()
            return ''
        title, link = html.unescape(tx('title', 'a:title')), tx('link', 'a:link')
        d = tx('pubDate', 'a:updated', 'a:published', '{http://purl.org/dc/elements/1.1/}date')
        try: when = email.utils.parsedate_to_datetime(d)
        except Exception:
            try: when = dt.datetime.fromisoformat(d.replace('Z', '+00:00'))
            except Exception: when = None
        summ = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', tx('description', 'a:summary')))).strip()[:300]
        if title and link: out.append({'outlet': outlet, 'title': title, 'link': link, 'date': when.isoformat() if when else '', 'summary': summ})
    return out


def headlines(days=7, log=print):
    now = dt.datetime.now(dt.timezone.utc); out = []
    for outlet, url in FEEDS.items():
        try: items = parse_feed(get(url), outlet)
        except Exception as e:
            log(f'  news feed {outlet}: {str(e)[:80]}'); continue
        for h in items:
            try: age = (now - dt.datetime.fromisoformat(h['date'])).days if h['date'] else 0
            except Exception: age = 0
            if age <= days and not AVOID.search(h['title'] + ' ' + h['summary']): out.append(h)
    return out


def article_text(htm):
    """The article's paragraphs (<p>), without scripts/menus; '' if it looks like a paywall or a script-only page."""
    htm = re.sub(r'(?is)<(script|style|nav|header|footer|aside|figure|form)[^>]*>.*?</\1>', ' ', htm)
    ps = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', p))).strip() for p in re.findall(r'(?is)<p[^>]*>(.*?)</p>', htm)]
    ps = [p for p in ps if len(p) > 60 and not re.search(r'(?i)cookie|subscribe|sign up|newsletter|all rights reserved|advertis', p)]
    return '\n'.join(ps)


def pick_story(ask, published, log=print, days=7):
    """-> {'lead', 'formula', 'srcs': [{name, url, title, text}], 'news_urls'} or None. ask = gemini.ask"""
    hs = headlines(days, log)
    if len({h['outlet'] for h in hs}) < 2: log('  news: fewer than 2 outlets answered'); return None
    lst = '\n'.join(f"{i}. [{h['outlet']}] {h['title']} -- {h['summary'][:160]}" for i, h in enumerate(hs[:180]))
    r = ask(f"""You run "Gridiron Oddities", YouTube Shorts of weird, funny, surprising TRUE NFL stories for people who do not know football.
Below are this week's NFL headlines from several outlets. Pick ONE story that:
- fits a formula: banned, fined, strange rule, wild celebration, money, unbelievable record/moment, bizarre coincidence;
- is reported by AT LEAST TWO DIFFERENT outlets in the list (give the numbers of those headlines);
- can be told in 30 seconds to someone who never watched football;
- is not about injury, death, crime, betting, or mocking a person; not just a score/trade/contract update;
- is not one of the stories already published: {json.dumps(sorted(published))[:3000]}
If nothing fits well, answer found=false: a dull story is worse than none.

HEADLINES:
{lst}

Return JSON {{"found": true|false, "story": "<one line>", "formula": "...", "items": [<headline numbers, 2-4, different outlets>], "why": "..."}}""",
            temperature=0.2)
    if not r.get('found'): log('  news: nothing fits (' + str(r.get('why', ''))[:120] + ')'); return None
    picks = [hs[i] for i in r.get('items', []) if isinstance(i, int) and 0 <= i < len(hs)]
    srcs, seen = [], set()
    for h in picks:
        if h['outlet'] in seen: continue
        try: t = article_text(get(h['link']))
        except Exception as e:
            log(f"  news article not fetched ({h['outlet']}): {str(e)[:60]}"); continue
        if len(t) < 600: log(f"  news article too short ({h['outlet']}, {len(t)} chars)"); continue
        seen.add(h['outlet']); srcs.append({'name': f'news{len(srcs) + 1}', 'url': h['link'], 'title': f"{h['outlet']}: {h['title']}", 'text': t[:12000]})
    if len(srcs) < 2: log(f'  news: only {len(srcs)} outlet text(s) for "{r.get("story", "")[:80]}" -> evergreen'); return None
    log('news story:', r.get('story', '')[:120], '|', ', '.join(s['title'][:50] for s in srcs))
    return {'id': 'news', 'lead': r.get('story', ''), 'formula': r.get('formula', 'news'), 'srcs': srcs, 'news_urls': [s['url'] for s in srcs]}


if __name__ == '__main__':
    if '--pick' in sys.argv:
        sys.path.insert(0, __import__('os').path.dirname(__file__)); import gemini as G
        print(json.dumps(pick_story(G.ask, set()), indent=1)[:4000])
    else:
        for h in headlines(): print(f"{h['date'][:10]} [{h['outlet']}] {h['title']}")
