#!/usr/bin/env python3
"""Code audio judge: picks the best Suno take by measurement, with no model listening to the song.

Two sources, both free and repeatable:
  ffmpeg + numpy DSP  duration, silence, BPM/bar grid, vocal envelope, drum bars (`auto_script.dsp_analyse`)
  Suno lyric alignment  the words actually sung and when, per clip id, so the Thai line is checked exactly
                        instead of being guessed by ear

Usage:
  python3 scripts/gorgai/judge_song.py <slug> <take1.mp3> [take2.mp3 ...]
  python3 scripts/gorgai/judge_song.py <slug> <takes_dir>

A take file is tied to its Suno clip by its name (`<clip-id-or-first-8-chars>.mp3`), as
suno_composio.py saves it; the clip's account comes from episodes/<slug>/suno_takes.json.
Without alignment the Thai line cannot be checked, so the judge fails unless --force.
Writes episodes/<slug>/audio_judge.json and copies the winner to episodes/<slug>/song.mp3.
"""
import argparse
import difflib
import glob
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auto_script import dsp_analyse
from common import EPISODES_DIR, config, find_cat, load_json, now_utc, save_json

NOT_THAI = re.compile(r"[^฀-๿가-힣ぁ-ゟ゠-ヿ一-龯]")  # Thai, Hangul (lang "ko"), kana/kanji (lang "ja")
MIN_DURATION = 20.0
MAX_SILENCE = 3.0


def thai_only(s):
    return NOT_THAI.sub("", s or "")


def trap_words(ep):
    """The episode's trap words, from `trap.th` ("ผัด ≠ ฟัก" or "หอย · ปลา · ปู")."""
    parts = [thai_only(p) for p in re.split(r"[≠·,/]", ep["trap"]["th"])]
    return [p for p in parts if p]


def measure(path):
    """Local audio facts. No model involved."""
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip() or 0)
    sil = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", "silencedetect=n=-45dB:d=1.5",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    silences = [float(x) for x in re.findall(r"silence_duration: ([0-9.]+)", sil)]
    d = dsp_analyse(path)
    env = d["env"]
    loud = [v for v in env if v > 0.25]
    bars = max(1, int(d["duration_raw"] / d["bar"]))
    drum_bars = sum(b - a + 1 for a, b in d["drums_ranges"])
    return {
        "duration": round(dur, 2),
        "max_silence": round(max(silences), 2) if silences else 0.0,
        "estimated_bpm": d["bpm"],
        "bar": d["bar"],
        "origin": d["origin"],
        "vocal_activity": round(len(loud) / max(1, len(env)), 3),
        "drum_cover": round(min(1.0, drum_bars / bars), 3),
        "first_onset_sec": round(d["onsets"][0], 2) if d.get("onsets") else None,
    }


def clip_for(path, state):
    """Match a take file to its Suno clip id and account by file name."""
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    for t in state.get("takes", []):
        cid = t["id"]
        full = cid
        cid = cid.lower()
        if stem in (cid, cid[:8]) or stem.startswith(cid[:8]):
            return full, t.get("account")
    return None, None


def alignment(clip_id, account):
    """Suno's own word timings for the clip: free, no credit, not a listening model."""
    if not clip_id or not account:
        return None
    try:
        from suno_composio import poll
        d = poll("SUNO_MCP_AUDIO_LYRICS_ALIGNMENT", {"id": clip_id}, account,
                 lambda r: r.get("status") != "processing")
    except Exception as e:  # network, account or tool trouble: judge on audio alone
        print(f"  alignment unavailable: {str(e)[-120:]}")
        return None
    return d.get("words") if d.get("status") == "complete" else None


def lyric_checks(words, ep):
    """Compare the words Suno says were sung against the episode's Thai line. Exact, no ear involved."""
    placed = [w for w in words if w.get("success") and w.get("start_s") is not None]
    sung = thai_only("".join(str(w.get("word") or "") for w in words))
    line = thai_only(ep["line_th"])
    m = difflib.SequenceMatcher(None, line, sung).find_longest_match(0, len(line), 0, len(sung))
    run_ratio = round(m.size / len(line), 3) if line else 0.0

    traps, shares = {}, []
    for t in trap_words(ep):
        want, got = line.count(t), sung.count(t)
        traps[t] = {"in_line": want, "sung": got}
        if want:
            shares.append(got / want)
    # What code can prove about the traps: every one of them was sung, at comparable rates, AND the
    # whole line came back in the written order at least once, so the aligner placed the traps apart
    # rather than collapsing one into the other. This is an alignment fact, not a claim about timbre.
    hits = sung.count(line) if line else 0
    present = [t for t, v in traps.items() if v["in_line"]]
    if not present:
        distinct = None          # the line holds no trap word (e.g. silk-burn): nothing to check
    elif len(present) == 1:
        distinct = traps[present[0]]["sung"] > 0 and hits > 0
    else:
        distinct = min(shares) > 0 and max(shares) <= 2.0 * min(shares) and hits > 0

    return {
        "words": len(words),
        "placed_ratio": round(len(placed) / len(words), 2) if words else 0.0,
        "longest_line_run": run_ratio,
        "hook_exact_hits": hits,
        "traps": traps,
        "trap_words_distinct": distinct,
        "first_vocal_sec": round(placed[0]["start_s"], 2) if placed else None,
    }


def judge_take(path, ep, state):
    r = {"file": os.path.abspath(path), "issues": []}
    r.update(measure(path))
    clip_id, account = clip_for(path, state)
    r["clip_id"], r["account"] = clip_id, account
    words = alignment(clip_id, account)
    lc = lyric_checks(words, ep) if words else None
    r["lyrics"] = lc

    if r["duration"] < MIN_DURATION:
        r["issues"].append(f"only {r['duration']}s of audio")
    if r["max_silence"] > MAX_SILENCE:
        r["issues"].append(f"{r['max_silence']}s of silence inside the song")
    if r["vocal_activity"] < 0.1:
        r["issues"].append("almost no vocal energy (instrumental?)")

    if lc:
        # "Clarity" here is how much of the Thai line came back unbroken in Suno's alignment.
        r["thai_clarity_score"] = max(1, min(10, round(10 * lc["longest_line_run"])))
        r["trap_words_distinct"] = lc["trap_words_distinct"]
        r["intro_instrumental_sec"] = r["hook_start_sec"] = lc["first_vocal_sec"]
        if lc["hook_exact_hits"] == 0:
            r["issues"].append("the Thai line is never sung exactly as written")
        for t, c in lc["traps"].items():
            if c["in_line"] and not c["sung"]:
                r["issues"].append(f"trap word {t} never sung")
    else:
        r["thai_clarity_score"] = None
        r["trap_words_distinct"] = None
        r["intro_instrumental_sec"] = r["hook_start_sec"] = r["first_onset_sec"]
        r["issues"].append("no lyric alignment: the Thai line was not checked")

    # DSP proxy for bounce: how much of the song carries drums, and how busy the vocal is.
    r["energy_groove_score"] = max(1, min(10, round(10 * (0.6 * r["drum_cover"] + 0.4 * min(1.0, r["vocal_activity"] * 2)))))

    intro = r["hook_start_sec"] or 0.0
    if intro > 3:
        r["issues"].append(f"{intro:g}s before the first vocal (rule: hook on the first second)")
    end = (r["hook_start_sec"] or 0) + 78
    r["recommended_end_sec"] = round(min(r["duration"], max(42.0, end - (end - r["origin"]) % r["bar"])), 2)

    clarity = r["thai_clarity_score"] or 0
    r["composite_score"] = round(clarity * 0.65 + r["energy_groove_score"] * 0.35
                                 + (0.0 if r["trap_words_distinct"] is None else 2.0 if r["trap_words_distinct"] else -4.0)
                                 - min(1.5, max(0.0, intro - 2.0) * 0.15), 2)
    return r


def gate_fails(r, cfg):
    """Hard gates, applied to every take: the old code checked them on the top-scoring take only, so a
    broken take with a high score could fail the whole episode while a clean take sat right behind it."""
    f = []
    if r["duration"] < MIN_DURATION:
        f.append(f"duration {r['duration']}s < {MIN_DURATION}s")
    if r["max_silence"] > MAX_SILENCE:
        f.append(f"{r['max_silence']}s of silence inside")
    lc = r["lyrics"]
    if not lc:
        f.append("no lyric alignment")
        return f
    if lc["hook_exact_hits"] == 0:
        f.append("the line is never sung as written")
    if (r["thai_clarity_score"] or 0) < cfg["min_audio_clarity"]:
        f.append(f"clarity {r['thai_clarity_score']} < {cfg['min_audio_clarity']}")
    if cfg["require_distinct_trap"] and not r["trap_words_distinct"]:
        f.append("trap words not distinct")
    return f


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
    ap.add_argument("--force", action="store_true", help="Pick the best take even if it fails the checks")
    a = ap.parse_args()

    cfg = config()["qa"]
    ep = find_cat(a.slug)
    ep_dir = os.path.join(EPISODES_DIR, a.slug)
    state = load_json(os.path.join(ep_dir, "suno_takes.json"), {}) or {}
    files = collect_files(a.inputs)
    if not files:
        raise SystemExit("No audio take files found.")

    results = []
    for f in files:
        print(f"Judging {os.path.basename(f)} ...")
        r = judge_take(f, ep, state)
        results.append(r)
        lc = r["lyrics"] or {}
        print(f"  clarity={r['thai_clarity_score']}/10 (line run {lc.get('longest_line_run', '-')}) "
              f"distinct={r['trap_words_distinct']} groove={r['energy_groove_score']}/10 "
              f"intro={r['hook_start_sec']}s bpm={r['estimated_bpm']} dur={r['duration']}s "
              f"score={r['composite_score']}")
        for i in r["issues"]:
            print(f"    - {i}")

    for r in results:
        r["gate_fails"] = gate_fails(r, cfg)
    results.sort(key=lambda x: (not x["gate_fails"], x["composite_score"]), reverse=True)
    clean = [r for r in results if not r["gate_fails"]]
    best = (clean or results)[0]
    passed = bool(clean)

    os.makedirs(ep_dir, exist_ok=True)
    save_json(os.path.join(ep_dir, "audio_judge.json"), {
        "slug": a.slug, "judged_at": now_utc(), "judge": "code (dsp + suno alignment)",
        "passed": passed, "winner": best["file"] if (passed or a.force) else None, "takes": results,
    })

    if not passed and not a.force:
        print("AUDIO JUDGE FAILED: no take passed. Best take " + os.path.basename(best["file"]) + ": "
              + "; ".join(best["gate_fails"]) + ". Generate more Suno takes and retry, or pass --force.")
        sys.exit(1)

    for stale in ("song_full.mp3", "alignment_full.json"):  # close_gaps.py originals of an older winner
        if os.path.exists(os.path.join(ep_dir, stale)):
            os.remove(os.path.join(ep_dir, stale))
    words = alignment(best.get("clip_id"), best.get("account"))
    if words:  # auto_script maps the sections from these timings, so keep them with the episode
        save_json(os.path.join(ep_dir, "alignment.json"),
                  {"clip_id": best["clip_id"], "account": best["account"],
                   "fetched_at": now_utc(), "words": words})

    # Suno's own tempo for the winning take: close_gaps.py and auto_script.py read it as their BPM hint, so the
    # cuts and the film share one grid (ranong-rayong: DSP read 141.6/145, Suno 148, the cuts used 148).
    tk_path = os.path.join(ep_dir, "suno_takes.json")
    tk = load_json(tk_path) or {}
    win = next((x for x in tk.get("takes", []) if x.get("id") == best.get("clip_id")), None)
    if win and (win.get("analysis") or {}).get("bpm"):
        tk["bpm"] = float(win["analysis"]["bpm"])
        save_json(tk_path, tk)
    dst = os.path.join(ep_dir, "song.mp3")
    if os.path.abspath(best["file"]) != os.path.abspath(dst):
        shutil.copy2(best["file"], dst)
    print(f"WINNER={dst} (score={best['composite_score']})")


if __name__ == "__main__":
    main()
