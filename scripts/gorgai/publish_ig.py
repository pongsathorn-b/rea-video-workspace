#!/usr/bin/env python3
"""Instagram (@claudw.island) Auto-Publisher + Insights & Comment Harvester via Composio CLI.

Usage:
  python3 scripts/gorgai/publish_ig.py --sync                      # sync views/likes/shares/saves + harvest viewer comments
  python3 scripts/gorgai/publish_ig.py <slug> --dry                # pre-flight check without posting
  python3 scripts/gorgai/publish_ig.py <slug>                      # upload release assets -> publish IG Reel -> post 1st comment
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, GORGAI_DIR, LEDGER_PATH, MEDIA_DIR, composio_exec, config, find_cat, ledger, now_utc, save_json


def parse_ig_md(path):
    raw = open(path, encoding="utf-8").read()
    def sec(head):
        m = re.search(rf"^## {re.escape(head)}.*?\n(.*?)(?=^## |\Z)", raw, re.M | re.S)
        return m.group(1).strip() if m else ""
    caption = sec("Caption")
    hashtags = sec("Hashtags")
    full_caption = f"{caption}\n\n{hashtags}".strip() if hashtags else caption
    first_comment = sec("First comment")
    return full_caption, first_comment


def resolve_redirect(url):
    """Follow redirects (e.g. GitHub Release asset -> signed CDN URL) so Meta gets a direct HTTPS file URL."""
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.geturl()


def gh_env(repo):
    """Environment for `gh` as the repo owner: the active account on this machine may not be able to push there."""
    if "GH_TOKEN" in os.environ:
        return None
    r = subprocess.run(["gh", "auth", "token", "-u", repo.split("/")[0]], capture_output=True, text=True)
    return {**os.environ, "GH_TOKEN": r.stdout.strip()} if r.returncode == 0 else None


def ensure_release_urls(slug, mp4, cover, repo):
    """Upload MP4 and cover JPG to GitHub Release `gorgai-<slug>` and return direct HTTPS URLs."""
    tag = f"gorgai-{slug}"
    env = gh_env(repo)
    check = subprocess.run(["gh", "release", "view", tag, "-R", repo], capture_output=True, env=env)
    if check.returncode != 0:
        subprocess.run([
            "gh", "release", "create", tag, mp4, cover,
            "-R", repo, "--prerelease", "--title", f"DJ Gor Gai · {slug}",
            "--notes", f"Automated DJ Gor Gai Reel release for {slug}",
        ], check=True, env=env)
    else:
        subprocess.run(["gh", "release", "upload", tag, mp4, cover, "-R", repo, "--clobber"], check=True, env=env)
    mp4_name = os.path.basename(mp4)
    cover_name = os.path.basename(cover)
    base = f"https://github.com/{repo}/releases/download/{tag}"
    return resolve_redirect(f"{base}/{mp4_name}"), resolve_redirect(f"{base}/{cover_name}")


def sync_insights(cfg):
    ch = cfg["channel"]
    since = int(time.time()) - 14 * 86400
    fields = "id,caption,permalink,timestamp,like_count,comments_count,insights.metric(views,reach,saved,shares,total_interactions)"
    res = composio_exec("INSTAGRAM_GET_IG_USER_MEDIA", {
        "ig_user_id": ch["ig_user_id"],
        "limit": 15,
        "since": since,
        "fields": fields,
    }, account=ch["composio_account"])
    items = (res.get("data") or {}).get("data") or []
    if not items:
        res = composio_exec("INSTAGRAM_GET_IG_USER_MEDIA", {
            "ig_user_id": ch["ig_user_id"],
            "limit": 5,
            "fields": fields,
        }, account=ch["composio_account"])
        items = (res.get("data") or {}).get("data") or []
    led = ledger()
    by_id = {e.get("ig_media_id"): e for e in led["episodes"] if e.get("ig_media_id")}
    requests = []

    for it in items:
        mid = it["id"]
        ins = {x["name"]: x["values"][0]["value"] for x in (it.get("insights") or {}).get("data", [])}
        stats = {
            "views": ins.get("views", 0),
            "reach": ins.get("reach", 0),
            "likes": it.get("like_count", 0),
            "shares": ins.get("shares", 0),
            "saves": ins.get("saved", 0),
            "comments": it.get("comments_count", 0),
            "updated": now_utc(),
        }
        ep = by_id.get(mid)
        if not ep:
            cap = it.get("caption") or ""
            for e in led["episodes"]:
                if e.get("line_th") and e["line_th"] in cap:
                    ep = e
                    ep["ig_media_id"] = mid
                    ep["permalink"] = it.get("permalink")
                    by_id[mid] = ep
                    break
        elif ep.get("line_th") and ep["line_th"] not in (it.get("caption") or ""):
            continue
        if ep:
            ep["stats"] = stats
            print(f"SYNC  {ep['slug']:<22} views={stats['views']:>6} shares={stats['shares']:>4} likes={stats['likes']:>4} cmts={stats['comments']}")
            # Harvest viewer comments on Gor Gai Reels
            if stats["comments"] > 0:
                cm = composio_exec("INSTAGRAM_GET_IG_MEDIA_COMMENTS", {"ig_media_id": mid}, account=ch["composio_account"])
                for c in (cm.get("data") or {}).get("data") or []:
                    txt = (c.get("text") or "").strip()
                    if txt and len(txt) >= 4:
                        requests.append({
                            "media_id": mid,
                            "episode": ep["slug"],
                            "user": (c.get("from") or {}).get("username", ""),
                            "likes": c.get("like_count", 0),
                            "text": txt,
                        })

    save_json(LEDGER_PATH, led)
    save_json(os.path.join(GORGAI_DIR, "viewer_comments.json"), {"updated": now_utc(), "comments": requests})
    print(f"Synced {len(items)} IG posts, harvested {len(requests)} comments.")


def publish_reel(slug, dry=False):
    cfg = config()
    ch = cfg["channel"]
    ep = find_cat(slug)
    ep_dir = os.path.join(EPISODES_DIR, slug)
    mp4 = os.path.join(MEDIA_DIR, f"{slug}.mp4")
    cover = os.path.join(MEDIA_DIR, f"{slug}-cover.jpg")
    ig_md = os.path.join(ep_dir, "ig.md")
    qa_path = os.path.join(ep_dir, "qa.json")

    for p in (mp4, cover, ig_md):
        if not os.path.exists(p):
            raise SystemExit(f"Missing required file for publish: {p}")

    qa = json.load(open(qa_path)) if os.path.exists(qa_path) else None
    if not qa or not qa.get("ok"):
        raise SystemExit(f"REFUSING TO PUBLISH: QA has not passed for {slug} ({qa_path}).")

    caption, first_comment = parse_ig_md(ig_md)
    audio_name = f"DJ Gor Gai - {ep['line_th']}"

    # Verify IG connection first
    info = composio_exec("INSTAGRAM_GET_USER_INFO", {}, account=ch["composio_account"])
    uname = (info.get("data") or {}).get("username")
    if uname != ch["ig_username"]:
        raise SystemExit(f"Safety stop: Composio account resolved to @{uname}, expected @{ch['ig_username']}.")

    if dry:
        print(f"DRY RUN OK for @{uname} (ig_user_id={ch['ig_user_id']})")
        print(f"  video: {mp4} ({os.path.getsize(mp4) / 1e6:.1f} MB)")
        print(f"  cover: {cover}")
        print(f"  audio_name: {audio_name}")
        print(f"  caption (first 120 chars): {caption[:120]!r}")
        print(f"  first_comment: {first_comment!r}")
        return

    print(f"[1/4] Uploading {slug} assets to GitHub Release for clean HTTPS URLs ...")
    try:
        video_url, cover_url = ensure_release_urls(slug, mp4, cover, ch["github_repo"])
    except subprocess.CalledProcessError:
        # Cloud sessions may not create releases (HTTP 403). The media is committed on a pushed branch of the
        # public repo, so Meta can fetch it from raw.githubusercontent.com instead.
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
        base = f"https://raw.githubusercontent.com/{ch['github_repo']}/{branch}/media"
        print(f"      release upload refused; using committed files on branch {branch}")
        video_url, cover_url = f"{base}/{os.path.basename(mp4)}", f"{base}/{os.path.basename(cover)}"

    print(f"[2/4] Creating Instagram Reel container on @{uname} ...")
    create = composio_exec("INSTAGRAM_POST_IG_USER_MEDIA", {
        "ig_user_id": ch["ig_user_id"],
        "media_type": "REELS",
        "video_url": video_url,
        "cover_url": cover_url,
        "caption": caption,
        "audio_name": audio_name,
        "share_to_feed": True,
    }, account=ch["composio_account"])
    creation_id = (create.get("data") or {}).get("id")
    if not creation_id:
        raise RuntimeError(f"Failed to create Reel container: {create}")
    print(f"      creation_id={creation_id}")

    print("[3/4] Waiting for Meta video processing ...")
    for attempt in range(24):
        time.sleep(8)
        st = composio_exec("INSTAGRAM_GET_IG_MEDIA", {
            "ig_media_id": creation_id,
            "fields": "status_code,status",
        }, account=ch["composio_account"])
        code = (st.get("data") or {}).get("status_code", "")
        print(f"      poll {attempt + 1}: status={code}")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"IG container failed: {st}")

    print("[4/4] Publishing Reel + posting first comment ...")
    pub = composio_exec("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {
        "ig_user_id": ch["ig_user_id"],
        "creation_id": creation_id,
    }, account=ch["composio_account"])
    media_id = (pub.get("data") or {}).get("id")
    if not media_id:
        raise RuntimeError(f"Failed to publish Reel: {pub}")

    permalink = None
    try:
        meta = composio_exec("INSTAGRAM_GET_IG_MEDIA", {
            "ig_media_id": media_id,
            "fields": "id,permalink",
        }, account=ch["composio_account"])
        permalink = (meta.get("data") or {}).get("permalink")
    except Exception:
        pass

    comment_id = None
    if first_comment:
        try:
            cm = composio_exec("INSTAGRAM_POST_IG_MEDIA_COMMENTS", {
                "ig_media_id": media_id,
                "message": first_comment,
            }, account=ch["composio_account"])
            comment_id = (cm.get("data") or {}).get("id")
        except Exception as err:
            print(f"Warning: failed to post first comment: {err}")

    # Update ledger
    led = ledger()
    rec = next((e for e in led["episodes"] if e["slug"] == slug), None)
    if rec is None:
        rec = {"slug": slug, "line_th": ep["line_th"]}
        led["episodes"].append(rec)
    rec.update({
        "status": "published",
        "published_at": now_utc(),
        "ig_media_id": media_id,
        "permalink": permalink,
        "first_comment_id": comment_id,
    })
    save_json(LEDGER_PATH, led)
    print(f"PUBLISHED @{uname}: {permalink or media_id}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", nargs="?")
    ap.add_argument("--sync", action="store_true", help="Sync IG insights and viewer comments")
    ap.add_argument("--dry", action="store_true", help="Dry-run publish checks")
    a = ap.parse_args()
    cfg = config()
    if a.sync:
        sync_insights(cfg)
    if a.slug:
        publish_reel(a.slug, dry=a.dry)
    elif not a.sync:
        ap.print_help()


if __name__ == "__main__":
    main()
