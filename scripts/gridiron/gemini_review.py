"""Weekly review by Gemini, so the channel keeps learning from its numbers when no Claude run happens.
  python3 scripts/gridiron/gemini_review.py      (after stats.py + analyze.py; GitHub Actions runs it on Mondays)
Reads insights.md (numbers by analyze.py), learnings.md, experiments.json and the ledger, then writes:
  gridiron/review_gemini.md   what the numbers say + concrete writer tips (gemini_episode.py feeds it to the writer and topic picker;
                              Claude's daily run reads it too)
  gridiron/experiments.json   verdict of an experiment analyze.py marks READY TO DECIDE (winner must be one of its arms), next one starts
  gridiron/REPORT.md          a weekly entry
Guard rails: every claim must name episodes that exist and only numbers from insights.md; with < 3 scored episodes only observations."""
import json, re, sys, pathlib, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gemini as G
ROOT = pathlib.Path(__file__).resolve().parents[2]; GD = ROOT / 'gridiron'


def main():
    ins = (GD / 'insights.md').read_text() if (GD / 'insights.md').exists() else ''
    learn = (GD / 'learnings.md').read_text()[:8000] if (GD / 'learnings.md').exists() else ''
    prev = (GD / 'review_gemini.md').read_text()[:4000] if (GD / 'review_gemini.md').exists() else '(none)'
    X = json.load(open(GD / 'experiments.json')); L = json.load(open(GD / 'episodes.json'))
    eps = {e['id'] for e in L['episodes']}
    ready = {x['id'] for x in X['experiments'] if re.search(rf"\*\*{re.escape(x['id'])} .*READY TO DECIDE", ins)}
    pub = [{'id': e['id'], 'title': e.get('title'), 'formula': e.get('formula'), 'made_by': e.get('made_by', 'claude'),
            'uploaded_at': e.get('uploaded_at'), 'views_now': (e.get('stats') or [{}])[-1].get('views')}
           for e in L['episodes'] if e.get('video_id')][-21:]
    r = G.ask(f"""You are the analyst of "Gridiron Oddities", a YouTube Shorts channel of weird true NFL stories (KPI: views and subscribers).
Once a week you read the numbers and tell the script writer what to do differently. Be concrete and honest: only claim what the
numbers below show, always name the episodes (ids) and the numbers; with fewer than 3 comparable scored episodes write
observations, not rules. Compare episodes made by "gemini" with those made by "claude" when both exist.

INSIGHTS (generated from YouTube data; score = log2(views / channel median at the same age)):
{ins[:12000]}

PUBLISHED EPISODES: {json.dumps(pub)}

CLAUDE'S LEARNINGS SO FAR:
{learn}

YOUR REVIEW LAST WEEK:
{prev}

EXPERIMENTS READY TO DECIDE (n reached): {sorted(ready) or 'none'}
EXPERIMENTS: {json.dumps(X['experiments'])[:5000]}

Return JSON {{"observations": [{{"text": "...", "episodes": ["<id>", ...]}}],
 "rules": [{{"rule": "...", "evidence": "<numbers>", "episodes": ["<id>", ...], "confidence": "testing|confirmed"}}],
 "writer_tips": ["<concrete instruction for the next scripts, e.g. 'put the dollar amount in the first line'>", ... (max 6)],
 "topic_tips": ["<which formulas/topics to favour or avoid and why>", ... (max 4)],
 "experiment_decisions": [{{"id": "<only ids READY TO DECIDE>", "winner": "<one of its arms>", "note": "<rule + numbers>"}}],
 "report_md": "<weekly report, markdown bullets: views and subs this week, best and worst episode with why, what changes now>"}}""",
              temperature=0.2)
    bad = lambda xs: [i for i in xs or [] if i not in eps]
    obs = [o for o in r.get('observations', []) if o.get('text') and not bad(o.get('episodes'))]
    rules = [x for x in r.get('rules', []) if x.get('rule') and x.get('episodes') and not bad(x['episodes'])]
    if len([p for p in pub if p['views_now'] is not None]) < 3: obs += [{'text': x['rule'] + ' (' + x.get('evidence', '') + ')', 'episodes': x['episodes']} for x in rules]; rules = []
    today = dt.date.today().isoformat()
    out = [f'# Gemini weekly review ({today})', '',
           'Written by scripts/gridiron/gemini_review.py from insights.md. The Gemini writer applies the tips; Claude reads them as a second opinion.', '']
    out += ['## Writer tips (apply to the next scripts)'] + [f'- {t}' for t in r.get('writer_tips', [])[:6]] + ['']
    out += ['## Topic tips'] + [f'- {t}' for t in r.get('topic_tips', [])[:4]] + ['']
    out += ['## Rules (from our numbers)'] + ([f"- {x['rule']} Evidence: {x.get('evidence', '')} ({', '.join(x['episodes'])}; {x.get('confidence', 'testing')})" for x in rules] or ['- none yet']) + ['']
    out += ['## Observations'] + ([f"- {o['text']} ({', '.join(o.get('episodes') or [])})" for o in obs] or ['- none']) + ['']
    (GD / 'review_gemini.md').write_text('\n'.join(out))
    decided = []
    for d in r.get('experiment_decisions', []):
        x = next((x for x in X['experiments'] if x['id'] == d.get('id')), None)
        if not x or x['id'] not in ready or d.get('winner') not in x.get('arms', []) or x.get('status') != 'running': continue
        x.update(status='done', winner=d['winner'], note=d.get('note', ''), decided_by='gemini', decided_at=today); decided.append(x['id'])
    if decided and not any(x.get('status') == 'running' for x in X['experiments']):
        nxt = next((x for x in X['experiments'] if x.get('status') == 'next'), None) or next((x for x in X['experiments'] if x.get('status') == 'queued'), None)
        if nxt: nxt['status'] = 'running'; nxt['started_at'] = today; decided.append(f"started {nxt['id']}")
    json.dump(X, open(GD / 'experiments.json', 'w'), indent=1, ensure_ascii=False)
    rep = GD / 'REPORT.md'; txt = rep.read_text() if rep.exists() else '# Gridiron Oddities: performance report\n'
    entry = f"## {today}: weekly review (Gemini)\n\n{str(r.get('report_md', '')).strip()}\n" + (f"\n- Experiments: {', '.join(decided)}\n" if decided else '') + '\n'
    i = txt.find('\n## '); txt = txt[:i + 1] + entry + txt[i + 1:] if i >= 0 else txt + '\n' + entry
    rep.write_text(txt)
    print(f'review_gemini.md: {len(rules)} rules, {len(obs)} observations; experiments: {decided or "no change"}')


if __name__ == '__main__':
    main()
