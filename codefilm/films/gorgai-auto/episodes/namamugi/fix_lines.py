#!/usr/bin/env python3
"""namamugi: subtitles from Suno's per-character timings (auto_script matched only some of the 12 hooks).
Run after auto_script.py; rewrites lines, drop_t and fail in script.json."""
import json, os, re
D = os.path.dirname(os.path.abspath(__file__))
sj = json.load(open(os.path.join(D, "script.json"), encoding="utf-8"))
words = json.load(open(os.path.join(D, "alignment.json"), encoding="utf-8"))["words"]
ch = [(c, w["start_s"], w["end_s"]) for w in words if w.get("start_s") is not None
      for c in str(w["word"]) if re.match(r"[ぁ-ゟ゠-ヿ一-龯]", c)]
s = "".join(c for c, _, _ in ch)
HOOK = "なまむぎなまごめなまたまご"
hooks = [[t for _, t, _ in ch[m.start():m.end()]] for m in re.finditer(HOOK, s)]
ROM, EN = "Nama mugi, nama gome, nama tamago", "Raw wheat, raw rice, raw egg!"
starts = [h[0] for h in hooks]

def hook(i, t1, count=None):
    h = hooks[i]
    return {"id": f"K{i}", "t0": round(h[0], 3), "t1": round(t1, 3), "rom": ROM, "th": HOOK, "words": True,
            "syl": [round(x, 3) for x in h], "en": EN, **({"count": count} if count else {})}

L = [hook(0, starts[1], "HOOK"), hook(1, 5.86),
     {"id": "Q1", "t0": 5.86, "t1": 9.6, "rom": "Can you say it 3x fast?", "size": 24, "cta": True},
     {"id": "E1", "t0": 9.6, "t1": 12.3, "rom": "Japanese is easy, innit?"},
     {"id": "Q2", "t0": 18.95, "t1": starts[2], "rom": "Say it three times fast... GO!", "size": 24, "cta": True}]
counts = {2: "1x", 3: "2x", 4: "3x"}
ends = starts[1:] + [48.45]
for i in range(2, len(hooks) - 3):
    L.append(hook(i, min(ends[i], 48.45), counts.get(i)))
L += [{"id": "V1", "t0": 48.45, "t1": 50.15, "rom": "Midnight sushi bar and the chef is going fast", "th": "ซูชิบาร์ตอนเที่ยงคืน เชฟมือไวสุดๆ", "rom_en": True},
      {"id": "V2", "t0": 50.15, "t1": 52.05, "rom": "Raw egg on the rice, can your tongue last?", "th": "ไข่ดิบบนข้าว ลิ้นจะไหวมั้ย?", "rom_en": True},
      {"id": "F1", "t0": 52.05, "t1": 54.2, "rom": "Nama mugi, nama gomi, nama tama... go?!", "th": "なまむぎ なまごみ なまたま… ご?!", "en": "(raw GARBAGE?!)", "fail": True},
      {"id": "FIX", "t0": 54.2, "t1": starts[-3] - 0.05 if starts[-3] - 54.2 > 1 else 56.75, "rom": "Chigau! Nama mugi, nama gome, nama tamago!", "th": "ちがう! " + HOOK + "!", "en": "No! " + EN}]
n = len(hooks)
L.append(hook(n - 2, starts[n - 1]))
L.append(hook(n - 1, 60.4))
L.append({"id": "END", "t0": 60.4, "t1": sj["duration"], "rom": "Your turn! Say it 3x fast", "th": HOOK, "size": 22, "cta": True})
sj["lines"] = L
sj["drop_t"] = round(starts[7], 3)          # full beat comes in with the 8th hook (bar map: drop from bar 20)
sj["fail"] = [52.05, 54.2]
sj["line_kanji"] = "生麦生米生卵"
D0, dur = sj["drop_t"], sj["duration"]
sj["night"] = [[0.0, 0.05], [D0 - 0.1, 0.05], [D0 + 0.1, 0.92], [dur, 0.92]]
sj["poses"] = [[0, 5.86, "hype", "happy"], [5.86, 12.3, "shrug", "smug"], [12.3, 18.95, "point", "happy"],
               [18.95, 28.86, "scratch", "smug"], [28.86, D0, "hype", "laugh"], [D0, 52.05, "scratch", "laugh"],
               [52.05, 54.2, "fail", "fail"], [54.2, 60.4, "hype", "laugh"], [60.4, dur + 1, "point", "smug"]]
json.dump(sj, open(os.path.join(D, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for l in L: print(f"{l['t0']:6.2f}-{l['t1']:6.2f} {l['id']:4s} {l.get('count','')} {l.get('th', l['rom'])[:30]}")
print("hooks", len(hooks), "drop", sj["drop_t"])
