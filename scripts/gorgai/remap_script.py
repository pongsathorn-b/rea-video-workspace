#!/usr/bin/env python3
"""Move a hand-made script.json onto the gap-closed song (close_gaps.py cuts), keeping every caption,
card, shot and pose that was written for the original take.

  python3 scripts/gorgai/remap_script.py <slug> <old_script.json>

Times come through alignment.json["gaps_closed"]["cuts"]; a time inside a cut lands on the cut. Lines or
cards left shorter than 0.6 s are dropped (they sat on removed bars). venv and duration come from the
script.json auto_script.py just wrote for the edited song, so mouths follow the edited vocal.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.join(HERE, "..", "..", "codefilm", "films", "gorgai-auto", "episodes")


def main():
    slug, old_path = sys.argv[1], sys.argv[2]
    d = os.path.join(EP, slug)
    cuts = json.load(open(os.path.join(d, "alignment.json"), encoding="utf-8"))["gaps_closed"]["cuts"]
    new = json.load(open(os.path.join(d, "script.json"), encoding="utf-8"))
    old = json.load(open(old_path, encoding="utf-8"))
    c0 = float(old.get("clip0") or 0.0)

    def m(t):  # clip time -> clip time in the edited song
        s, d_ = t + c0, 0.0
        for a, b in cuts:
            if s >= b:
                d_ += b - a
            elif s >= a:
                return round(a - d_ - c0, 3)
        return round(s - d_ - c0, 3)

    out = dict(old)
    dur = new["duration"]
    for key in ("lines", "cards"):
        items = []
        for it in old.get(key, []):
            it = dict(it)
            for k in ("t0", "t1", "pop"):
                if k in it:
                    it[k] = min(dur, m(it[k]))
            if it["t1"] - it["t0"] >= 0.6:
                items.append(it)
        out[key] = items
    out["shots"] = [dict(s, t0=m(s["t0"]), t1=min(dur, m(s["t1"]))) for s in old.get("shots", [])]
    out["shots"] = [s for s in out["shots"] if s["t1"] - s["t0"] >= 0.5]
    out["poses"] = [[m(p[0]), min(dur + 1, m(p[1])), *p[2:]] for p in old.get("poses", [])]
    out["poses"] = [p for p in out["poses"] if p[1] - p[0] >= 0.3]
    out["night"] = [[m(t), v] for t, v in old.get("night", [])]
    bar, org = old["bar"], old["origin"]
    if old.get("music"):
        out["music"] = {k: [[round((m(org + a * bar) - org) / bar), round((m(org + b * bar) - org) / bar)]
                            for a, b in v] for k, v in old["music"].items()}
    for k in ("drop_t",):
        if k in old:
            out[k] = m(old[k])
    if old.get("fail"):
        out["fail"] = [m(t) for t in old["fail"]]
    out["duration"], out["venv"] = dur, new["venv"]
    out["remapped_from"] = {"cuts": cuts, "old_duration": old["duration"]}
    json.dump(out, open(os.path.join(d, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for l in out["lines"]:
        print(f"{l['t0']:6.1f}-{l['t1']:6.1f} {l['id']:5s} {l.get('th', '')[:30]}")
    print("shots", [(s["name"], s["t0"], s["t1"]) for s in out["shots"]])
    print("music", out.get("music"), "drop", out.get("drop_t"), "fail", out.get("fail"), "dur", dur)


if __name__ == "__main__":
    main()
