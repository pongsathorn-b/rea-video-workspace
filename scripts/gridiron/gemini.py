"""Small Gemini API client (stdlib only) for the Gridiron Oddities pipeline.
Key: GEMINI_API_KEY in the env (GitHub Actions secret). In a Claude cloud session the network proxy may inject it instead
(header x-goog-api-key), so a placeholder value is fine there. Model: see models() (pro if the key has quota, else newest flash).
  ask(prompt, images=[], search=False, json_out=True) -> dict | str     (search=True: Google Search grounding, sources returned)
"""
import base64, json, os, re, time, urllib.request, urllib.error, mimetypes

API = 'https://generativelanguage.googleapis.com/v1beta'
_MODEL = {}


def key():
    return os.environ.get('GEMINI_API_KEY', '').strip() or 'proxy-injected'


class ApiError(RuntimeError):
    def __init__(self, code, msg): super().__init__(f'HTTP {code}: {msg}'); self.code = code


def _req(url, body=None, timeout=300, tries=6):
    h = {'Content-Type': 'application/json', 'x-goog-api-key': key()}
    data = json.dumps(body).encode() if body is not None else None
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method='POST' if data else 'GET'), timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:600]; last = ApiError(e.code, msg)
            if e.code in (500, 502, 503, 504) and i < tries - 1: time.sleep(min(60, 8 * 2 ** i)); continue
            raise last
        except Exception as e:
            last = e; time.sleep(10 * (i + 1))
    raise last if isinstance(last, ApiError) else RuntimeError(f'gemini: gave up after retries: {last}')


def models():
    """Models to try, best first: GEMINI_MODEL, gemini-pro-latest (needs a paid quota; free keys get 429), then the newest
    gemini-<n>-flash, then gemini-flash-latest. ask() moves down the list on 429 (quota), 404 (retired) and 503 (overloaded)."""
    if 'list' in _MODEL: return _MODEL['list']
    env = [m.strip() for m in os.environ.get('GEMINI_MODEL', '').split(',') if m.strip()]
    flash, have = [], set()
    try:
        for m in _req(f'{API}/models?pageSize=1000', tries=2).get('models', []):
            n = m['name'].split('/')[-1]
            if 'generateContent' not in m.get('supportedGenerationMethods', []): continue
            have.add(n); mm = re.fullmatch(r'gemini-(\d+(?:\.\d+)?)-flash', n)
            if mm: flash.append((float(mm.group(1)), n))
    except Exception as e:
        print('gemini: could not list models:', e)
    order = env + [m for m in ('gemini-pro-latest',) if m in have] + [n for _, n in sorted(flash, reverse=True)] + ['gemini-flash-latest']
    _MODEL['list'] = list(dict.fromkeys(order)) or ['gemini-flash-latest']
    return _MODEL['list']


def _img(path):
    mime = mimetypes.guess_type(str(path))[0] or 'image/jpeg'
    return {'inline_data': {'mime_type': mime, 'data': base64.b64encode(open(path, 'rb').read()).decode()}}


def parse_json(text):
    t = text.strip()
    m = re.search(r'```(?:json)?\s*(.*?)```', t, re.S)
    if m: t = m.group(1).strip()
    try: return json.loads(t)
    except Exception: pass
    a, b = min([i for i in (t.find('{'), t.find('[')) if i >= 0] or [0]), max(t.rfind('}'), t.rfind(']'))
    return json.loads(t[a:b + 1])


def ask(prompt, images=(), search=False, json_out=True, temperature=0.4):
    parts = [{'text': prompt}] + [_img(p) for p in images]
    body = {'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': {'temperature': temperature}}
    if search: body['tools'] = [{'google_search': {}}]            # grounding cannot be combined with JSON mode
    elif json_out: body['generationConfig']['responseMimeType'] = 'application/json'
    d, errs = None, []
    for rnd in range(4):  # 503 = Google overloaded, usually minutes: sweep the list, wait, sweep again
        for m in ([_MODEL['ok']] if 'ok' in _MODEL else []) + [x for x in models() if x != _MODEL.get('ok')]:
            try:
                d = _req(f'{API}/models/{m}:generateContent', body, tries=1)
                if _MODEL.get('ok') != m: print('gemini model:', m, flush=True); _MODEL['ok'] = m
                break
            except ApiError as e:
                errs.append(f'{m}: {e.code}')
                if e.code in (429, 404, 403, 500, 502, 503, 504): continue
                raise
        if d is not None: break
        print(f'gemini: round {rnd + 1} no answer ({", ".join(errs[-4:])}), waiting', flush=True)
        time.sleep(20 * (rnd + 1))
    if d is None: raise RuntimeError('gemini: no model answered: ' + ', '.join(errs))
    c = (d.get('candidates') or [{}])[0]
    text = ''.join(p.get('text', '') for p in c.get('content', {}).get('parts', []) if not p.get('thought'))
    if not text: raise RuntimeError('gemini: empty answer ' + json.dumps(d)[:500])
    out = parse_json(text) if json_out else text
    if search:
        web = [ch.get('web', {}) for ch in (c.get('groundingMetadata') or {}).get('groundingChunks', [])]
        src = [{'uri': w.get('uri'), 'title': w.get('title')} for w in web if w.get('uri')]
        if isinstance(out, dict): out['_grounding'] = src
        else: out = {'text': out, '_grounding': src}
    return out


if __name__ == '__main__':
    import sys
    print(models())
    print(json.dumps(ask(sys.argv[1] if len(sys.argv) > 1 else 'Return {"ok": true} as JSON.'), indent=1)[:2000])
