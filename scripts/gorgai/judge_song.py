#!/usr/bin/env python3
"""Gemini Audio Judge: listens to Suno takes and picks the clearest, grooviest winner automatically.

Usage:
  python3 scripts/gorgai/judge_song.py <slug> <take1.mp3> [take2.mp3 ...]
  python3 scripts/gorgai/judge_song.py <slug> <takes_dir>
"""
import argparse
import glob
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, config, find_cat, gemini_analyze, now_utc, save_json


def judge_take(path, ep):
    words_summary = ", ".join(f'{w["en"]}={w["th"]} ({w["rom"]})' for w in ep["words"])
    prompt = f"""You are the executive audio producer for a viral Thai tongue-twister UK Garage Reels channel (DJ Gor Gai).
Listen carefully to the first 90 seconds of this Suno take for the Thai tongue-twister:
- Thai line: {ep['line_th']}
- Romanization: {ep['line_rom']}
- Trap words that MUST sound clearly distinct: {ep['trap']['th']} ({ep['trap']['explain']})
- Expected word glosses: {words_summary}

Evaluate for viral Thai-English UK Garage Reels (note: playful London-Thai accent is expected and fun; only penalize severely if the Thai phrase is completely unintelligible, skipped, or replaced with English). Return ONLY valid JSON with these exact keys:
{{
  "thai_clarity_score": <int 1-10, where 5+ = recognizable Thai tongue-twister with fun accent, 8+ = crystal-clear native Thai>,
  "trap_words_distinct": <bool, true only if the trap words are pronounced distinctly rather than garbled>,
  "energy_groove_score": <int 1-10, UK 2-step garage bounce & vocal charisma>,
  "intro_instrumental_sec": <float, seconds of pure instrumental BEFORE the first Thai hook vocal starts>,
  "hook_start_sec": <float, exact timestamp when the main Thai hook line first starts singing>,
  "recommended_end_sec": <float, clean bar/beat stop between 42 and 78 seconds after hook_start_sec>,
  "estimated_bpm": <float, e.g. 135.0>,
  "issues": [<short strings listing any pronunciation glitches, wrong words, or awkward pauses>],
  "verdict_note": "<1-sentence summary>"
}}"""
    res = gemini_analyze([path], prompt)
    res["file"] = os.path.abspath(path)
    # Composite score prioritizes Thai clarity, distinct trap words, short intro, and groove
    clarity = float(res.get("thai_clarity_score", 0))
    energy = float(res.get("energy_groove_score", 0))
    distinct_bonus = 2.0 if res.get("trap_words_distinct") else -4.0
    intro_penalty = min(1.5, max(0.0, float(res.get("intro_instrumental_sec", 0)) - 2.0) * 0.15)
    res["composite_score"] = round(clarity * 0.65 + energy * 0.35 + distinct_bonus - intro_penalty, 2)
    return res


def collect_files(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for ext in ("*.mp3", "*.wav", "*.m4a"):
                out.extend(sorted(glob.glob(os.path.join(p, ext))))
        elif os.path.isfile(p):
            out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("inputs", nargs="+", help="Audio take files or directory of takes")
    ap.add_argument("--force", action="store_true", help="Pick best take even if below min_audio_clarity")
    a = ap.parse_args()

    cfg = config()["qa"]
    ep = find_cat(a.slug)
    files = collect_files(a.inputs)
    if not files:
        raise SystemExit("No audio take files found.")

    results = []
    for f in files:
        print(f"Judging {os.path.basename(f)} ...")
        r = judge_take(f, ep)
        results.append(r)
        print(
            f"  clarity={r.get('thai_clarity_score')}/10 distinct={r.get('trap_words_distinct')} "
            f"groove={r.get('energy_groove_score')}/10 intro={r.get('intro_instrumental_sec')}s "
            f"score={r['composite_score']} | {r.get('verdict_note', '')}"
        )

    results.sort(key=lambda x: -x["composite_score"])
    best = results[0]
    passed = (
        best.get("thai_clarity_score", 0) >= cfg["min_audio_clarity"]
        and (best.get("trap_words_distinct") or not cfg["require_distinct_trap"])
    )

    ep_dir = os.path.join(EPISODES_DIR, a.slug)
    os.makedirs(ep_dir, exist_ok=True)
    report = {
        "slug": a.slug,
        "judged_at": now_utc(),
        "passed": passed,
        "winner": best["file"] if (passed or a.force) else None,
        "takes": results,
    }
    save_json(os.path.join(ep_dir, "audio_judge.json"), report)

    if not passed and not a.force:
        print(
            f"AUDIO JUDGE FAILED: best take scored clarity={best.get('thai_clarity_score')} "
            f"(need >= {cfg['min_audio_clarity']}) distinct={best.get('trap_words_distinct')}. "
            "Generate more Suno takes and retry."
        )
        sys.exit(1)

    dst = os.path.join(ep_dir, "song.mp3")
    if os.path.abspath(best["file"]) != os.path.abspath(dst):
        shutil.copy2(best["file"], dst)
    print(f"WINNER={dst} (score={best['composite_score']})")


if __name__ == "__main__":
    main()
