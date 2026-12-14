"""monkey-longan: finish script.json after `auto_script.py --map song_map_manual.json`.
Suno's alignment is right only for the first two hooks, so: hook karaoke from those measured syllables (H1/H2) and the
same 12-syllable rhythm on the 2-bar grid for the chant; English verse and shouted lines from whisper word stamps;
cue captions (never lyrics) where nothing is sung for 2.2 s or more. Run again after auto_script (it rewrites lines)."""
import json, os
D = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(D, "script.json")
S = json.load(open(P)); EN = S["line_en"]
H1 = [1.711, 2.065, 2.394, 2.716, 2.93, 3.255, 3.536, 3.733, 3.942, 4.085, 4.198, 4.541]   # Suno alignment (fits the onsets)
H2 = [4.99, 5.421, 5.748, 6.064, 6.204, 6.498, 6.894, 7.05, 7.308, 7.438, 7.558, 7.902]
TPL = [x - 1.695 for x in H1]                                                                # offsets from the bar line
L = {l["id"]: l for l in S["lines"]}
L["H1"]["syl"], L["H2"]["syl"] = H1, H2
for k in ("H1", "H2", "C0", "C1", "C2"):
    L[k]["en"] = EN
for k, b in (("C0", 35.593), ("C1", 38.983), ("C2", 42.373)):
    L[k]["syl"] = [round(b + x, 3) for x in TPL]
L["F1"]["t1"] = 76.4; L["END"]["t0"] = 76.4
cue = lambda i, a, b, **kw: dict(id=f"X{i}", t0=a, t1=b, cue=True, **kw)
add = [
    cue(0, 12.95, 15.85, rom="Big monkey → small longan 🐒", en="Small monkey → BIG longan 🍈"),
    dict(id="E2", t0=17.7, t1=18.4, rom="Thai is easy, innit?"),
    cue(1, 29.3, 32.0, rom="Yai · Lek · Lam-yai", th="ใหญ่ · เล็ก · ลำไย", en="big · small · longan"),
    dict(id="Q0", t0=32.0, t1=33.85, rom="FASTER!", size=34, cta=True),
    cue(2, 45.8, 49.15, rom="Big? Small? Longan? 🤯", size=22),
    cue(3, 49.15, 52.54, rom="Ling yai yok lam-yai lek...", th="ลิงใหญ่ยกลำไยเล็ก", en="Big monkey lifts a small longan"),
    cue(4, 52.54, 55.93, rom="...ling lek yok lam-yai yai!", th="ลิงเล็กยกลำไยใหญ่", en="small monkey lifts a big longan"),
    cue(5, 55.93, 59.32, rom="Say it 3x fast!", size=24, cta=True),
    cue(6, 59.32, 60.9, rom="Comment your try! 👇", size=22),
    dict(id="DJ", t0=60.9, t1=62.6, rom="GOR GAI ON THE DECKS! 🐓", size=22, cta=True),
    dict(id="D_", t0=62.6, t1=65.3, rom="COCK-A-DOODLE-DOO!", size=26, cta=True),
    dict(id="D0", t0=65.3, t1=67.42, rom="Big monkey lifts a longan tiny as a pea", size=17),
    dict(id="D1", t0=67.42, t1=69.06, rom="Little monkey lifts a longan bigger than a tree", size=17),
    dict(id="D2", t0=69.06, t1=70.78, rom="Swap 'em round, swap 'em round, now they're throwing it at me", size=17),
    dict(id="D3", t0=70.78, t1=73.05, rom="Said it three times fast and my tongue lost the fight", size=17),
]
S["lines"] = sorted([l for l in S["lines"] if not l["id"].startswith(("X", "D"))] + add, key=lambda l: l["t0"])
# DJ: decks at the hook, point on the cards, hype in the build, scratch at the drop, fail, point at the end
S["poses"] = [[0, 8.4, "idle", "happy"], [8.4, 12.9, "point", "happy"], [12.9, 18.4, "shrug", "smug"], [18.4, 29.3, "point", "happy"],
              [29.3, 35.6, "hype", "laugh"], [35.6, 45.8, "idle", "happy"], [45.8, 60.9, "hype", "laugh"], [60.9, 73.05, "scratch", "smug"],
              [73.05, 76.4, "fail", "fail"], [76.4, 78.5, "point", "happy"]]
S["lines_synced"] = "fix_lines.py (hand map, see song_map_manual.json note)"
json.dump(S, open(P, "w"), ensure_ascii=False, indent=1)
gaps, ev = [], sorted([(l["t0"], l["t1"]) for l in S["lines"]] + [(c["t0"], c["t1"]) for c in S["cards"]])
end = 0
for a, b in ev:
    if a - end >= 2.2: gaps.append((round(end, 2), round(a, 2)))
    end = max(end, b)
print("lines", len(S["lines"]), "gaps>=2.2s:", gaps or "none")
