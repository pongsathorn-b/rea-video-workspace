#!/usr/bin/env python3
"""Select the next DJ Gor Gai episode and generate exact Suno Advanced-mode prompt & lyrics.

Usage:
  python3 scripts/gorgai/plan.py                    # pick next unpublished episode & write suno_prompt.json
  python3 scripts/gorgai/plan.py --slug who-sells-eggs
  python3 scripts/gorgai/plan.py --list             # show queue status
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, catalogue, config, find_cat, lang_of, ledger, now_utc, save_json, style_for


def build_lyrics(ep):
    line = ep["line_th"]
    line2 = ep.get("line2_th")
    full_hook = f"{line}\n{line2}" if line2 else f"{line}\n{line}"
    seen, unique_gloss = set(), []
    for w in ep["words"]:
        key = (w["en"], w["th"])
        if key not in seen:
            seen.add(key)
            unique_gloss.append(f'{w["en"]}? {w["th"]}')
    trap_parts = [p.strip() for p in ep["trap"]["th"].replace("≠", " ").replace("·", " ").split() if p.strip()][:2]
    trap_line = f"{'... '.join(trap_parts)}... Easy?" if len(trap_parts) >= 2 else f'{ep["trap"]["th"]}... Easy?'
    verse = "\n".join(ep["verse"][:2])  # short: 4 rap lines left ~30 s with no hook (samlee, user 2026-12-15)
    fail_th = ep["fail_line"]["th"]
    chant_block = f"{line}\n{line2}\n{line}\n{line2}" if line2 else f"{line}\n{line}\n{line}"
    return f"""[Intro: vocals start immediately, hook, no instrumental]
{full_hook}
Can you say it three times fast?

[Break, beat stops]
[Spoken]
{lang_of(ep)["easy"]}

[Call and Response, light beat]
{chr(10).join(unique_gloss)}
{trap_line}

[Build-Up, no drums]
Say it three times fast. Go!
{chant_block}

[Drop, full beat, everyone chants the hook]
(Gor Gai on the decks!)
{full_hook}
[Verse, UK garage rap, short]
{verse}

[Spoken, confused, stumbling]
{fail_th}

[Second Voice, laughing]
{lang_of(ep)['no']}! {line}! {line2 or ''}

[Hook]
{full_hook}
Your turn! Say it three times fast!
[End]"""


def build_suno_payload(ep, cfg):
    s = cfg["suno"]
    return {
        "slug": ep["slug"],
        "title": ep["line_th"],
        "workspace": s["workspace"],
        "mode": s["mode"],
        "vocal_gender": s["vocal_gender"],
        "weirdness": s["weirdness"],
        "style_influence": s["style_influence"],
        "style": style_for(ep, s["style"]),
        "exclude_styles": s["exclude_styles"],
        "lyrics": build_lyrics(ep),
        "generated_at": now_utc(),
    }


def pick_next():
    led = ledger()
    done = {e["slug"] for e in led["episodes"] if e.get("status") in ("published", "ready", "rendered")}
    for ep in catalogue()["episodes"]:
        if ep["slug"] not in done and not ep.get("medley"):
            return ep
    raise SystemExit("All catalogue episodes have been used! Add more to gorgai/catalogue.json.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", help="Specific episode slug from gorgai/catalogue.json")
    ap.add_argument("--list", action="store_true", help="List all episodes and their status")
    a = ap.parse_args()

    cfg = config()
    led = ledger()
    by_slug = {e["slug"]: e for e in led["episodes"]}

    if a.list:
        for ep in catalogue()["episodes"]:
            st = by_slug.get(ep["slug"], {}).get("status", "queued")
            views = by_slug.get(ep["slug"], {}).get("stats", {}).get("views", "-")
            print(f"{ep['slug']:<22} {st:<10} {ep.get('theme', '-'):<13} views={str(views):<7} {ep['line_th']}")
        return

    ep = find_cat(a.slug) if a.slug else pick_next()
    payload = build_suno_payload(ep, cfg)
    out_dir = os.path.join(EPISODES_DIR, ep["slug"])
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "suno_prompt.json")
    save_json(out_path, payload)

    print(f"NEXT_EPISODE={ep['slug']}")
    print(f"SUNO_PROMPT={out_path}")
    print(f"TITLE={payload['title']}")
    print(f"WORKSPACE={payload['workspace']}")
    print(f"THEME={ep['theme']}")


if __name__ == "__main__":
    main()
