#!/usr/bin/env python3
"""End-to-end DJ Gor Gai episode runner (Judge -> Auto-Script -> Render Video + Cover -> Dual QA -> IG Publish).

Usage:
  # Step A (before Suno): pick next episode & print Suno Advanced prompt
  python3 scripts/gorgai/run_episode.py --plan

  # Step B (after Suno takes are saved in takes_dir or single song.mp3): full automated build -> QA -> IG publish
  python3 scripts/gorgai/run_episode.py --slug who-sells-eggs --takes /path/to/takes_or_mp3 [--dry-publish | --skip-publish]
"""
import argparse
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ENGINE_DIR, EPISODES_DIR, MEDIA_DIR, ROOT, config, load_json


def run(cmd, cwd=None):
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true", help="Pick next queued episode and write suno_prompt.json")
    ap.add_argument("--slug", help="Episode slug from gorgai/catalogue.json")
    ap.add_argument("--takes", nargs="+", help="One or more Suno MP3/WAV files (or directory) to judge & build")
    ap.add_argument("--force-audio", action="store_true", help="Proceed even if Audio Judge clarity is below threshold")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--skip-vision", action="store_true")
    ap.add_argument("--skip-publish", action="store_true")
    ap.add_argument("--dry-publish", action="store_true")
    ap.add_argument("--sync", action="store_true", help="Sync IG insights & viewer comments first")
    a = ap.parse_args()

    py = sys.executable
    sd = os.path.dirname(os.path.abspath(__file__))

    if a.sync:
        run([py, os.path.join(sd, "publish_ig.py"), "--sync"])

    if a.plan:
        cmd = [py, os.path.join(sd, "plan.py")]
        if a.slug:
            cmd += ["--slug", a.slug]
        run(cmd)
        if not a.takes:
            return

    if not a.slug:
        raise SystemExit("Pass --slug <slug> (or --plan to pick next episode).")

    cfg = config()
    ep_dir = os.path.join(EPISODES_DIR, a.slug)
    os.makedirs(ep_dir, exist_ok=True)

    # 1. Audio Judge (if takes passed)
    if a.takes:
        cmd = [py, os.path.join(sd, "judge_song.py"), a.slug, *a.takes]
        if a.force_audio:
            cmd.append("--force")
        run(cmd)

    # 1b. Hook often, singer never stops: re-arrange the take on its bar grid (hook x3 after "Go!", rap and
    #     wordless drop out, gaps > 2.5 s closed) -> song.mp3 + alignment.json (originals kept as *_full)
    if os.path.exists(os.path.join(ep_dir, "alignment.json")):
        run([py, os.path.join(sd, "arrange_song.py"), a.slug])

    # 2. Auto-script + DSP beat/vocal + loudness-normalized audio.wav + ig.md
    run([py, os.path.join(sd, "auto_script.py"), a.slug])
    # 2b. Subtitles from the words Suno says were SUNG (Korean): real syllable times, repeated lines, no text in gaps
    run([py, os.path.join(sd, "sync_lines.py"), a.slug])
    script = load_json(os.path.join(ep_dir, "script.json"))
    audio_wav = os.path.join(ep_dir, "audio.wav")

    # 3. Render 3:4 IG Cover (?ep=<slug>&cover=1)
    cover_t = round(min(script["duration"] - 1.0, max(1.0, script.get("drop_t", 8.0))), 2)
    codefilm_dir = os.path.join(ROOT, "codefilm")
    run([
        "node", "engine/render.mjs", "films/gorgai-auto",
        "--query", f"ep={a.slug}&cover=1",
        "--prefix", f"{a.slug}_cover",
        "--stills", str(cover_t),
    ], cwd=codefilm_dir)
    # Find rendered still PNG and convert to crisp JPG cover
    out_dir = os.path.join(ENGINE_DIR, "out")
    still_candidates = [f for f in os.listdir(out_dir) if f.startswith(f"{a.slug}_cover") and f.endswith(".png")]
    if not still_candidates:
        raise RuntimeError(f"Cover still PNG not found in {out_dir}")
    still_png = os.path.join(out_dir, sorted(still_candidates)[-1])
    os.makedirs(MEDIA_DIR, exist_ok=True)
    cover_jpg = os.path.join(MEDIA_DIR, f"{a.slug}-cover.jpg")
    run(["ffmpeg", "-y", "-v", "error", "-i", still_png, "-q:v", "2", cover_jpg])

    # 4. Render Full 1080x1920 30fps Video with compact CRF 20
    video_mp4 = os.path.join(MEDIA_DIR, f"{a.slug}.mp4")
    run([
        "node", "engine/render.mjs", "films/gorgai-auto",
        "--query", f"ep={a.slug}",
        "--prefix", a.slug,
        "--workers", str(a.workers),
        "--crf", str(cfg["qa"]["crf"]),
        "--audio", audio_wav,
        "--out", video_mp4,
    ], cwd=codefilm_dir)

    # 5. Dual QA (Technical + Gemini Vision)
    qa_cmd = [py, os.path.join(sd, "qa.py"), a.slug, "--video", video_mp4, "--cover", cover_jpg]
    if a.skip_vision:
        qa_cmd.append("--skip-vision")
    run(qa_cmd)

    # 6. Publish to Instagram @claudw.island
    if not a.skip_publish:
        pub_cmd = [py, os.path.join(sd, "publish_ig.py"), a.slug]
        if a.dry_publish:
            pub_cmd.append("--dry")
        run(pub_cmd)


if __name__ == "__main__":
    main()
