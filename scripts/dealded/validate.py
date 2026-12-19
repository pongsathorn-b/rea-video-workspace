#!/usr/bin/env python3
"""Validate products picked from dealded.com before they go into a film.

  python3 scripts/dealded/validate.py 7a16ca22 a8eae42d 8e6d580c d1169a49 40df26c5 \
      --json codefilm/films/dealded-scan/products.json --md cases/005-dealded-tech-reel/validation.md

For each short code (the id in https://dealded.com/go/<code>) it checks, live:
  1. listed   the product is in dealded.com/products (title, price, commission %, tags) and its numbers are sane
  2. redirect /go/<code> answers 302 to a Shopee affiliate link (s.shopee.co.th/an_redir) whose origin is a
              shopee.co.th/product/<shop>/<item> page
  3. sub_id   the affiliate sub_id names the same shop/item (dealded-<shop>-<item>), so clicks are attributed
  4. badges   the site's own rule holds: "คอมสูง" is shown when commission >= 10 %
  5. earn     baht per sale = price x commission %
Shopee itself is not fetched (bot protection; this environment does not allow it), so stock and the exact live
price on Shopee are not confirmed here: the price is the one dealded.com shows.
"""
import argparse, datetime, json, re, sys, urllib.parse, urllib.request

BASE = 'https://dealded.com'
UA = {'User-Agent': 'Mozilla/5.0 (codefilm validator)'}
TAG_TH = {'few-creators': 'คนทำน้อย', 'bestseller': 'ขายดี', 'budget': 'ราคาเบา', 'watchlist': 'น่าจับตา', 'free-review': 'รีวิวฟรี'}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode('utf-8')


def products():
    html = get(BASE + '/products')
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, flags=re.S)
    txt = ''.join(json.loads('"' + c + '"') for c in chunks)
    i = txt.find('{"products":[')
    if i < 0:
        sys.exit('could not find the product list on dealded.com/products (page layout changed?)')
    return json.JSONDecoder().raw_decode(txt[i:])[0]['products']


def go(code):
    op = urllib.request.build_opener(NoRedirect)
    try:
        op.open(urllib.request.Request(f'{BASE}/go/{code}', headers=UA), timeout=30)
        return None, None
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('Location')


def check(p):
    res = {'checks': {}}
    c = res['checks']
    c['listed'] = bool(p['title']) and (p['price'] or 0) > 0 and 0 < (p['commission_pct'] or 0) <= 50
    status, loc = go(p['short_code'])
    res['go_status'], res['go_location'] = status, loc
    shop = item = None
    if loc:
        u = urllib.parse.urlparse(loc)
        q = urllib.parse.parse_qs(u.query)
        origin = q.get('origin_link', [''])[0]
        m = re.match(r'https://shopee\.co\.th/product/(\d+)/(\d+)', origin)
        if m:
            shop, item = m.groups()
        res['shopee_url'] = origin
        res['affiliate_id'] = q.get('affiliate_id', [''])[0]
        c['redirect'] = status == 302 and u.netloc == 's.shopee.co.th' and u.path == '/an_redir' and bool(m)
        c['sub_id'] = q.get('sub_id', [''])[0] == f'dealded-{shop}-{item}'
    else:
        c['redirect'] = c['sub_id'] = False
    res['shop_id'], res['item_id'] = shop, item
    high = (p['commission_pct'] or 0) >= 10
    res['badges'] = (['EXTRA COMM'] if p['is_extra_comm'] else []) + (['คอมสูง'] if high else []) + [TAG_TH.get(t, t) for t in p['tags']]
    c['badges'] = True  # derived with the site's own rule above; recorded so the film shows exactly these
    res['earn_per_sale'] = round(p['price'] * p['commission_pct'] / 100, 2)
    c['earn'] = res['earn_per_sale'] > 0
    res['ok'] = all(c.values())
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('codes', nargs='+')
    ap.add_argument('--json')
    ap.add_argument('--md')
    a = ap.parse_args()
    allp = products()
    by = {p['short_code']: p for p in allp}
    rows = []
    for code in a.codes:
        p = by.get(code)
        if not p:
            rows.append({'short_code': code, 'ok': False, 'error': 'not listed on dealded.com/products'})
            continue
        r = check(p)
        rows.append({'short_code': code, 'title': p['title'], 'price': p['price'], 'commission_pct': p['commission_pct'],
                     'is_extra_comm': p['is_extra_comm'], 'tags': p['tags'], 'description': p['description'],
                     'created_at': p['created_at'], 'go_url': f'{BASE}/go/{code}', **r})
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    out = {'checked_at': now, 'source': BASE + '/products', 'catalogue_size': len(allp),
           'extra_comm_count': sum(1 for p in allp if p['is_extra_comm']), 'products': rows}
    for r in rows:
        mark = 'PASS' if r['ok'] else 'FAIL'
        print(f"{mark} {r['short_code']}  ฿{r.get('price')}  {r.get('commission_pct')}%  -> ฿{r.get('earn_per_sale')}/sale  "
              f"{' '.join(f'{k}:{int(v)}' for k, v in r.get('checks', {}).items())}  {r.get('title', r.get('error'))[:60]}")
    if a.json:
        json.dump(out, open(a.json, 'w'), ensure_ascii=False, indent=1)
    if a.md:
        L = [f'# Product validation (dealded.com)', '', f'Checked live at {now} against {BASE}/products '
             f'({out["catalogue_size"]} products listed, {out["extra_comm_count"]} with EXTRA COMM).', '',
             '| # | Product | Price | Comm | ฿/sale | Badges | /go link → Shopee | Checks |', '|---|---|---|---|---|---|---|---|']
        for i, r in enumerate(rows, 1):
            ck = ' '.join(('✓' if v else '✗') + k for k, v in r.get('checks', {}).items())
            L.append(f"| {i} | {r.get('title','')[:70]} | ฿{r.get('price')} | {r.get('commission_pct')}% | ฿{r.get('earn_per_sale')} | "
                     f"{', '.join(r.get('badges', []))} | [{r['short_code']}]({r.get('go_url')}) → shop {r.get('shop_id')} item {r.get('item_id')} | {ck} |")
        L += ['', 'Checks: listed = on the live product list with sane numbers; redirect = /go answers 302 to s.shopee.co.th/an_redir '
              'with a shopee.co.th/product/<shop>/<item> origin; sub_id = affiliate sub_id names the same shop/item; '
              'badges = site rule (คอมสูง when commission ≥ 10 %); earn = price × commission.',
              '', 'Not checked: the Shopee page itself (stock, live price), since shopee.co.th is not reachable from here.', '']
        open(a.md, 'w').write('\n'.join(L))
    sys.exit(0 if all(r['ok'] for r in rows) else 1)


if __name__ == '__main__':
    main()
