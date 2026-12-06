#!/usr/bin/env python3
"""Feedback loop: turns past YouTube performance (views, retention, engagement) into category, tag, and
story-mode weights for pick.py, plus a human-readable report in daily/REPORT.md.

  python3 scripts/daily/score.py
"""
import math, os, statistics as st, datetime as dt
from common import ledger, catalogue, config, load, save, WEIGHTS, DAILY, obj_entry, now_utc

PRIOR = 3.0
TEMP = 0.5
REQUESTS = os.path.join(DAILY, 'requests.json')


def main():
    led, cat, cfg = ledger(), catalogue(), config()
    now = dt.datetime.now(dt.timezone.utc)
    rows = []
    for e in led['episodes']:
        s = e.get('stats') or {}
        if not e.get('published_at') or ('views' not in s and 'views_48h' not in s):
            continue
        age_h = (now - dt.datetime.fromisoformat(e['published_at'])).total_seconds() / 3600
        if age_h < cfg['score_after_hours']:
            continue
        v = s.get('views_48h', s.get('views', 0))
        eng = (s.get('likes', 0) + 4 * s.get('comments', 0)) / max(1, s.get('views', v) or 1)
        rows.append((e, v, s.get('avg_view_pct'), eng))

    weights = {'updated': now_utc(), 'videos': len(rows), 'categories': {}, 'category_scores': {}, 'tags': {}, 'modes': {}}
    lines = ['# รายงาน feedback loop', '', f'อัปเดต {weights["updated"]} จากคลิปที่อายุเกิน {cfg["score_after_hours"]} ชม. จำนวน {len(rows)} คลิป', '']

    if rows:
        med_v = st.median(v for _, v, _, _ in rows) or 1
        pcts = [p for _, _, p, _ in rows if p is not None]
        med_p = st.median(pcts) if pcts else None
        med_eng = st.median(eng for _, _, _, eng in rows) or 0.01
        per_cat, per_tag, per_mode, scored = {}, {}, {}, []
        for e, v, p, eng in rows:
            score = math.log((v + 1) / (med_v + 1))
            if p is not None and med_p:
                score += 0.6 * (p - med_p) / med_p
            score += 0.25 * math.log((eng + 0.005) / (med_eng + 0.005))
            scored.append((score, e, v, p, eng))
            per_cat.setdefault(e['category'], []).append(score)
            mode = e.get('mode', 'standard')
            per_mode.setdefault(mode, []).append(score)
            try:
                tags = obj_entry(cat, e['obj'])['tags']
            except StopIteration:
                tags = []
            for t in tags:
                per_tag.setdefault(t, []).append(score)

        shrunk = lambda xs: sum(xs) / (len(xs) + PRIOR)
        cats = sorted(cat['categories'])
        cs = {c: shrunk(per_cat.get(c, [])) for c in cats}
        z = sum(math.exp(cs[c] / TEMP) for c in cats)
        weights['category_scores'] = {c: round(cs[c], 3) for c in cats}
        weights['categories'] = {c: round(math.exp(cs[c] / TEMP) / z, 3) for c in cats}
        weights['tags'] = {t: round(shrunk(xs), 3) for t, xs in sorted(per_tag.items())}
        weights['modes'] = {m: round(shrunk(xs), 3) for m, xs in sorted(per_mode.items())}

        lines += ['## หมวด (category)', '', '| หมวด | คลิป | คะแนน | น้ำหนักที่ picker ใช้ |', '|---|---|---|---|']
        for c in sorted(cats, key=lambda c: -cs[c]):
            lines.append(f'| {c} | {len(per_cat.get(c, []))} | {cs[c]:+.2f} | {weights["categories"][c]:.0%} |')
        lines += ['', '## โหมดเรื่องเล่า (Story Modes)', '', '| โหมด | คลิป | คะแนน |', '|---|---|---|']
        for m, sc in sorted(weights['modes'].items(), key=lambda kv: -kv[1]):
            lines.append(f'| `{m}` | {len(per_mode[m])} | {sc:+.2f} |')
        lines += ['', f'(picker ยังสุ่มกระจาย {cfg["explore"]:.0%} ให้ทุกหมวดเสมอ)', '',
                  '## คลิปที่ดีที่สุด / แย่ที่สุด', '', '| วันที่ | วัตถุ | โหมด | views | % ดูจบ | engagement | คะแนน |', '|---|---|---|---|---|---|---|']
        scored.sort(key=lambda x: -x[0])
        shown = scored if len(scored) <= 10 else scored[:5] + [None] + scored[-5:]
        for row in shown:
            if row is None:
                lines.append('| … | | | | | | |')
                continue
            sc, e, v, p, eng = row
            lines.append(f'| {e["date"]} | {e["obj"]} | {e.get("mode", "standard")} | {v:,} | {"" if p is None else f"{p:.0f}%"} | {eng:.2%} | {sc:+.2f} |')
        best_tags = sorted(weights['tags'].items(), key=lambda kv: -kv[1])[:6]
        lines += ['', '## แท็กที่คนชอบที่สุดตอนนี้', '',
                  ', '.join(f'`{t}` ({s:+.2f})' for t, s in best_tags)]
    else:
        lines += ['ยังไม่มีข้อมูลผู้ชมครบ 48 ชม.: picker ใช้น้ำหนักเท่ากันทุกหมวด']

    reqs = load(REQUESTS)
    if reqs:
        pending = [r for r in reqs.get('matched', []) if not r.get('used')]
        unbuilt = reqs.get('unbuilt', [])[:5]
        lines += ['', '## คำขอจากคนดู (Comment-to-Video)', '',
                  f'- คำขอที่ตรงคลัง (รอจัดคิว): **{len(pending)}** รายการ',
                  f'- ไอเดียใหม่ที่ยังไม่มีในคลัง: **{len(reqs.get("unbuilt", []))}** รายการ']
        for u in unbuilt:
            lines.append(f'  - ({u.get("likes", 0)} likes) {u.get("author", "")}: {u.get("text", "")}')

    save(WEIGHTS, weights)
    with open(os.path.join(DAILY, 'REPORT.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
