"""voice_timing.json -> timeline.json: shots on narration lines, caption chunks (1-3 words), sound/visual cues on words."""
import json, re, pathlib
HERE = pathlib.Path(__file__).parent
V = json.load(open(HERE / 'voice_timing.json'))
DUR = round(V['duration'] + 1.4, 2)
L = {l['id']: l for l in V['lines']}
def word(line, w, which='start'):
    for x in L[line]['words']:
        if re.sub(r'[^\w]', '', x['w']).lower() == w: return x[which]
    raise KeyError(w)
cuts = [0, L['setup']['start'], L['cut']['start'], L['td']['start'], L['calls']['start'], L['end']['start'], DUR]
names = ['tv', 'score', 'movie', 'field', 'phones', 'final']
shots = [{'id': n, 'start': round(a, 3), 'end': round(b, 3)} for n, a, b in zip(names, cuts, cuts[1:])]
# caption chunks: break after punctuation, before a number run ends, max 3 words / 14 chars
caps = []
for l in V['lines']:
    cur = []
    for i, x in enumerate(l['words']):
        cur.append(x)
        txt = ' '.join(c['w'] for c in cur)
        nxt = l['words'][i + 1] if i + 1 < len(l['words']) else None
        brk = nxt is None or re.search(r'[.,?!]$', x['w']) or len(cur) >= 3 or len(txt + ' ' + nxt['w']) > 15
        ws = l['words']; isnum = lambda k: 0 <= k < len(ws) and re.fullmatch(r'\d+,?\.?', ws[k]['w'])
        if isnum(i) and i + 1 < len(ws) and ws[i + 1]['w'] == 'to': brk = False          # keep "32 to 29" together
        if x['w'] == 'to' and isnum(i - 1): brk = False
        if isnum(i + 1) and i + 2 < len(ws) and ws[i + 2]['w'] == 'to': brk = True       # start the score on its own card
        if brk:
            caps.append({'text': txt, 'start': cur[0]['start'], 'end': (nxt['start'] if nxt else l['end'] + 0.25), 'line': l['id'],
                         'hot': [c['w'] for c in cur if re.search(r'\d|Heidi|crashed|nine|two|NBC|TV', c['w'])]})
            cur = []
cues = {
    'static1': word('hook', 'cut'), 'static2': word('cut', 'nbc'),
    'heidi': word('cut', 'heidi'), 'zoomout': word('missed', 'millions'),
    'td1': word('td', 'touchdowns'), 'td2': word('td', 'won'),
    'ring': L['calls']['start'] + 0.1, 'crash': word('calls', 'crashed'),
    'zero': word('end', 'second'), 'whistle': word('end', 'second', 'end') + 0.05,
}
TL = {'width': 1080, 'height': 1920, 'fps': 30, 'duration': DUR, 'shots': shots, 'captions': caps,
      'cues': {k: round(v, 3) for k, v in cues.items()}}
json.dump(TL, open(HERE / 'timeline.json', 'w'), indent=1)
for s in shots: print(s)
print(TL['cues']); print(len(caps), 'captions:', ' | '.join(c['text'] for c in caps))
