#!/usr/bin/env python3
"""Dual Quality Gate (Technical + Gemini Vision) for a rendered DJ Gor Gai episode.

Usage:
  python3 scripts/gorgai/qa.py <slug> [--video path.mp4] [--cover path.jpg] [--skip-vision]
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, MEDIA_DIR, config, find_cat, gemini_analyze, now_utc, save_json


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--video")
    ap.add_argument("--cover")
    ap.add_argument("--skip-vision", action="store_true")
    a = ap.parse_args()

    cfg = config()["qa"]
    ep = find_cat(a.slug)
    ep_dir = os.path.join(EPISODES_DIR, a.slug)
    mp4 = a.video or os.path.join(MEDIA_DIR, f"{a.slug}.mp4")
    cover = a.cover or os.path.join(MEDIA_DIR, f"{a.slug}-cover.jpg")
    contact = os.path.join(ep_dir, "contact.jpg")

    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

    check("video file exists", os.path.exists(mp4), mp4)
    check("cover file exists", os.path.exists(cover), cover)
    if not os.path.exists(mp4):
        raise SystemExit(f"Missing video: {mp4}")

    size_mb = os.path.getsize(mp4) / (1024 * 1024)
    check(f"file size <= {cfg['max_file_mb']} MB", size_mb <= cfg["max_file_mb"], f"{size_mb:.1f} MB")

    pr = json.loads(sh(
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels:format=duration",
        "-of", "json", mp4,
    ).stdout or "{}")
    v = next((s for s in pr.get("streams", []) if s["codec_type"] == "video"), {})
    au = next((s for s in pr.get("streams", []) if s["codec_type"] == "audio"), {})
    dur = float(pr.get("format", {}).get("duration", 0))

    check("video 1080x1920 h264", v.get("codec_name") == "h264" and v.get("width") == 1080 and v.get("height") == 1920,
          f"{v.get('codec_name')} {v.get('width')}x{v.get('height')}")
    max_dur = cfg["max_duration_sec"] if not ep.get("medley") else 180  # a medley is longer than one episode; Reels via the API take up to 15 min
    check(f"duration {cfg['min_duration_sec']}-{max_dur}s",
          cfg["min_duration_sec"] <= dur <= max_dur, f"{dur:.2f}s")
    check("audio aac stereo 48k",
          au.get("codec_name") == "aac" and au.get("channels") == 2 and au.get("sample_rate") == "48000",
          f"{au.get('codec_name')} {au.get('channels')}ch {au.get('sample_rate')}")

    # Loudness check
    ln = sh("ffmpeg", "-hide_banner", "-i", mp4, "-af", "loudnorm=I=-14:TP=-1.5:print_format=json", "-f", "null", "-").stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", ln, re.S)
    if m:
        L = json.loads(m.group(0))
        check("loudness -14 LUFS +-2.0", abs(float(L["input_i"]) + 14.0) <= 2.0, f"{L['input_i']} LUFS")
        check("true peak <= -0.9 dBTP", float(L["input_tp"]) <= -0.9, f"{L['input_tp']} dBTP")
    else:
        check("loudness measured", False, "no loudnorm output")

    # Black & freeze checks
    bd = sh("ffmpeg", "-hide_banner", "-i", mp4, "-vf", "blackdetect=d=0.2:pix_th=0.08", "-an", "-f", "null", "-").stderr
    blacks = re.findall(r"black_start:([\d.]+)", bd)
    check("no black frames", not blacks, ", ".join(blacks[:5]))

    fz = sh("ffmpeg", "-hide_banner", "-i", mp4, "-vf", "freezedetect=n=0.0005:d=3.0", "-an", "-f", "null", "-").stderr
    frozen = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", fz) if float(x) < dur - 3.5]
    check("no frozen picture", not frozen, ", ".join(f"{x:.1f}s" for x in frozen[:5]))

    # Contact sheet (12 frames, 6x2)
    os.makedirs(ep_dir, exist_ok=True)
    sh("ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", f"fps=12/{dur:.3f},scale=270:480,tile=6x2", "-frames:v", "1", "-q:v", "4", contact)
    check("contact sheet generated", os.path.exists(contact), contact)

    # Gate 2: Gemini Vision QA
    vision = None
    if not a.skip_vision and os.path.exists(contact) and os.path.exists(cover):
        print("Running Gemini Vision QA on contact.jpg + cover.jpg ...")
        prompt = f"""You are the Quality Assurance director for a viral 3D voxel Instagram Reels channel starring DJ Gor Gai (a white voxel rooster DJ wearing a pink track jacket, teal headphones, red mohawk comb, gold ก necklace, behind a DJ booth saying 'GOR GAI ON THE DECKS').
Image 1 is a 12-frame contact sheet across the episode for '{ep['line_th']}'.
Image 2 is the 9:16 Instagram cover image (central 3:4 area is shown on the profile grid).

Inspect strictly for visual defects and return ONLY valid JSON:
{{
  "dj_gorgai_visible": <bool, is DJ Gor Gai clearly visible in multiple frames and on the cover?>,
  "subtitle_overlap_issue": <bool, true ONLY if subtitles severely cover DJ Gor Gai's face or clip off screen edges>,
  "cover_readable_3x4": <bool, is the cover title 'Say it 3x fast?' + '{ep['line_th']}' crisp and centered?>,
  "visual_glitch": <bool, true if there are black boxes, broken geometry, blank frames, or corrupted text>,
  "overall_score": <int 1-10>,
  "notes": "<1-2 concise sentences>"
}}"""
        vision = gemini_analyze([contact, cover], prompt)
        check("vision: DJ Gor Gai visible", vision.get("dj_gorgai_visible"), vision.get("notes", ""))
        check("vision: no severe text overlap", not vision.get("subtitle_overlap_issue"), vision.get("notes", ""))
        check("vision: cover crisp & readable", vision.get("cover_readable_3x4"), vision.get("notes", ""))
        check("vision: no visual glitch", not vision.get("visual_glitch"), vision.get("notes", ""))
        check(f"vision: overall_score >= {cfg['min_vision_score']}",
              int(vision.get("overall_score", 0)) >= cfg["min_vision_score"],
              f"{vision.get('overall_score')}/10 — {vision.get('notes', '')}")

    # Text checks from script.json (viewers complain about missing translation and dead air)
    sp = os.path.join(ep_dir, "script.json")
    if os.path.exists(sp):
        sj = json.load(open(sp, encoding="utf-8"))
        sung = [l for l in sj.get("lines", []) if l.get("th") and not (l.get("fail") or l.get("cue") or l.get("cta"))]
        miss = [l["id"] for l in sung if not (l.get("en") or l.get("rom_en"))]  # rom_en: the sung line is English itself
        check("every sung line shows its English translation", not miss, "missing: " + ", ".join(miss))
        spans = sorted([(l["t0"], l["t1"]) for l in sj.get("lines", [])] + [(c["t0"], c["t1"]) for c in sj.get("cards", [])])
        cur, dead = 0.0, []
        for s0, s1 in spans:
            if s0 - cur >= 2.2:
                dead.append(f"{cur:.1f}-{s0:.1f}s")
            cur = max(cur, s1)
        if sj.get("duration", 0) - cur >= 2.2:
            dead.append(f"{cur:.1f}-{sj['duration']:.1f}s")
        check("no text-free stretch >= 2.2 s", not dead, ", ".join(dead))

        # The singer never stops (user, 2026-12-15): no stretch with no sung word longer than 3 s inside the clip.
        # close_gaps.py cuts Suno's instrumental drops/tails down on the bar grid before the film is timed.
        alp = os.path.join(ep_dir, "alignment.json")
        if os.path.exists(alp) and not ep.get("medley"):
            c0 = float(sj.get("clip0") or 0.0)
            c1 = c0 + float(sj.get("duration", 0))
            ws = sorted((float(w["start_s"]), float(w["end_s"])) for w in json.load(open(alp, encoding="utf-8"))["words"]
                        if w.get("success") and w.get("start_s") is not None and c0 <= float(w["start_s"]) < c1)
            cur, quiet = c0, []
            for w0, w1 in ws + [(c1, c1)]:
                if w0 - cur > 3.0:
                    quiet.append(f"{cur - c0:.1f}-{w0 - c0:.1f}s")
                cur = max(cur, w1)
            check("singer never stops > 3 s (run close_gaps.py)", not quiet, ", ".join(quiet))

    ok = all(c["ok"] for c in checks)
    save_json(os.path.join(ep_dir, "qa.json"), {
        "slug": a.slug,
        "checked_at": now_utc(),
        "ok": ok,
        "checks": checks,
        "vision": vision,
    })

    for c in checks:
        print(("PASS " if c["ok"] else "FAIL ") + c["check"] + (f"  ({c['detail']})" if c["detail"] else ""))
    print("QA", "PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
