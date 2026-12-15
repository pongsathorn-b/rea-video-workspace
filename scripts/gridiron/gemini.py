"""Small Gemini API client (stdlib only) for the Gridiron Oddities pipeline.
Key: GEMINI_API_KEY in the env (GitHub Actions secret). In a Claude cloud session the network proxy may inject it instead
(header x-goog-api-key), so a placeholder value is fine there. Model: GEMINI_MODEL, else the newest "pro" model the key can use.
  ask(prompt, images=[], search=False, json_out=True) -> dict | str     (search=True: Google Search grounding, sources returned)
"""
import base64, json, os, re, time, urllib.request, urllib.error, mimetypes

API = 'https://generativelanguage.googleapis.com/v1beta'
_MODEL = {}


def key():
    return os.environ.get('GEMINI_API_KEY', '').strip() or 'proxy-injected'


def _req(url, body=None, timeout=300):
    h = {'Content-Type': 'application/json', 'x-goog-api-key': key()}
    data = json.dumps(body).encode() if body is not None else None
    last = None
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method='POST' if data else 'GET'), timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:600]; last = f'HTTP {e.code}: {msg}'
            if e.code in (429, 500, 502, 503, 504): time.sleep(min(90, 10 * 2 ** i)); continue
            raise RuntimeError(last)
        except Exception as e:
            last = str(e); time.sleep(10 * (i + 1))
    raise RuntimeError(f'gemini: gave up after retries: {last}')


def model(kind='pro'):
    """GEMINI_MODEL (or GEMINI_VISION_MODEL for kind='vision'), else the newest gemini-<version>-pro the key lists."""
    env = os.environ.get('GEMINI_VISION_MODEL' if kind == 'vision' else 'GEMINI_MODEL', '').strip()
    if env: return env
    if 'pro' in _MODEL: return _MODEL['pro']
    names = []
    try:
        d = _req(f'{API}/models?pageSize=1000')
        for m in d.get('models', []):
            n = m['name'].split('/')[-1]
            if 'generateContent' not in m.get('supportedGenerationMethods', []): continue
            mm = re.fullmatch(r'gemini-(\d+(?:\.\d+)?)-pro(-preview(?:-[\w-]+)?)?', n)
            if mm: names.append((float(mm.group(1)), 0 if mm.group(2) else 1, n))
    except Exception as e:
        print('gemini: could not list models:', e)
    _MODEL['pro'] = max(names)[2] if names else 'gemini-2.5-pro'
    print('gemini model:', _MODEL['pro'])
    return _MODEL['pro']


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


def ask(prompt, images=(), search=False, json_out=True, temperature=0.4, kind='pro'):
    parts = [{'text': prompt}] + [_img(p) for p in images]
    body = {'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': {'temperature': temperature}}
    if search: body['tools'] = [{'google_search': {}}]            # grounding cannot be combined with JSON mode
    elif json_out: body['generationConfig']['responseMimeType'] = 'application/json'
    d = _req(f'{API}/models/{model(kind)}:generateContent', body)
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
    print(model())
    print(json.dumps(ask(sys.argv[1] if len(sys.argv) > 1 else 'Return {"ok": true} as JSON.'), indent=1)[:2000])
