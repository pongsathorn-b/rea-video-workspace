#!/usr/bin/env python3
"""Post queue for @itsgorgai (formerly @claudw.island): make clips ahead, approve them, let the agreed slot publish them.

Instagram's API has no "publish later" for Reels (the Composio tool rejects scheduled_publish_time), so the schedule is ours:
`gorgai/schedule.json` holds the queue, a recurring scheduled task of the Claude session fires at the slot and runs `due`.

Usage:
  python3 scripts/gorgai/schedule.py list
  python3 scripts/gorgai/schedule.py add <slug> [--at 2026-12-13T18:00] [--approve "who/when"]   # next free slot when --at is missing
  python3 scripts/gorgai/schedule.py approve <slug> "who/when"                                  # the user watched it and said yes
  python3 scripts/gorgai/schedule.py cancel <slug>
  python3 scripts/gorgai/schedule.py check             # pre-flight for the next post (files, public URLs, Instagram login, queue depth); exit 1 on a problem
  python3 scripts/gorgai/schedule.py due [--dry]       # publish the earliest due + approved clip (one per run), reschedule other overdue ones

Rules (the user's): a clip is published only when `approved` is set from the user's own yes, QA has passed, and the media is
pushed to the branch (Meta fetches it from raw.githubusercontent.com). One clip per slot; a missed slot never causes a flood.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: F401  (puts the composio stand-in on PATH in cloud sessions)
from common import GORGAI_DIR, MEDIA_DIR, ROOT, ledger, load_json, now_utc, save_json

PATH = os.path.join(GORGAI_DIR, "schedule.json")
DEFAULT = {"tz": "Asia/Bangkok", "slot": "18:00", "queue": []}


def state():
    s = load_json(PATH, None) or json.loads(json.dumps(DEFAULT))
    s.setdefault("queue", [])
    return s


def tz(s):
    return ZoneInfo(s.get("tz", "Asia/Bangkok"))


def parse(s, text):
    d = datetime.fromisoformat(text)
    return d.replace(tzinfo=tz(s)) if d.tzinfo is None else d


def slot_after(s, t):
    """First slot (daily at s['slot']) strictly after t that no queued clip already holds."""
    hh, mm = (int(x) for x in s.get("slot", "18:00").split(":"))
    taken = {parse(s, q["publish_at"]).date() for q in s["queue"] if q["status"] == "queued"}
    d = t.astimezone(tz(s)).replace(hour=hh, minute=mm, second=0, microsecond=0)
    while d <= t or d.date() in taken:
        d += timedelta(days=1)
    return d


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def media_pushed(slug):
    """Meta downloads the clip from the pushed branch: refuse if the local files differ from the remote."""
    br = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    git("fetch", "-q", "origin", br)
    files = [f"media/{slug}.mp4", f"media/{slug}-cover.jpg"]
    if not all(git("ls-files", "--error-unmatch", f).returncode == 0 for f in files):
        return False, f"{files} are not committed"
    d = git("diff", "--quiet", f"origin/{br}", "--", *files)
    return d.returncode == 0, "" if d.returncode == 0 else f"media of {slug} differs from origin/{br}: push first"


def cmd_check(s):
    """Pre-flight, run daily before the slot: everything `due` needs, without posting."""
    import urllib.request
    from common import EPISODES_DIR, config
    res = []
    def ok(name, good, detail=""):
        res.append(good); print(("PASS " if good else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    queued = sorted([q for q in s["queue"] if q["status"] == "queued"], key=lambda q: q["publish_at"])
    failed = [q["slug"] for q in s["queue"] if q["status"] == "failed"]
    ok("no failed clip waiting for a human look", not failed, ", ".join(failed))
    appr = [q for q in queued if q.get("approved")]
    ok("queue has approved clips", bool(appr), f"{len(appr)} approved, {len(queued) - len(appr)} waiting for the user's yes")
    print(f"INFO  {len(appr)} approved clip(s) queued" + ("  <- NEW CLIPS NEEDED SOON" if len(appr) <= 1 else ""))
    if appr:
        q = appr[0]; slug = q["slug"]
        qa = load_json(os.path.join(EPISODES_DIR, slug, "qa.json"), {}) or {}
        ok(f"{slug}: QA passed", qa.get("ok"))
        pushed, why = media_pushed(slug)
        ok(f"{slug}: media committed and equal to origin", pushed, why)
        br = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        repo = config()["channel"]["github_repo"]
        for f in (f"{slug}.mp4", f"{slug}-cover.jpg"):
            url = f"https://raw.githubusercontent.com/{repo}/{br}/media/{f}"
            try:
                r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30)
                n = int(r.headers.get("Content-Length", -1)); want = os.path.getsize(os.path.join(MEDIA_DIR, f))
                ok(f"public URL serves {f}", r.status == 200 and n == want, f"{n} bytes, local {want}")
            except Exception as e:
                ok(f"public URL serves {f}", False, repr(e)[:120])
    try:
        import publish_ig  # noqa: F401
        ch = config()["channel"]
        info = common.composio_exec("INSTAGRAM_GET_USER_INFO", {}, account=ch["composio_account"])
        uname = (info.get("data") or {}).get("username")
        ok("Instagram login via Composio is @" + ch["ig_username"], uname == ch["ig_username"], f"got @{uname}")
    except BaseException as e:   # includes SystemExit from a refused call
        ok("Instagram login via Composio", False, repr(e)[:160] + "  (key revoked? re-save it: see SKILL.md 'Cloud and phone sessions')")
    print("PREFLIGHT " + ("OK" if all(res) else "PROBLEM"))
    return 0 if all(res) else 1


def cmd_list(s):
    print(f"slot {s['slot']} {s['tz']}; now {datetime.now(tz(s)):%Y-%m-%d %H:%M}")
    for q in sorted(s["queue"], key=lambda q: q["publish_at"]):
        print(f"  {q['publish_at'][:16]}  {q['slug']:<22} {q['status']:<10} {'APPROVED ' + q.get('approved_by', '') if q.get('approved') else 'waiting for the yes of the user'}")
    if not s["queue"]:
        print("  (empty)")


def cmd_add(s, slug, at, approve):
    if any(q["slug"] == slug and q["status"] == "queued" for q in s["queue"]):
        raise SystemExit(f"{slug} is already queued")
    if any(e["slug"] == slug and e.get("status") == "published" for e in ledger()["episodes"]):
        raise SystemExit(f"{slug} is already published")
    when = parse(s, at) if at else slot_after(s, datetime.now(tz(s)))
    s["queue"].append({"slug": slug, "publish_at": when.isoformat(timespec="minutes"), "approved": bool(approve),
                       "approved_by": approve or "", "status": "queued", "added": now_utc()})
    save_json(PATH, s)
    print(f"queued {slug} for {when:%Y-%m-%d %H:%M %Z}" + (" (approved)" if approve else " (NOT approved yet: it will not post)"))


def find(s, slug):
    q = next((q for q in s["queue"] if q["slug"] == slug and q["status"] == "queued"), None)
    if not q:
        raise SystemExit(f"{slug} is not in the queue")
    return q


def cmd_due(s, dry):
    now = datetime.now(tz(s))
    due = sorted([q for q in s["queue"] if q["status"] == "queued" and parse(s, q["publish_at"]) <= now], key=lambda q: q["publish_at"])
    if not due:
        nxt = sorted([q for q in s["queue"] if q["status"] == "queued"], key=lambda q: q["publish_at"])
        print("nothing due. next: " + (f"{nxt[0]['slug']} at {nxt[0]['publish_at'][:16]}" if nxt else "queue is empty (make and approve a clip)"))
        return 0
    q = due[0]
    if not q.get("approved"):
        print(f"{q['slug']} is due but NOT approved by the user: not posting")
        return 2
    ok, why = media_pushed(q["slug"])
    if not ok:
        print(f"{q['slug']}: {why}")
        return 3
    if dry:
        print(f"DRY: would publish {q['slug']} (due {q['publish_at'][:16]})")
        return 0
    import publish_ig
    try:
        publish_ig.publish_reel(q["slug"], dry=False)
    except SystemExit as e:
        q["status"], q["error"] = "failed", str(e)
        save_json(PATH, s)
        print(f"FAILED {q['slug']}: {e}")
        return 4
    except Exception as e:  # keep the queue honest: a half-done publish must be checked by hand
        q["status"], q["error"] = "failed", repr(e)[:300]
        save_json(PATH, s)
        print(f"FAILED {q['slug']}: {e!r}: check Instagram before retrying (it may have posted)")
        return 4
    rec = next((e for e in ledger()["episodes"] if e["slug"] == q["slug"]), {})
    q.update(status="published", published_at=now_utc(), permalink=rec.get("permalink"))
    # other overdue clips move to the next free slots instead of flooding the feed
    for o in due[1:]:
        o["publish_at"] = slot_after(s, now).isoformat(timespec="minutes")
    save_json(PATH, s)
    left = [x for x in s["queue"] if x["status"] == "queued"]
    print(f"published {q['slug']}; {len(left)} clip(s) still queued" + ("" if left else ": QUEUE EMPTY, make the next clips"))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    a = sub.add_parser("add"); a.add_argument("slug"); a.add_argument("--at"); a.add_argument("--approve")
    p = sub.add_parser("approve"); p.add_argument("slug"); p.add_argument("by")
    c = sub.add_parser("cancel"); c.add_argument("slug")
    sub.add_parser("check")
    d = sub.add_parser("due"); d.add_argument("--dry", action="store_true")
    r = ap.parse_args()
    s = state()
    if r.cmd == "list":
        cmd_list(s)
    elif r.cmd == "add":
        cmd_add(s, r.slug, r.at, r.approve)
    elif r.cmd == "approve":
        q = find(s, r.slug); q.update(approved=True, approved_by=r.by); save_json(PATH, s); print(f"{r.slug} approved: {r.by}")
    elif r.cmd == "check":
        sys.exit(cmd_check(s))
    elif r.cmd == "cancel":
        q = find(s, r.slug); q["status"] = "cancelled"; save_json(PATH, s); print(f"{r.slug} cancelled")
    else:
        sys.exit(cmd_due(s, r.dry))


if __name__ == "__main__":
    main()
