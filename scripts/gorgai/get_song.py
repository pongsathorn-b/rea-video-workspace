#!/usr/bin/env python3
"""Get the chosen Suno take into the episode, then time the script to it.

Only Suno's own download channel is used (Suno terms, 2026-09-03, forbid any other way of getting a copy):
  --confirm   spend one download credit through Composio (works only on a plan that has credits)
  otherwise   wait for the user to press Download on suno.com; the file is picked up from ~/Downloads

Suno writes the clip id into the file's comment tag, so the file name does not matter.

Usage:
  python3 scripts/gorgai/get_song.py <slug> [--id ID] [--confirm] [--wait MINUTES] [--rebuild]
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, load_json

HERE = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS = os.path.expanduser("~/Downloads")


def clip_id(path):
    """The Suno clip id stored in the file, or None."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    m = re.search(r"\bid=([0-9a-f-]{36})", r.stdout)
    return m.group(1) if m else None


def find(ids, dirs):
    """Newest audio file in `dirs` that is one of the takes `ids`: (path, id) or (None, None)."""
    files = [f for d in dirs for ext in ("mp3", "wav", "m4a") for f in glob.glob(os.path.join(d, f"*.{ext}"))]
    for f in sorted(files, key=os.path.getmtime, reverse=True):
        cid = clip_id(f)
        if cid in ids:
            return f, cid
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--id", help="Only this take (full id or its first 8 characters)")
    ap.add_argument("--confirm", action="store_true", help="Spend a Suno download credit (ask the user first)")
    ap.add_argument("--wait", type=float, default=30, help="Minutes to wait for a manual download")
    ap.add_argument("--rebuild", action="store_true", help="Redo script.json even if it exists (drops hand edits)")
    a = ap.parse_args()

    ep_dir = os.path.join(EPISODES_DIR, a.slug)
    takes_dir = os.path.join(ep_dir, "takes")
    state = load_json(os.path.join(ep_dir, "suno_takes.json"), {"takes": []})
    ids = [t["id"] for t in state["takes"] if not a.id or t["id"].startswith(a.id)]
    if not ids:
        raise SystemExit(f"No matching take in {ep_dir}/suno_takes.json: generate first (suno_composio.py generate).")

    path, cid = find(ids, [DOWNLOADS, takes_dir])
    if not path and a.confirm:
        cmd = [sys.executable, os.path.join(HERE, "suno_composio.py"), "download", a.slug, "--confirm"]
        subprocess.run(cmd + (["--id", ids[0]] if a.id else []))  # blocked or failed: fall through to waiting
        path, cid = find(ids, [takes_dir])
    if not path:
        print("Waiting for a download from suno.com (the '...' menu -> Download -> MP3):")
        for i in ids:
            print(f"  https://suno.com/song/{i}")
        end = time.time() + a.wait * 60
        while not path:
            if time.time() >= end:
                raise SystemExit(f"No file for these takes in {DOWNLOADS} after {a.wait:g} min.")
            time.sleep(min(10, max(1, end - time.time())))
            path, cid = find(ids, [DOWNLOADS])

    out = os.path.join(takes_dir, cid[:8] + os.path.splitext(path)[1])
    os.makedirs(takes_dir, exist_ok=True)
    if os.path.abspath(path) != os.path.abspath(out):
        shutil.copy2(path, out)
    print(f"TAKE={out} (from {path})")

    if os.path.exists(os.path.join(ep_dir, "script.json")) and not a.rebuild:
        print("script.json exists: left as it is (--rebuild to redo it).")
        return
    subprocess.run([sys.executable, os.path.join(HERE, "judge_song.py"), a.slug, out], check=True)
    subprocess.run([sys.executable, os.path.join(HERE, "auto_script.py"), a.slug], check=True)


if __name__ == "__main__":
    main()
