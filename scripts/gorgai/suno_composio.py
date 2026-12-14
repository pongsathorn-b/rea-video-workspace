#!/usr/bin/env python3
"""Suno through Composio (toolkit suno_mcp): make the episode's takes, check them, try to download the best.

No browser. Checks use Suno's own tools, so no MP3 is needed and no credits are spent:
  listen     Suno's music agent answers the same JSON questions as judge_song.py (clarity, trap words, groove)
  alignment  word timings: were the lyrics sung, where does the first vocal start (= intro length)
  analysis   measured BPM, key, genre labels

Usage:
  python3 scripts/gorgai/suno_composio.py accounts                        # every Suno connection: user, credits, downloads left
  python3 scripts/gorgai/suno_composio.py generate <slug> [--batches 1]   # 10 credits per batch, 2 takes each; checks them after
                                     # picks an account with credits AND a download credit; stops if none (--allow-no-download)
  python3 scripts/gorgai/suno_composio.py validate <slug> [--ids ID ... --account A]  # re-check takes in suno_takes.json, or any clip ids
  python3 scripts/gorgai/suno_composio.py download <slug> [--id ID] [--confirm]

Needs episodes/<slug>/suno_prompt.json (plan.py). Results: episodes/<slug>/suno_takes.json.
Download costs one suno.com download credit: without --confirm it only reports `requires_credit` (exit 3).
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, config, extract_json, find_cat, lang_of, load_json, now_utc, save_json

CREDITS_PER_BATCH = 10


TRANSIENT = ("not_found", "concurrency_limit", "429", "503", "processing")


def call(slug, data, account, timeout=120, tries=3):
    """One Suno tool call on one named connection. Always name it: with several Suno connections an unnamed call
    lands on any of them, and a song of another account answers `not_found` (seen 2026-12-10)."""
    for n in range(tries):
        cmd = ["composio", "execute", slug, "--account", account, "-d", json.dumps(data, ensure_ascii=False)]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        try:  # composio exits non-zero on a tool error, with the JSON still on stdout
            res = extract_json(p.stdout)
        except ValueError:
            res = {"successful": False, "error": (p.stdout + p.stderr)[-400:]}
        if res.get("successful"):
            return res["data"]
        err = str(res.get("error"))
        if n + 1 == tries or not any(k in err for k in TRANSIENT):
            raise RuntimeError(f"{slug}: {err[-300:]}")
        time.sleep(10 * (n + 1))


def poll(slug, data, account, done, every=10, limit=600):
    """Call `slug` until done(result) is true or `limit` seconds pass; return the last result."""
    t0 = time.time()
    while True:
        d = call(slug, data, account, timeout=180)
        if done(d) or time.time() - t0 > limit:
            return d
        time.sleep(every)


def accounts():
    """Every active Suno connection with its suno.com user, song credits and download credits left."""
    res = subprocess.run(["composio", "link", "suno_mcp", "--list"], capture_output=True, text=True, timeout=60)
    out = []
    for it in extract_json(res.stdout)["items"]:
        if it.get("status") != "ACTIVE" or it.get("is_disabled"):
            continue
        a = it["word_id"]
        try:
            s = call("SUNO_MCP_ACCOUNT_USAGE", {}, a)["suno_account"]
            me = call("SUNO_MCP_ACCOUNT_ME", {}, a)
        except RuntimeError as e:
            print(f"  {a}: skipped ({str(e)[-80:]})")
            continue
        out.append({"account": a, "user": me.get("handle"), "plan": s["plan"]["name"],
                    "credits": s["credits_remaining"], "downloads": s["download_credits_remaining"]})
    for x in out:
        print(f"  {x['account']:<26} {x['user'] or '?':<20} {x['plan']:<8} credits={x['credits']:<5} downloads={x['downloads']}")
    return out


def pick_account(need, allow_no_download):
    """Generate only where the song can also be downloaded later: a song downloads only from its own account,
    and download credits run out (daily) before song credits do."""
    accs = [a for a in accounts() if a["credits"] >= need]
    ok = [a for a in accs if a["downloads"] > 0]
    if ok:
        return max(ok, key=lambda a: (a["downloads"], a["credits"]))["account"]
    if allow_no_download and accs:
        best = max(accs, key=lambda a: a["credits"])["account"]
        print(f"No account can download now; --allow-no-download: generating on {best} (download by hand later)")
        return best
    raise SystemExit(f"No Suno account has {need} credits AND a download credit left. Wait for the download quota "
                     "to reset, connect another account (composio link suno_mcp), or pass --allow-no-download.")


def take_account(state, clip_id, default):
    for t in state["takes"]:
        if t["id"] == clip_id and t.get("account"):
            return t["account"]
    if not default:
        raise SystemExit(f"Which account owns {clip_id}? Pass --account (see: suno_composio.py accounts)")
    return default


def paths(slug):
    d = os.path.join(EPISODES_DIR, slug)
    return d, os.path.join(d, "suno_prompt.json"), os.path.join(d, "suno_takes.json")


def judge_question(ep):
    words = ", ".join(f'{w["en"]}={w["th"]} ({w["rom"]})' for w in ep["words"])
    lang = lang_of(ep)["name"]
    return f"""This is a {lang} tongue-twister UK garage song for a Reels channel.
{lang} hook line: {ep['line_th']} ({ep['line_rom']}). Trap words that must sound clearly distinct: {ep['trap']['th']} ({ep['trap']['rom']}).
Expected word glosses: {words}.
The hook has exactly {len(ep['syllables'])} syllables: {' '.join(ep['syllables'])}. Count them in every repetition you hear; a skipped or swallowed syllable is a wrong word (list it in issues and set trap_words_distinct false if it is ever dropped). A playful London accent is expected; penalize only if the {lang} is unintelligible, skipped or replaced with English.
Listen to the first 90 seconds. End with a JSON block with: thai_clarity_score (int 1-10, 5+ recognizable {lang}, 8+ crystal-clear native {lang}),
trap_words_distinct (bool), energy_groove_score (int 1-10, UK 2-step bounce and vocal charisma), hook_start_sec (float, when the {lang} hook is first sung),
issues (list of short strings: pronunciation glitches, wrong or skipped words, awkward pauses)."""


def check_take(clip_id, ep, listen_id, acc):
    ret = call("SUNO_MCP_AUDIO_RETRIEVE", {"id": clip_id}, acc)
    meta = ret.get("metadata") or {}
    out = {"id": clip_id, "account": acc, "song_url": ret.get("song_url"), "status": ret.get("status"),
           "duration": meta.get("duration"), "model": meta.get("model"), "lyrics_chars": len(meta.get("lyrics") or "")}

    al = poll("SUNO_MCP_AUDIO_LYRICS_ALIGNMENT", {"id": clip_id}, acc, lambda d: d.get("status") != "processing")
    words = al.get("words") or []
    placed = [w for w in words if w.get("success")]
    out["alignment"] = {"status": al.get("status"), "words": len(words),
                        "placed_ratio": round(len(placed) / len(words), 2) if words else 0.0,
                        "first_vocal_sec": placed[0]["start_s"] if placed else None}

    try:  # extra info only; answers not_found for some suno.com-made songs
        an = poll("SUNO_MCP_AUDIO_ANALYSIS", {"id": clip_id}, acc, lambda d: d.get("status") != "processing")
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        an = {"status": f"error: {str(e)[-120:]}"}
    labels = {l["label"]: l["probability"] for l in an.get("labels") or []}
    out["analysis"] = {"status": an.get("status"), "bpm": an.get("bpm"), "key": an.get("key"),
                       "uk_garage": round(labels.get("genre:uk_garage", 0.0), 2), "singing": round(labels.get("vocal:singing", 0.0), 2)}

    lw = poll("SUNO_MCP_AUDIO_LISTEN_WAIT", {"id": listen_id}, acc, lambda d: d.get("status") != "processing", every=5)
    try:
        out["listen"] = extract_json(lw.get("answer") or "")
    except ValueError:
        out["listen"] = {"error": lw.get("error") or (lw.get("answer") or "")[:300]}
    return out


def score(t, cfg):
    """Same composite as judge_song.py, with the intro measured from the word timings instead of guessed."""
    L = t["listen"]
    clarity = float(L.get("thai_clarity_score") or 0)
    energy = float(L.get("energy_groove_score") or 0)
    distinct = bool(L.get("trap_words_distinct"))
    intro = t["alignment"]["first_vocal_sec"]
    if intro is None:
        intro = float(L.get("hook_start_sec") or 0)
    t["intro_sec"] = intro
    t["composite_score"] = round(clarity * 0.65 + energy * 0.35 + (2.0 if distinct else -4.0)
                                 - min(1.5, max(0.0, intro - 2.0) * 0.15), 2)
    q = cfg.get("qa", {})
    fails = []
    if t["status"] != "complete":
        fails.append(f"status {t['status']}")
    if t["lyrics_chars"] == 0 or t["alignment"]["words"] == 0:
        fails.append("no lyrics sung (instrumental)")
    if clarity < q.get("min_audio_clarity", 5):
        fails.append(f"thai clarity {clarity:g} < {q.get('min_audio_clarity', 5)}")
    if q.get("require_distinct_trap") and not distinct:
        fails.append("trap words not distinct")
    t["fails"] = fails
    t["pass"] = not fails
    t["warnings"] = [f"intro {intro:.1f}s before first vocal (rule: hook on the first second)"] if intro > 3 else []
    return t


def validate(slug, ids, account=None):
    cfg = config()
    ep = find_cat(slug)
    _, _, takes_path = paths(slug)
    state = load_json(takes_path, {"slug": slug, "takes": []})
    ids = ids or [t["id"] for t in state["takes"]]
    if not ids:
        raise SystemExit(f"No takes for {slug}: run generate first or pass --ids")
    q = judge_question(ep)
    results = []
    for i in range(0, len(ids), 3):  # Suno allows 5 open listen questions per user; leave room for strays
        chunk = ids[i:i + 3]
        acc = {cid: take_account(state, cid, account) for cid in chunk}
        listens = {cid: call("SUNO_MCP_AUDIO_LISTEN", {"id": cid, "question": q}, acc[cid], tries=6)["id"] for cid in chunk}
        for cid in chunk:
            try:
                results.append(score(check_take(cid, ep, listens[cid], acc[cid]), cfg))
            except RuntimeError as e:
                print(f"  {cid[:8]}: check failed: {str(e)[-150:]}")
                results.append({"id": cid, "account": acc[cid], "pass": False, "composite_score": -99,
                                "fails": [f"check failed: {str(e)[-150:]}"]})
    old = {t["id"]: t for t in state["takes"]}
    for t in results:
        old[t["id"]] = {**old.get(t["id"], {}), **t, "checked_at": now_utc()}
    state["takes"] = sorted(old.values(), key=lambda t: (t.get("pass", False), t.get("composite_score", -99)), reverse=True)
    passing = [t for t in state["takes"] if t.get("pass")]
    state["best"] = passing[0]["id"] if passing else None
    save_json(takes_path, state)

    print(f"{'clip':<10}{'pass':<6}{'score':>6}{'clar':>5}{'trap':>6}{'groove':>7}{'intro':>7}{'bpm':>6}{'dur':>7}  notes")
    for t in [t for t in state["takes"] if "checked_at" in t]:
        L = t.get("listen", {})
        notes = "; ".join(t.get("fails", []) + t.get("warnings", []) + [str(i) for i in (L.get("issues") or [])[:2]])
        print(f"{t['id'][:8]:<10}{('yes' if t.get('pass') else 'NO'):<6}{t.get('composite_score', 0):>6}"
              f"{L.get('thai_clarity_score', '-'):>5}{str(L.get('trap_words_distinct', '-'))[:5]:>6}{L.get('energy_groove_score', '-'):>7}"
              f"{t.get('intro_sec') or 0:>7.1f}{str(round(t.get('analysis', {}).get('bpm') or 0)):>6}{t.get('duration') or 0:>7.1f}  {notes[:110]}")
    print(f"BEST={state['best'] or 'none'}" + (f"  https://suno.com/song/{state['best']}" if state["best"] else ""))
    print(f"TAKES_JSON={takes_path}")
    return state


def create(body, acc, key):
    """AUDIO_CREATE; on `feature_not_on_plan` (suno.com Free refuses excluded styles / sliders even though the API lists
    controls.advanced, seen 2026-12-10) drop those fields one at a time and say so. A refused call spends nothing."""
    body = dict(body)
    for drop in (None, "negative_style", "controls", "vocal_gender"):
        if drop:
            if drop not in body:
                continue
            print(f"  plan refused a feature: sending without {drop}")
            body.pop(drop)
        try:
            for wait in (15, 30, 60, 0):   # rate_limited ("songs are starting too quickly", seen 2026-12-14): wait, same key
                try:
                    return call("SUNO_MCP_AUDIO_CREATE", {**body, "idempotency_key": f"{key}-{len(body)}"}, acc, tries=1)
                except RuntimeError as e:
                    if "rate_limited" not in str(e) or not wait:
                        raise
                    print(f"  rate limited, retrying in {wait}s"); time.sleep(wait)
        except RuntimeError as e:
            if "feature_not_on_plan" not in str(e):
                raise
    raise SystemExit("Suno refused the song even with only title, style and lyrics")


def generate(slug, batches, allow_no_download=False):
    _, prompt_path, takes_path = paths(slug)
    p = load_json(prompt_path)
    if not p:
        raise SystemExit(f"Missing {prompt_path}: run plan.py --slug {slug} first")
    acc = pick_account(CREDITS_PER_BATCH * batches, allow_no_download)
    print(f"ACCOUNT={acc}")
    body = {
        "title": p["title"], "style": p["style"], "lyrics": p["lyrics"],
        "negative_style": p.get("exclude_styles") or None,
        "vocal_gender": (p.get("vocal_gender") or "").lower() or None,
        "controls": {"weirdness": p["weirdness"] / 100, "style_influence": p["style_influence"] / 100},
    }
    body = {k: v for k, v in body.items() if v is not None}
    # workspace (p["workspace"]) is not sent: Composio has no tool to look up workspace ids
    state = load_json(takes_path, {"slug": slug, "takes": []})
    new_ids = []
    stamp = now_utc()
    for b in range(batches):
        r = create(body, acc, f"gorgai-{slug}-{stamp}-{b}")
        print(f"batch {b + 1}: submitted {r['clip_ids']}")
        new_ids += r["clip_ids"]
        state["takes"] += [{"id": c, "created_at": r.get("created_at"), "source": "composio", "account": acc} for c in r["clip_ids"]]
    save_json(takes_path, state)
    for i in range(0, len(new_ids), 12):
        w = poll("SUNO_MCP_AUDIO_WAIT", {"ids": new_ids[i:i + 12], "until": "complete"}, acc,
                 lambda d: all(c.get("status") in ("complete", "error") for c in d.get("clips", [d])), every=5)
        print("done:", [(c["id"][:8], c.get("status"), (c.get("metadata") or {}).get("duration")) for c in w.get("clips", [w])])
    return validate(slug, new_ids)


def download(slug, clip_id, confirm, account=None):
    ep_dir, _, takes_path = paths(slug)
    state = load_json(takes_path, {"slug": slug, "takes": []})
    clip_id = clip_id or state.get("best")
    if not clip_id:
        raise SystemExit("No --id and no passing best take in suno_takes.json")
    acc = take_account(state, clip_id, account)
    data = {"id": clip_id, "format": "mp3", **({"confirm": True} if confirm else {})}
    for _ in range(20):
        r = call("SUNO_MCP_AUDIO_DOWNLOAD", data, acc, timeout=180)
        if r.get("status") != "processing":
            break
        time.sleep(2)
    if r.get("status") == "requires_credit" or not r.get("url"):
        print(f"DOWNLOAD_BLOCKED status={r.get('status')} download_credits={r.get('credits_remaining')}: {r.get('message') or r}")
        print(f"Download by hand: https://suno.com/song/{clip_id} -> save as {os.path.join(ep_dir, 'takes', clip_id[:8] + '.mp3')}")
        sys.exit(3)
    out = os.path.join(ep_dir, "takes", f"{clip_id[:8]}.mp3")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["curl", "-sSfL", "-o", out, r["url"]], check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                         capture_output=True, text=True).stdout.strip()
    print(f"SAVED={out} duration={dur}s")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("accounts")
    g = sub.add_parser("generate"); g.add_argument("slug"); g.add_argument("--batches", type=int, default=1)
    g.add_argument("--allow-no-download", action="store_true", help="generate even if no account can download now")
    v = sub.add_parser("validate"); v.add_argument("slug"); v.add_argument("--ids", nargs="+"); v.add_argument("--account")
    d = sub.add_parser("download"); d.add_argument("slug"); d.add_argument("--id"); d.add_argument("--account")
    d.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    if a.cmd == "accounts":
        accounts()
    elif a.cmd == "generate":
        generate(a.slug, a.batches, a.allow_no_download)
    elif a.cmd == "validate":
        validate(a.slug, a.ids, a.account)
    else:
        download(a.slug, a.id, a.confirm, a.account)


if __name__ == "__main__":
    main()
