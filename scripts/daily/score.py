#!/usr/bin/env python3
"""The feedback loop: turn how past videos did into weights for the picker, and a report for people.

  python3 scripts/daily/score.py            # writes daily/weights.json and daily/REPORT.md

Input: `stats` of each episode in daily/episodes.json (views, likes, comments, avg_view_pct: filled by stats.py
from YouTube once the channel is connected, or by hand). Only videos at least `score_after_hours` old count,
and each is compared at the same age (`views_48h` when stored), so a new video is not judged against an old one.

Score of one video = log(views / channel median) + retention bonus (avg % watched vs the median)
  -> above 0: did better than a typical video of this channel; below 0: worse.
Score of a category or a tag = mean of its videos' scores, shrunk toward 0 by 3 imaginary average videos,
  so one lucky video does not take over (a category needs several good videos to pull ahead).
Weights = softmax(score / 0.5). The picker still spreads `explore` (20%) evenly over all categories.
"""
import math, statistics as st, datetime as dt
from common import ledger, catalogue, config, save, WEIGHTS, DAILY, obj_entry, now_utc
import os

PRIOR = 3.0        # imaginary average videos per category/tag
TEMP = 0.5


def main():
    led, cat, cfg = ledger(), catalogue(), config()
    now = dt.datetime.now(dt.timezone.utc)
    rows = []
    for e in led['episodes']:
        s = e.get('stats') or {}
        if not e.get('published_at') or 'views' not in s and 'views_48h' not in s:
            continue
        age_h = (now - dt.datetime.fromisoformat(e['published_at'])).total_seconds() / 3600
        if age_h < cfg['score_after_hours']:
            continue
        rows.append((e, s.get('views_48h', s.get('views', 0)), s.get('avg_view_pct')))
    weights = {'updated': now_utc(), 'videos': len(rows), 'categories': {}, 'category_scores': {}, 'tags': {}}
    lines = ['# รายงาน feedback loop', '', f'อัปเดต {weights["updated"]} จากคลิปที่อายุเกิน {cfg["score_after_hours"]} ชม. จำนวน {len(rows)} คลิป', '']
    if rows:
        med_v = st.median(v for _, v, _ in rows) or 1
        pcts = [p for _, _, p in rows if p is not None]
        med_p = st.median(pcts) if pcts else None
        per_cat, per_tag, scored = {}, {}, []
        for e, v, p in rows:
            score = math.log((v + 1) / (med_v + 1))
            if p is not None and med_p:
                score += 0.5 * (p - med_p) / med_p
            scored.append((score, e, v, p))
            per_cat.setdefault(e['category'], []).append(score)
            for t in obj_entry(cat, e['obj'])['tags']:
                per_tag.setdefault(t, []).append(score)
        shrunk = lambda xs: sum(xs) / (len(xs) + PRIOR)
        cats = sorted(cat['categories'])
        cs = {c: shrunk(per_cat.get(c, [])) for c in cats}
        z = sum(math.exp(cs[c] / TEMP) for c in cats)
        weights['category_scores'] = {c: round(cs[c], 3) for c in cats}
        weights['categories'] = {c: round(math.exp(cs[c] / TEMP) / z, 3) for c in cats}
        weights['tags'] = {t: round(shrunk(xs), 3) for t, xs in sorted(per_tag.items())}
        lines += ['## หมวด (category)', '', '| หมวด | คลิป | คะแนน | น้ำหนักที่ picker ใช้ |', '|---|---|---|---|']
        for c in sorted(cats, key=lambda c: -cs[c]):
            lines.append(f'| {c} | {len(per_cat.get(c, []))} | {cs[c]:+.2f} | {weights["categories"][c]:.0%} |')
        lines += ['', f'(picker ยังสุ่มกระจาย {cfg["explore"]:.0%} ให้ทุกหมวดเสมอ เพื่อไม่ให้ตัดหมวดไหนทิ้งเร็วเกินไป)', '',
                  '## คลิปที่ดีที่สุด / แย่ที่สุด', '', '| วันที่ | วัตถุ | views | % ดูจนจบ | คะแนน |', '|---|---|---|---|---|']
        scored.sort(key=lambda x: -x[0])
        shown = scored if len(scored) <= 10 else scored[:5] + [None] + scored[-5:]
        for row in shown:
            if row is None:
                lines.append('| … | | | | |'); continue
            sc, e, v, p = row
            lines.append(f'| {e["date"]} | {e["obj"]} | {v:,} | {"" if p is None else f"{p:.0f}%"} | {sc:+.2f} |')
        best_tags = sorted(weights['tags'].items(), key=lambda kv: -kv[1])[:5]
        lines += ['', '## ควรทำวัตถุใหม่แนวไหนเพิ่ม', '',
                  'แท็กที่คนชอบที่สุดตอนนี้: ' + ', '.join(f'`{t}` ({s:+.2f})' for t, s in best_tags), '',
                  'ใช้ตอนเพิ่มวัตถุใหม่เข้าคลัง (daily/catalogue.json): วัตถุที่มีแท็กเหล่านี้จะถูกเลือกก่อนในหมวดเดียวกัน']
    else:
        lines += ['ยังไม่มีข้อมูลผู้ชม: picker ใช้น้ำหนักเท่ากันทุกหมวด', '',
                  'ข้อมูลจะเริ่มเข้ามาหลังเชื่อม YouTube (P2) และคลิปแรกอายุครบ 48 ชม.']
    save(WEIGHTS, weights)
    with open(os.path.join(DAILY, 'REPORT.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
