#!/usr/bin/env python3
"""Rebuild the case table in README.md from cases/*/case.json (between the cases:start / cases:end markers)."""
import json, glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for p in sorted(glob.glob(os.path.join(ROOT, 'cases', '[0-9]*', 'case.json'))):
    c = json.load(open(p)); d = os.path.relpath(os.path.dirname(p), ROOT)
    ref = c.get('reference', {}); rm = c.get('remake', {})
    src = f"[{ref.get('platform') or 'link'}]({ref['url']})" if ref.get('url') else ''
    who = f" · {ref['creator']}" if ref.get('creator') else ''
    remake = f"[{rm.get('title') or 'video'}]({rm['video']})" if rm.get('video') else '—'
    film = f" · [code]({rm['film']})" if rm.get('film') else ''
    extra = ''.join(f"<br>[{e['title']}]({d}/{e['path']})" for e in c.get('extra', []))
    rows.append(f"| [{c['id'][:3]}]({d}/README.md) | **{c.get('title','')}**<br>{src}{who} · {ref.get('format','')}{extra} "
                f"| {c.get('made_with','')} | {remake}{film} | {c.get('status','')} |")
table = "| # | Reference | How it was made (rea-video + Claude review) | Remake from code | Status |\n|---|---|---|---|---|\n" + "\n".join(rows)
p = os.path.join(ROOT, 'README.md'); s = open(p).read()
s2 = re.sub(r'<!-- cases:start -->.*?<!-- cases:end -->', lambda m: '<!-- cases:start -->\n' + table + '\n<!-- cases:end -->', s, flags=re.S)
open(p, 'w').write(s2)
print(f'{len(rows)} cases ->', p)
