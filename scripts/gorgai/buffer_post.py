#!/usr/bin/env python3
"""Send clips that are already published on Instagram to TikTok and YouTube Shorts through Buffer.

Buffer is reached through Composio (connected account `buffer_*`), using Buffer's GraphQL API through COMPOSIO_PROXY_EXECUTE.
(The ready-made BUFFER_CREATE_CONTENT_ITEM tool answered "Internal server error" on 2026-12-13, so we call createPost ourselves.)

  buffer_post.py channels                         list Buffer channels
  buffer_post.py draft <slug> <instagram|tiktok|youtube|all>    save a DRAFT only (nothing is scheduled or posted)
  buffer_post.py schedule <slug> <instagram|tiktok|youtube|all> --at 2026-12-14T19:00+07:00
  buffer_post.py list                             what our ledger says (gorgai/buffer_queue.json)
  buffer_post.py status                           ask Buffer for the state of every ledger entry
  buffer_post.py cancel <slug> <platform>         delete the Buffer post and mark it cancelled

Rules (see gorgai/OPERATIONS.md): only clips the user approved; media must be committed AND pushed (Buffer pulls the raw GitHub URL);
the AI-generated flag is always on; one post per channel per day.
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LEDGER = ROOT / "gorgai" / "buffer_queue.json"
ORG = "6b1eb010f4d9d5b488277ae9"
CHANNEL = {"instagram": "6b1eb18fce80d47a499d679a", "tiktok": "6b1eb05fce80d47a499d5db2", "youtube": "6b1eb8fdce80d47a499e0010"}
REPO = "pongsathorn-b/rea-video-workspace"
YT_ACCOUNT = "youtube_audion-forky"  # Composio account that owns the Catnap Jazz channel (verified: it could edit its video)


def composio():
    sys.path.insert(0, str(ROOT / "scripts" / "gorgai"))
    import importlib.machinery
    import importlib.util
    p = ROOT / "scripts" / "gorgai" / "bin" / "composio"
    l = importlib.machinery.SourceFileLoader("composio_shim", str(p))
    s = importlib.util.spec_from_loader("composio_shim", l)
    m = importlib.util.module_from_spec(s)
    l.exec_module(m)
    return m


def gql(query, variables=None):
    m = composio()
    r = m.tool("COMPOSIO_PROXY_EXECUTE", {"toolkit_slug": "buffer", "endpoint": "https://api.buffer.com", "method": "POST",
                                          "body": {"query": query, "variables": variables or {}}})
    if not r.get("successful"):
        raise SystemExit(f"Buffer call failed: {json.dumps(r)[:400]}")
    out = r["data"]["data"]
    if out.get("errors"):
        raise SystemExit(f"Buffer GraphQL error: {json.dumps(out['errors'])[:600]}")
    return out["data"]


def branch():
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()


def media_url(slug, name=None):
    name = name or slug
    f = ROOT / "media" / f"{name}.mp4"
    if not f.exists():
        raise SystemExit(f"media/{name}.mp4 is not in the repo")
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    b = branch()
    git("fetch", "-q", "origin", b)
    if git("diff", "--quiet", "HEAD", f"origin/{b}", "--", f"media/{name}.mp4").returncode != 0 or git("ls-files", "--error-unmatch", f"media/{name}.mp4").returncode != 0:
        raise SystemExit(f"media/{name}.mp4 is not committed and pushed to origin/{b}")
    return f"https://raw.githubusercontent.com/{REPO}/{b}/media/{name}.mp4"


def episode(slug):
    d = json.loads((ROOT / "gorgai" / "episodes.json").read_text())["episodes"]
    for e in d:
        if e["slug"] == slug:
            return e
    raise SystemExit(f"{slug} is not in gorgai/episodes.json")


def yt_meta(slug):
    """Optional hand-written SEO for YouTube: episodes/<slug>/yt.json = {title, description, tags}."""
    f = ROOT / "codefilm" / "films" / "gorgai-auto" / "episodes" / slug / "yt.json"
    return json.loads(f.read_text()) if f.exists() else None


def caption(slug):
    """-> (title, hashtags, body). Uses the episode's ig.md when it exists, else a plain fallback from the ledger."""
    if yt_meta(slug):
        y = yt_meta(slug)
        return y["title"], "", y["description"]
    ep = episode(slug)
    if ep.get("status") != "published":
        raise SystemExit(f"{slug} was not published on Instagram, so it is not eligible")
    f = ROOT / "codefilm" / "films" / "gorgai-auto" / "episodes" / slug / "ig.md"
    title = f"Say it 3x fast: {ep['line_th']} 😵"
    tags = "#learnthai #thaitonguetwister #tonguetwister #ภาษาไทย #voxel #3danimation"
    body = ""
    if f.exists():
        t = f.read_text()
        m = re.search(r"## Title[^\n]*\n(.+)", t)
        if m:
            title = m.group(1).strip()
        m = re.search(r"## Hashtags\n(.+)", t)
        if m:
            tags = " ".join(m.group(1).split()[:8])
        m = re.search(r"## Caption\n(.*?)\n## Hashtags", t, re.S)
        if m:
            lines = [x for x in m.group(1).strip().splitlines() if x.strip()]
            tr = [x for x in lines if x.startswith("=")]
            body = tr[0].lstrip("= ").strip() if tr else ""
    return title, tags, body


def ig_texts(slug):
    """Full Instagram caption (Caption + Hashtags) and the first comment from ig.md."""
    f = ROOT / "codefilm" / "films" / "gorgai-auto" / "episodes" / slug / "ig.md"
    if not f.exists():
        raise SystemExit(f"{slug} has no ig.md: write the Instagram caption first")
    t = f.read_text()
    cap = re.search(r"## Caption\n(.*?)\n## Hashtags\n(.+)", t, re.S)
    com = re.search(r"## First comment[^\n]*\n(.+)", t, re.S)
    return (cap.group(1).strip() + "\n\n" + cap.group(2).strip()), (com.group(1).strip() if com else "")


def cover_offset_ms(slug):
    """The cover is the frame at the drop (script.json drop_t); clips without script.json use 60% of the duration."""
    f = ROOT / "codefilm" / "films" / "gorgai-auto" / "episodes" / slug / "script.json"
    if f.exists() and json.loads(f.read_text()).get("drop_t"):
        return int(round(json.loads(f.read_text())["drop_t"] * 1000))
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ROOT / "media" / f"{slug}.mp4")],
                         capture_output=True, text=True).stdout.strip()
    return int(float(out) * 600)


def build(slug, platform, due=None, draft=False):
    title, tags, body = caption(slug)
    tt = ROOT / "media" / f"{slug}-tiktok.mp4"  # TikTok ignores Buffer's cover offset: its own version starts with 4 frames of the cover frame
    vid = {"url": media_url(slug, f"{slug}-tiktok" if platform == "tiktok" and tt.exists() else None)}
    if platform == "instagram" or (platform == "tiktok" and not tt.exists()):  # Buffer cannot take a cover image: it only takes a frame offset (not for YouTube)
        vid["metadata"] = {"thumbnailOffset": cover_offset_ms(slug)}
    asset = [{"video": vid}]
    if platform == "instagram":
        text, _first = ig_texts(slug)
        meta = {"instagram": {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True}}
        # firstComment needs a paid Buffer plan ("First comment requires a paid plan"), so it is left out on Free.
    elif platform == "tiktok":
        text = f"{title}\n{tags}"[:2200]
        meta = {"tiktok": {"isAiGenerated": True}}
    else:
        text = body if yt_meta(slug) else f"{title}\n{body}\n\n{tags} #Shorts".strip()
        yt_title = re.sub(r"\s+", " ", title)[:100]
        meta = {"youtube": {"type": (yt_meta(slug) or {}).get("type", "short"), "title": yt_title, "privacy": "public", "categoryId": "27", "madeForKids": False, "isAiGenerated": True,
                            "notifySubscribers": False}}
    i = {"channelId": CHANNEL[platform], "text": text, "assets": asset, "metadata": meta, "aiAssisted": True, "needsApproval": False,
         "schedulingType": "automatic", "source": "gorgai"}
    if due == "NOW":
        i.update(mode="shareNow")
    elif draft:
        i.update(mode="addToQueue", saveToDraft=True)
    else:
        i.update(mode="customScheduled", dueAt=due)
    return i


MUT = """mutation($i: CreatePostInput!) { createPost(input: $i) { __typename
  ... on PostActionSuccess { post { id status dueAt schedulingType channelService } }
  ... on InvalidInputError { message } ... on UnexpectedError { message } ... on LimitReachedError { message }
  ... on NotFoundError { message } ... on UnauthorizedError { message } ... on RestProxyError { message } } }"""


def load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"posts": []}


def save(d):
    LEDGER.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")


def create(slug, platform, due, draft):
    r = gql(MUT, {"i": build(slug, platform, due, draft)})["createPost"]
    if r["__typename"] != "PostActionSuccess":
        raise SystemExit(f"Buffer refused: {json.dumps(r, ensure_ascii=False)}")
    p = r["post"]
    print(f"OK {platform} {slug}: post {p['id']} status={p['status']} due={p.get('dueAt')}")
    return p


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("channels")
    th = sp.add_parser("yt-thumb", help="set the YouTube thumbnail of a posted Short to media/<slug>-cover.jpg")
    th.add_argument("slug")
    sp.add_parser("list")
    sp.add_parser("status")
    for n in ("draft", "schedule", "cancel"):
        x = sp.add_parser(n)
        x.add_argument("slug")
        x.add_argument("platform", choices=list(CHANNEL) + ["all"])
        if n == "schedule":
            x.add_argument("--at", required=True, help="ISO time with offset, e.g. 2026-12-14T19:00+07:00")
    a = ap.parse_args()
    led = load()
    if a.cmd == "channels":
        d = gql("{ account { organizations { id channels { id name service isDisconnected isLocked } } } }")
        print(json.dumps(d, ensure_ascii=False, indent=1))
    elif a.cmd == "yt-thumb":
        p = next((x for x in led["posts"] if x["slug"] == a.slug and x["platform"] == "youtube" and x.get("permalink")), None)
        if not p:
            raise SystemExit("no YouTube permalink in the ledger for this clip: run `status` first")
        vid = p["permalink"].split("v=")[-1]
        url = f"https://raw.githubusercontent.com/{REPO}/{branch()}/media/{a.slug}-cover.jpg"
        r = subprocess.run([str(ROOT / "scripts/gorgai/bin/composio"), "execute", "YOUTUBE_UPDATE_THUMBNAIL", "--account", YT_ACCOUNT,
                            "-d", json.dumps({"videoId": vid, "thumbnailUrl": url})], capture_output=True, text=True)
        print(r.stdout[:300])
    elif a.cmd == "list":
        for p in sorted(led["posts"], key=lambda x: x["due_at"]):
            print(p["due_at"], p["platform"], p["slug"], p["status"], p["post_id"])
    elif a.cmd == "status":
        for p in [x for x in led["posts"] if x["status"] not in ("cancelled", "sent-old-channel", "sent-direct")]:
            d = gql("query($id: PostId!) { post(input: {id: $id}) { id status dueAt sentAt externalLink error { message } } }", {"id": p["post_id"]})
            print(p["platform"], p["slug"], json.dumps(d.get("post"), ensure_ascii=False))
    elif a.cmd == "draft":
        if a.platform == "all":
            raise SystemExit("draft one platform at a time")
        create(a.slug, a.platform, None, True)
    elif a.cmd == "schedule":
        if a.platform == "all":
            for pl in CHANNEL:
                subprocess.run([sys.executable, __file__, "schedule", a.slug, pl, "--at", a.at], check=True)
            return
        due = "NOW" if a.at == "now" else dt.datetime.fromisoformat(a.at).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        if any(p["slug"] == a.slug and p["platform"] == a.platform and p["status"] not in ("cancelled", "sent-old-channel", "sent-direct") for p in led["posts"]):
            raise SystemExit(f"{a.slug} is already queued for {a.platform}")
        p = create(a.slug, a.platform, due, False)
        led["posts"].append({"slug": a.slug, "platform": a.platform, "post_id": p["id"], "due_at": due, "status": "sent-now" if due == "NOW" else "scheduled"})
        save(led)
    elif a.cmd == "cancel":
        for p in led["posts"]:
            if p["slug"] == a.slug and p["platform"] == a.platform and p["status"] == "scheduled":
                gql("mutation($id: PostId!) { deletePost(input: {id: $id}) { __typename } }", {"id": p["post_id"]})
                p["status"] = "cancelled"
                save(led)
                print("cancelled", a.slug, a.platform)
                return
        raise SystemExit("not in ledger")


if __name__ == "__main__":
    main()
