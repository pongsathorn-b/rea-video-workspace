"""script.json + voice_timing.json -> timeline.json (shots, caption chunks, word-timed fx and sfx).
Usage: python3 tools/timeline.py <ep>.
A line has one `scene`, or `scenes` [{..., "from": "<word>"}] to cut inside the line on a word.
fx / sfx items name a `word` ("word", "word#2" = second time it is said, "@start", "@end") plus an optional `offset` in seconds."""
import json, re, sys, pathlib
EP = pathlib.Path(__file__).resolve().parent.parent / 'episodes' / sys.argv[1]
S = json.load(open(EP / 'script.json')); V = json.load(open(EP / 'voice_timing.json'))
VL = {l['id']: l for l in V['lines']}
TAIL = S.get('tail', 0.45)                      # silence after the last word before the loop restarts
DUR = round(V['duration'] + TAIL, 2)
norm = lambda w: re.sub(r'[^\w$]', '', w).lower()
def at(line_id, spec, which='start'):
    l = VL[line_id]
    if spec == '@start': return l['start']
    if spec == '@end': return l['end']
    name, _, n = spec.partition('#'); n = int(n or 1); seen = 0
    for x in l['words']:
        if norm(x['w']) == norm(name):
            seen += 1
            if seen == n: return x[which]
    raise SystemExit(f'word "{spec}" not found in line {line_id}: {l["text"]}')
shots, fx, sfx = [], [], []
lines = S['lines']
for i, L in enumerate(lines):
    a = 0 if i == 0 else VL[L['id']]['start'] - 0.06
    b = DUR if i == len(lines) - 1 else VL[lines[i + 1]['id']]['start'] - 0.06
    sc = L.get('scenes') or [L['scene']]
    cuts = [a] + [at(L['id'], s['from']) - 0.06 for s in sc[1:]] + [b]
    for s, c0, c1 in zip(sc, cuts, cuts[1:]):
        shots.append({'line': L['id'], 'start': round(c0, 3), 'end': round(c1, 3), 'scene': {k: v for k, v in s.items() if k != 'from'}})
    for f in L.get('fx', []): fx.append({**f, 'at': round(at(L['id'], f.get('word', '@start')) + f.get('offset', 0), 3)})
    for f in L.get('sfx', []):
        e = {**f, 'at': round(at(L['id'], f.get('word', '@start')) + f.get('offset', 0), 3)}
        if 'until' in f: e['end'] = round(at(L['id'], f['until']), 3)
        sfx.append(e)
# caption chunks: 1-3 words, break after punctuation, keep "32 to 29" / "$5 million" together
hotre = re.compile(r'\d|\$|%')
caps = []
for L in lines:
    ws = VL[L['id']]['words']; hot = {norm(h) for h in L.get('hot', [])}; cur = []
    isnum = lambda k: 0 <= k < len(ws) and re.fullmatch(r'\$?\d[\d,.]*%?,?\.?', ws[k]['w'])
    for i, x in enumerate(ws):
        cur.append(x); txt = ' '.join(c['w'] for c in cur); nxt = ws[i + 1] if i + 1 < len(ws) else None
        brk = nxt is None or re.search(r'[.,?!:;]$', x['w']) or len(cur) >= 3 or len(txt + ' ' + nxt['w']) > 15
        if isnum(i) and nxt and nxt['w'].rstrip('.,?!') in ('to', 'million', 'billion', 'thousand', 'percent', 'yards', 'years', 'dollars', 'seconds'): brk = bool(re.search(r'[.,?!]$', x['w']))
        if x['w'] == 'to' and isnum(i - 1): brk = False
        if isnum(i + 1) and i + 2 < len(ws) and ws[i + 2]['w'] == 'to' and len(cur) > 0: brk = True
        if brk:
            caps.append({'text': txt, 'start': cur[0]['start'], 'end': round(nxt['start'] if nxt else min(DUR, VL[L['id']]['end'] + 0.2), 3), 'line': L['id'],
                         'hot': [c['w'] for c in cur if hotre.search(c['w']) or norm(c['w']) in hot]})
            cur = []
TL = {'width': 1080, 'height': 1920, 'fps': 30, 'duration': DUR, 'mood': S.get('mood', 'tension'),
      'shots': shots, 'captions': caps, 'fx': fx, 'sfx': sfx,
      # headline: the oddity in a few words, shown from frame 0 to the end of the hook line (sound-off test)
      'headline': S.get('headline', ''), 'headline_end': round(VL[lines[1]['id']]['start'] - 0.06, 3) if len(lines) > 1 else DUR}
json.dump(TL, open(EP / 'timeline.json', 'w'), indent=1)
for s in shots: print(f"{s['start']:6.2f}-{s['end']:6.2f} {s['line']:8s} {s['scene']['type']}")
print('fx:', [(f['type'], f['at']) for f in fx]); print('sfx:', [(f['type'], f['at']) for f in sfx])
print(len(caps), 'captions:', ' | '.join(c['text'] for c in caps)); print('duration', DUR)
