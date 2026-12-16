#!/usr/bin/env python3
"""ranong-rayong: subtitles from Suno's per-character timings (auto_script mapped hooks to the wrong places).
Run after auto_script.py; rewrites lines, cards, drop_t, fail, night and poses in script.json."""
import json, os, re
D = os.path.dirname(os.path.abspath(__file__))
sj = json.load(open(os.path.join(D, "script.json"), encoding="utf-8"))
words = json.load(open(os.path.join(D, "alignment.json"), encoding="utf-8"))["words"]
ch = [(c, w["start_s"]) for w in words if w.get("start_s") is not None for c in str(w["word"]) if re.match(r"[ก-๙]", c)]
s = "".join(c for c, _ in ch)
HOOK = "ระนองระยองยะลา"
SYL0 = [0, 2, 5, 7, 10, 12]                       # char offsets of ระ นอง ระ ยอง ยะ ลา
hooks = [[ch[m.start() + k][1] for k in SYL0] for m in re.finditer(HOOK, s)]
ROM, EN = "Ra-nong, Ra-yong, Ya-la!", "Ranong, Rayong, Yala! (3 Thai provinces)"
hooks.pop(2)                                       # 3rd match is the gloss Q&A (ระนอง? ระยอง? ยะลา?), not a hook
st = [h[0] for h in hooks]
print("hooks", [round(x, 2) for x in st])
# hook 7 (after the drop hook): Suno stretched its first 'ระ' over 37.9-41; the sung line is at ~42.6
h7 = hooks[6]; h7[0] = round(h7[2] - 0.2, 3); h7[1] = round(h7[2] - 0.1, 3)

def hook(i, t0, t1, count=None, iid=None):
    return {"id": iid or f"K{i}", "t0": round(t0, 3), "t1": round(t1, 3), "rom": ROM, "th": HOOK, "words": True,
            "syl": [round(x, 3) for x in hooks[i]], "en": EN, **({"count": count} if count else {})}

L = [hook(0, 0.0, 3.6, "HOOK"), hook(1, 3.6, 6.25),
     {"id": "Q1", "t0": 6.25, "t1": 9.38, "rom": "Can you say it 3x fast?", "size": 24, "cta": True},
     {"id": "E1", "t0": 9.38, "t1": 11.1, "rom": "Thai is easy, innit?"},
     {"id": "Q2", "t0": 19.1, "t1": 24.45, "rom": "Say it three times fast... GO!", "size": 24, "cta": True},
     hook(2, 24.45, 27.7, "1x"), hook(3, 27.7, 30.9, "2x"), hook(4, 30.9, 32.6, "3x"),
     {"id": "GG", "t0": 32.6, "t1": 34.2, "rom": "Gor Gai on the decks!", "size": 26, "cta": True},
     hook(5, 34.2, 37.9, "DROP"), hook(6, 37.9, 43.55),
     {"id": "V1", "t0": 43.55, "t1": 45.98, "rom": "Hop on the tour bus, down south and back east", "th": "ขึ้นรถทัวร์ไปใต้แล้ววนกลับไปตะวันออก", "rom_en": True},
     {"id": "V2", "t0": 45.98, "t1": 49.0, "rom": "Say the provinces 3x, tongue so twisted the bus got lost", "th": "พูดชื่อจังหวัดสามรอบลิ้นพันจนรถหลงทาง", "rom_en": True},
     {"id": "F1", "t0": 49.0, "t1": 50.2, "rom": "Ra-yong, Ra-la, Ya-nong?!", "th": "ระยองระลายะนอง?!", "en": "(where are we?!)", "fail": True},
     {"id": "F2", "t0": 50.2, "t1": 51.6, "rom": "Ra-yong, Ra-la, Ya-nong?!", "th": "ระยองระลายะนอง?!", "en": "(the bus is LOST!)", "fail": True},
     {"id": "FIX", "t0": 51.6, "t1": 55.45, "rom": "Mai chai! " + ROM, "th": "ไม่ใช่!" + HOOK + "!", "en": "No! " + EN},
     hook(8, 55.45, 58.75), hook(9, 58.75, 61.6),
     {"id": "END", "t0": 61.6, "t1": sj["duration"], "rom": "Your turn! Say it 3x fast", "th": HOOK, "size": 22, "cta": True}]
sj["lines"] = L
sj["cards"] = [
    {"id": "G0", "t0": 11.1, "t1": 12.9, "q": "Ranong?", "rom": "Ra-nong", "th": "ระนอง", "pop": 12.2},
    {"id": "G1", "t0": 12.9, "t1": 14.58, "q": "Rayong?", "rom": "Ra-yong", "th": "ระยอง", "pop": 13.7},
    {"id": "G2", "t0": 14.58, "t1": 16.15, "q": "Yala?", "rom": "Ya-la", "th": "ยะลา", "pop": 14.95},
    {"id": "G_TRAP", "t0": 16.15, "t1": 19.1, "q": "R... Y... L...", "rom": "Ra-nong · Ra-yong · Ya-la", "th": "ร · ย · ล", "pop": 16.6, "easy": 18.9}]
sj["drop_t"] = 34.2
sj["fail"] = [49.0, 51.6]
D0, dur = sj["drop_t"], sj["duration"]
sj["night"] = [[0.0, 0.1], [D0 - 0.1, 0.1], [D0 + 0.1, 0.92], [dur, 0.92]]
sj["poses"] = [[0, 6.25, "hype", "happy"], [6.25, 11.1, "shrug", "smug"], [11.1, 19.1, "point", "happy"],
               [19.1, 24.45, "scratch", "smug"], [24.45, D0, "hype", "laugh"], [D0, 49.0, "scratch", "laugh"],
               [49.0, 51.6, "fail", "fail"], [51.6, 61.6, "hype", "laugh"], [61.6, dur + 1, "point", "smug"]]
json.dump(sj, open(os.path.join(D, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for l in L: print(f"{l['t0']:6.2f}-{l['t1']:6.2f} {l['id']:4s} {l.get('count',''):4s} {l.get('syl','')} {l.get('th', l['rom'])[:30]}")
