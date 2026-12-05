#!/usr/bin/env python3
"""Release notes of one episode: what will be posted (title, description, first comment) and the QA result."""
import json, os, sys
d = sys.argv[1]
md, qa = json.load(open(os.path.join(d, 'metadata.json'))), json.load(open(os.path.join(d, 'qa.json')))
info = json.load(open(os.path.join(d, 'info.json')))
print(f"**{md['title']}**\n\nObject `{md['obj']}` · publish at {md['publish_at']} · made for kids: {md['made_for_kids']}\n")
print('### Description\n```\n' + md['description'] + '\n```\n')
print('### First comment\n```\n' + md['first_comment'] + '\n```\n')
print('Tags: ' + ', '.join(md['tags']) + '\n')
print('### QA: ' + ('passed' if qa['ok'] else 'FAILED') + '\n')
print('| check | result | detail |\n|---|---|---|')
for c in qa['checks']:
    print(f"| {c['check']} | {'✅' if c['ok'] else '❌'} | {c['detail']} |")
print('\nRounds: ' + ', '.join(f"{r['cuts']} cuts → {r['cubes']:,} cubes" for r in info['rounds']))
