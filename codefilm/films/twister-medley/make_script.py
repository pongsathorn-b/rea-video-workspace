"""Film script for the medley: each segment's subtitle lines mapped from its source song's script.json onto the medley
timeline (medley.json from scripts/gorgai/medley.py build), plus the per-song dance and stage look. Writes script.json."""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(D, "medley.config.json"))); med = json.load(open(os.path.join(D, "medley.json")))
T = med["bpm"]; BAR = med["bar"]
EN = {   # the twister's meaning, for lines whose script has no translation
    "tatee": "Tatee falls off the palm, a stump jabs his bum, he dies under the palm!",
    "soldier": "The soldier holds a gun, carries cement to plaster a building!",
    "clam": "Granny Mii keeps clams, Granny Moi keeps a bear!",
    "taro": "Eat yam, it sticks to your gums; eat taro, it sticks to your teeth!",
    "bowl": "Green bowl upside down in the morning, white bowl upside down at night!",
    "giant": "Big giant chases small giant, small giant chases big giant!",
}
LOOK = {   # stage world on the LED wall, light colours, and the dance everyone does
    "tatee": dict(world="palm", lights=["#ffb23f", "#ff6f3c"], dance="palm"),
    "soldier": dict(world="site", lights=["#9be15d", "#ffd23f"], dance="salute"),
    "clam": dict(world="sea", lights=["#5fd3ff", "#ff7fbf"], dance="clam"),
    "taro": dict(world="field", lights=["#b58cff", "#ffd27f"], dance="chew"),
    "bowl": dict(world="market", lights=["#4fe08a", "#ffffff"], dance="flip"),
    "giant": dict(world="night", lights=["#ff3f6c", "#6f7bff"], dance="stomp"),
}
lines, segs = [], []
for i, s in enumerate(med["segments"]):
    k = s["song"]; sc_cfg = cfg["songs"][k]; sc = json.load(open(os.path.join(D, sc_cfg["script"])))
    c0 = sc.get("clip0", 0) or 0; r = T / sc_cfg["bpm"]; B = 240 / sc_cfg["bpm"]; a = s["src_bars"][0]
    src_a = sc_cfg["downbeat"] + a * B
    m = lambda t: round(s["bar_a_at"] + (t + c0 - src_a) / r, 3)
    t0, t1 = s["t0"], s["t1"]
    segs.append(dict(song=k, label=s["label"], t0=t0, t1=t1, bar_a_at=s["bar_a_at"], finale=(i == len(med["segments"]) - 1), **LOOK[k]))
    for l in sc["lines"]:
        if l.get("cue") or l["id"].startswith("X"): continue
        a0, a1 = m(l["t0"]), m(l["t1"])
        if a1 <= t0 + 0.15 or a0 >= t1 - 0.15: continue
        n = dict(id=f"{k}-{l['id']}", song=k, t0=max(a0, t0), t1=min(a1, t1), rom=l.get("rom", ""))
        if l.get("th"): n["th"] = l["th"]
        n["en"] = l.get("en") or (EN[k] if l.get("th") and not l.get("fail") else None)
        if l.get("syl"): n["syl"] = [m(x) for x in l["syl"]]
        for f in ("size", "cta", "fail", "count"):
            if l.get(f): n[f] = l[f]
        if n["en"] is None: n.pop("en")
        lines.append(n)
lines.sort(key=lambda l: l["t0"])
for x, y in zip(lines, lines[1:]):
    if x["t1"] > y["t0"]: x["t1"] = round(max(x["t0"] + 0.2, y["t0"] - 0.03), 3)
lines = [l for l in lines if l["t1"] - l["t0"] > 0.25]
if med["duration"] - lines[-1]["t1"] >= 2.2:   # outro: no text-free tail (QA rule)
    lines.append(dict(id="OUTRO", song=lines[-1]["song"], t0=round(lines[-1]["t1"] + 0.05, 3), t1=round(med["duration"], 3),
                      rom="Which dance will you do?", th="เต้นท่าไหนได้บ้างเมนต์มาเลย", en="Pick one, film it, tag @itsgorgai", cta=True))
out = dict(bpm=T, bar=BAR, origin=round(med["segments"][0]["bar_a_at"] % BAR, 3), fps=30, width=1920, height=1080,
           duration=med["duration"], segments=segs, lines=lines)
json.dump(out, open(os.path.join(D, "script.json"), "w"), ensure_ascii=False, indent=1)
gaps, end = [], 0
for l in lines:
    if l["t0"] - end >= 2.2: gaps.append((round(end, 1), round(l["t0"], 1)))
    end = max(end, l["t1"])
print(len(lines), "lines; gaps >= 2.2 s:", gaps)
