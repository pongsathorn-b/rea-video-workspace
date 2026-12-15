"""Minimal MCP-over-HTTP client for Composio (connect.composio.dev). In a Claude cloud session the environment proxy injects the
real API key (the header below is a dummy); in GitHub Actions it comes from the COMPOSIO_API_KEY secret (env). Never put a real key in this repo.
  python3 -I scripts/gridiron/composio.py list
  python3 -I scripts/gridiron/composio.py COMPOSIO_MULTI_EXECUTE_TOOL '{...}'"""
import json, os, sys, urllib.request
URL = 'https://connect.composio.dev/mcp'
H = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
     'x-consumer-api-key': os.environ.get('COMPOSIO_API_KEY', '').strip() or 'ck_dummy_replaced_by_proxy'}
SID = None
def rpc(method, params=None, id=1):
    global SID
    h = dict(H)
    if SID: h['Mcp-Session-Id'] = SID
    body = {'jsonrpc': '2.0', 'method': method, **({'id': id} if id is not None else {}), **({'params': params} if params is not None else {})}
    r = urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(body).encode(), headers=h), timeout=300)
    SID = r.headers.get('Mcp-Session-Id') or SID
    raw = r.read().decode()
    if not raw.strip(): return None
    if raw.lstrip().startswith('{'): return json.loads(raw)
    msgs = [json.loads(l[5:]) for l in raw.splitlines() if l.startswith('data:')]
    return msgs[-1] if msgs else raw
def init():
    rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'codefilm', 'version': '0.1'}})
    rpc('notifications/initialized', None, id=None)
def call(name, args):
    r = rpc('tools/call', {'name': name, 'arguments': args}, id=3)
    return r
def text(r):
    """content text of a tools/call answer (raises on a JSON-RPC error)"""
    if not r or 'result' not in r: raise SystemExit('composio error: ' + json.dumps(r)[:2000])
    return '\n'.join(c.get('text', '') for c in r['result']['content'])
def run(slug, args, account=None):
    """run one app tool (e.g. YOUTUBE_GET_CHANNEL_STATISTICS) on a given connected account; returns the parsed JSON answer"""
    item = {'tool_slug': slug, 'arguments': args, **({'account': account} if account else {})}
    out = text(call('COMPOSIO_MULTI_EXECUTE_TOOL', {'tools': [item], 'thought': slug, 'current_step': slug, 'sync_response_to_workbench': False}))
    try: return json.loads(out)
    except Exception: return {'raw': out}
WB = {'session': None}
def bench(code, step='STEP'):
    """run Python in the Composio workbench sandbox (state persists between calls of one session)"""
    args = {'code_to_execute': code, 'thought': step, 'current_step': step}
    if WB['session']: args['session_id'] = WB['session']
    out = text(call('COMPOSIO_REMOTE_WORKBENCH', args))
    try:
        j = json.loads(out); WB['session'] = WB['session'] or (j.get('data') or {}).get('session_id') or j.get('session_id')
    except Exception: pass
    return out
def stage(path, chunk=600_000):
    """copy a local file into Composio storage and return its s3key (for tool file fields {name, mimetype, s3key}).
    The bytes go through the workbench in base64 chunks, so nothing has to be public."""
    import base64, hashlib, pathlib, re, time
    data = pathlib.Path(path).read_bytes(); md5 = hashlib.md5(data).hexdigest(); name = pathlib.Path(path).name
    b64 = base64.b64encode(data).decode(); parts = [b64[i:i + chunk] for i in range(0, len(b64), chunk)]
    print(f'staging {name}: {len(data)/1e6:.1f} MB in {len(parts)} chunks', file=sys.stderr)
    bench(f"open('/home/user/{name}.b64','w').close()\nprint('ok')", 'STAGE_INIT')
    for i, p in enumerate(parts):
        for tries in range(4):
            try: bench(f"open('/home/user/{name}.b64','a').write('{p}')\nprint({i})", f'STAGE_{i + 1}_OF_{len(parts)}'); break
            except Exception as e:
                if tries == 3: raise
                print('retry chunk', i, e, file=sys.stderr); time.sleep(5)
    out = bench("import base64, hashlib, json\n"
                f"d = base64.b64decode(open('/home/user/{name}.b64').read()); open('/home/user/{name}','wb').write(d)\n"
                f"assert hashlib.md5(d).hexdigest() == '{md5}', 'checksum mismatch'\n"
                f"r, err = upload_local_file('/home/user/{name}')\nprint(json.dumps({{'err': err, 'r': r}}))", 'STAGE_UPLOAD')
    m = re.search(r's3key[\\"\']*\s*:\s*[\\"\']+([^"\'\\]+)', out)
    if not m: raise SystemExit('no s3key from workbench: ' + out[:1500])
    return m.group(1)
if __name__ == '__main__':
    init()
    if sys.argv[1] == 'list':
        for t in rpc('tools/list', {}, id=2)['result']['tools']: print(t['name'], '-', (t.get('description') or '')[:150].replace('\n', ' '))
    else:
        r = call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
        print("\n".join(c.get("text", "") for c in r["result"]["content"]) if "result" in r else json.dumps(r))
