#!/usr/bin/env python3
"""Zero-heavy-ML Auto Beat/Vocal Analyzer + Timeline/Caption/Audio Builder for DJ Gor Gai.

Uses ffmpeg + numpy DSP (2s) for exact 30fps vocal envelope, syllable onsets, BPM/downbeat grid, and drum energy,
combined with Gemini Audio (`gemini-api analyze`) for semantic section & call-and-response timestamps.

Outputs inside codefilm/films/gorgai-auto/episodes/<slug>/:
  - song_timing.json   (30fps vocal loudness envelope + syllable onsets + BPM/bar grid)
  - script.json        (complete film timeline read by codefilm/films/gorgai-auto/index.html)
  - audio.wav          (clip-trimmed 48kHz stereo WAV normalized to -14 LUFS with 0.25s end fade)
  - ig.md              (ready-to-post Instagram caption, hashtags, and pinned first comment)

Usage:
  python3 scripts/gorgai/auto_script.py <slug> [--song path/to/song.mp3]
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EPISODES_DIR, config, find_cat, gemini_analyze, load_json, now_utc, save_json

FPS = 30
SR = 22050
MAX_SEC = 95.0


def decode_band(song_path, af_filter):
    """Decode song to mono 22050Hz float32 PCM through an ffmpeg audio filter."""
    cmd = [
        "ffmpeg", "-v", "error", "-i", song_path,
        "-t", str(MAX_SEC), "-ac", "1", "-ar", str(SR),
        "-af", af_filter, "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def smooth(x, win):
    if win <= 1 or len(x) < win:
        return x
    k = np.ones(win, dtype=np.float32) / win
    return np.convolve(x, k, mode="same")


def frame_rms(y, frame_len, hop):
    n = max(1, (len(y) - frame_len) // hop + 1)
    idx = np.arange(frame_len)[None, :] + np.arange(n)[:, None] * hop
    idx = np.clip(idx, 0, max(0, len(y) - 1))
    return np.sqrt(np.mean(y[idx] ** 2, axis=1) + 1e-12)


def dsp_analyse(song_path, bpm_hint=135.0):
    """Fast pure-numpy DSP: 30fps vocal envelope, syllable onsets, BPM, bar origin, and drum energy per bar."""
    y_vox = decode_band(song_path, "highpass=f=260,lowpass=f=3000")
    y_low = decode_band(song_path, "highpass=f=40,lowpass=f=150")
    y_hat = decode_band(song_path, "highpass=f=3500,lowpass=f=9500")
    total_sec = len(y_vox) / SR

    # 1. 30fps vocal loudness envelope (0..1)
    hop30 = SR // FPS
    rms30 = frame_rms(y_vox, hop30 * 2, hop30)
    db = 20.0 * np.log10(rms30 + 1e-6)
    ref = float(np.percentile(db, 95))
    env = np.clip((db - (ref - 30.0)) / 30.0, 0.0, 1.0)

    # 2. Syllable onsets (~200 Hz frame rate -> 5ms resolution)
    hop_on = 110
    e2 = smooth(frame_rms(y_vox, 1024, hop_on), 9)
    f2 = SR / hop_on
    thr = float(np.max(e2)) * 0.06
    min_dist = int(0.085 * f2)
    peaks = []
    for i in range(1, len(e2) - 1):
        if e2[i] > e2[i - 1] and e2[i] >= e2[i + 1] and e2[i] > thr:
            if not peaks or i - peaks[-1] >= min_dist:
                peaks.append(i)
            elif e2[i] > e2[peaks[-1]]:
                peaks[-1] = i
    onsets = []
    for p in peaks:
        i = p
        while i > 0 and e2[i] > e2[p] * 0.5:
            i -= 1
        t = round(i / f2, 3)
        if not onsets or t - onsets[-1] > 0.08:
            onsets.append(t)

    # 3. Tempo estimation around [124, 146] BPM via low+hat onset-flux autocorrelation
    hop_b = 220  # 100 Hz
    fb = SR / hop_b
    low_r = frame_rms(y_low, 1024, hop_b)
    hat_r = frame_rms(y_hat, 1024, hop_b)
    m_len = min(len(low_r), len(hat_r))
    flux = np.maximum(0.0, np.diff(low_r[:m_len], prepend=0)) + \
           0.6 * np.maximum(0.0, np.diff(hat_r[:m_len], prepend=0))
    flux = smooth(flux, 3)
    best_bpm, best_score = float(bpm_hint or 135.0), -1.0
    for bpm_x10 in range(1260, 1441, 2):
        bpm_c = bpm_x10 / 10.0
        lag = int(round(60.0 / bpm_c * fb))
        if lag <= 0 or lag * 4 >= len(flux):
            continue
        # Score beat + 2-beat + 4-beat periodicity with mild prior near bpm_hint
        s1 = float(np.dot(flux[:-lag], flux[lag:]))
        s2 = float(np.dot(flux[:-2 * lag], flux[2 * lag:]))
        s4 = float(np.dot(flux[:-4 * lag], flux[4 * lag:]))
        prior = math.exp(-((bpm_c - (bpm_hint or 135.0)) ** 2) / (2 * 6.0 ** 2))
        sc = (s1 + 0.8 * s2 + 0.6 * s4) * (0.85 + 0.15 * prior)
        if sc > best_score:
            best_score, best_bpm = sc, bpm_c

    # 4. Downbeat phase (origin in [0, bar_sec)) maximizing low-end attack on beat 1
    beat_sec = 60.0 / best_bpm
    bar_sec = beat_sec * 4.0
    low_flux = np.maximum(0.0, np.diff(frame_rms(y_low, 1024, hop_b), prepend=0))
    best_orig, best_ph = 0.0, -1.0
    for step_ms in range(0, int(bar_sec * 1000), 20):
        o = step_ms / 1000.0
        bars = np.arange(o, total_sec - 0.1, bar_sec)
        idxs = np.clip((bars * fb).astype(int), 0, len(low_flux) - 1)
        ph = float(np.sum(low_flux[idxs]))
        if ph > best_ph:
            best_ph, best_orig = ph, o

    # 5. Per-bar drum & bass energy -> detect drums/light/drop/stop spans
    n_bars = int((total_sec - best_orig) // bar_sec)
    low_rms = low_r
    hat_rms = hat_r
    bar_low, bar_hat = [], []
    for b in range(n_bars):
        i0 = max(0, int((best_orig + b * bar_sec) * fb))
        i1 = min(len(low_rms), int((best_orig + (b + 1) * bar_sec) * fb))
        bar_low.append(float(np.mean(low_rms[i0:i1])) if i1 > i0 else 0.0)
        bar_hat.append(float(np.mean(hat_rms[i0:i1])) if i1 > i0 else 0.0)
    max_low = max(bar_low) if bar_low else 1.0
    max_hat = max(bar_hat) if bar_hat else 1.0
    drums_bars = [b + 1 for b in range(n_bars) if (bar_hat[b] / max_hat > 0.35 or bar_low[b] / max_low > 0.45)]
    drop_bars = [b + 1 for b in range(n_bars) if (bar_low[b] / max_low > 0.62 and bar_hat[b] / max_hat > 0.45)]

    def compress_ranges(bars):
        if not bars:
            return []
        out = [[bars[0], bars[0]]]
        for b in bars[1:]:
            if b <= out[-1][1] + 1:
                out[-1][1] = b
            else:
                out.append([b, b])
        return out

    return {
        "fps": FPS,
        "bpm": round(best_bpm, 2),
        "bar": round(bar_sec, 4),
        "origin": round(best_orig, 3),
        "duration_raw": round(total_sec, 3),
        "env": [round(float(v), 2) for v in env],
        "onsets": onsets,
        "drums_ranges": compress_ranges(drums_bars),
        "drop_ranges": compress_ranges(drop_bars),
    }


def gemini_song_map(song_path, ep, dsp):
    """Ask Gemini Audio to map every lyrical section & gloss card timestamps directly from the MP3."""
    words_list = [f'{i}: {w["en"]} -> {w["th"]} ({w["rom"]})' for i, w in enumerate(ep["words"])]
    prompt = f"""Listen carefully to this Thai-English UK Garage song ({dsp['bpm']} BPM, 1 bar = {dsp['bar']:.3f}s) for:
- Thai tongue-twister: {ep['line_th']} ({ep['line_rom']})
- Word list: {'; '.join(words_list)}
- Trap words: {ep['trap']['th']} ({ep['trap']['rom']})

Return ONLY valid JSON with exact timestamps in seconds (floats) from the audio file:
{{
  "hook_start_sec": <float, when the Thai hook vocal first begins (0.0 if right at start)>,
  "clip_end_sec": <float, best clean ending beat between hook_start_sec+40 and hook_start_sec+78>,
  "hook_lines": [
    {{"t0": <float>, "t1": <float>}}
  ],
  "can_you_say": {{"t0": <float>, "t1": <float>}},
  "thai_is_easy": {{"t0": <float>, "t1": <float>}},
  "gloss_cards": [
    {{"word_index": <int>, "q_t": <float, English question start>, "a_t": <float, Thai answer start>}}
  ],
  "trap_card": {{"t0": <float>, "pop_t": <float>, "easy_t": <float>, "t1": <float>}},
  "fail_stutter": {{"t0": <float>, "t1": <float>, "note": "<what the fail/stutter sounds like>"}},
  "say_3x_go": {{"t0": <float>, "go_t": <float>, "t1": <float>}},
  "chant_lines": [
    {{"t0": <float>, "t1": <float>, "label": "1x"}}
  ],
  "drop_sec": <float, main beat drop timestamp>,
  "drop_lines": [
    {{"t0": <float>, "t1": <float>}}
  ],
  "outro_sec": <float, final 'Your turn' or last 3 seconds before clip_end_sec>
}}
Be accurate to within 0.2s. If a section is absent in this take, set it to null or empty list."""
    return gemini_analyze([song_path], prompt)


def syllable_times(t0, t1, nsyl, onsets):
    """Map nsyl syllables inside [t0, t1) using measured vocal onsets with rhythmic grid fallback."""
    cand = [t for t in onsets if t0 - 0.05 <= t < t1 - 0.02]
    if len(cand) >= nsyl:
        # Pick nsyl evenly-spaced indices if over-detected, or first nsyl if close
        if len(cand) <= nsyl + 2:
            chosen = cand[:nsyl]
        else:
            idxs = [round(i * (len(cand) - 1) / max(1, nsyl - 1)) for i in range(nsyl)]
            chosen = [cand[i] for i in idxs]
        return [round(float(x), 3) for x in chosen]
    # Evenly spaced fallback snapped to nearest onset within 70ms
    dur = max(0.5, t1 - t0)
    out = []
    for i in range(nsyl):
        est = t0 + dur * (i / max(1, nsyl))
        near = min(onsets, key=lambda o: abs(o - est)) if onsets else est
        out.append(round(float(near if abs(near - est) < 0.07 else est), 3))
    return out


def write_ig_md(ep, cfg, out_path):
    gloss_str = " · ".join(f'{w["th"]} {w["en"].lower()}' for w in ep["words"])
    # dedupe gloss_str while keeping order
    seen, parts = set(), []
    for w in ep["words"]:
        k = w["th"]
        if k not in seen:
            seen.add(k)
            parts.append(f'{w["th"]} {w["en"].lower()}')
    gloss_str = " · ".join(parts)
    hashtags = " ".join(cfg["hashtags"])
    line_rom_clean = ep["line_rom"].rstrip("!")
    line_en_clean = ep["line_en"].strip("()")
    md = f"""# Instagram post: {ep['slug']}

Video `media/{ep['slug']}.mp4`, cover `media/{ep['slug']}-cover.jpg`

## Title (first line of the caption)
Say it 3x fast: {ep['line_th']} {ep['emoji']}

## Caption
Say it 3x fast: {ep['line_th']} {ep['emoji']}

Thai is easy, innit? 😏
{line_rom_clean}
= {line_en_clean}

The trap 👉 {ep['trap']['explain']}

{gloss_str}

Your turn: say it 3 times fast and drop your attempt in the comments 👇
พูดให้ได้ 3 รอบติด ไม่ลิ้นพันก็เก่งแล้ว 😂

## Hashtags
{hashtags}

## First comment (pin it)
{ep['trap']['comment']}
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(md)


def render_audio_wav(song_path, clip0, duration, out_wav):
    """Trim song.mp3 to [clip0, clip0+duration], fade out last 0.25s, normalize to -14 LUFS 48kHz stereo."""
    tmp_wav = out_wav + ".raw.wav"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{clip0:.3f}", "-i", song_path, "-t", f"{duration:.3f}",
        "-af", f"afade=t=out:st={max(0.1, duration - 0.25):.3f}:d=0.25",
        "-ar", "48000", "-ac", "2", tmp_wav,
    ], check=True)
    # 2-pass loudnorm to guarantee -14 LUFS and <= -1.5 dBTP
    p1 = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", tmp_wav,
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-",
    ], capture_output=True, text=True, check=True).stderr
    import re
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1, re.S)
    if m:
        L = json.loads(m.group(0))
        af = (
            f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={L['input_i']}:measured_TP={L['input_tp']}:"
            f"measured_LRA={L['input_lra']}:measured_thresh={L['input_thresh']}:offset={L['target_offset']}:linear=true"
        )
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", tmp_wav,
            "-af", af, "-ar", "48000", "-ac", "2", out_wav,
        ], check=True)
        os.remove(tmp_wav)
    else:
        os.replace(tmp_wav, out_wav)


def build_script(slug, song_path, map_path=None):
    cfg = config()
    ep = find_cat(slug)
    ep_dir = os.path.join(EPISODES_DIR, slug)
    os.makedirs(ep_dir, exist_ok=True)
    local_song = os.path.join(ep_dir, "song.mp3")
    if os.path.abspath(song_path) != os.path.abspath(local_song):
        shutil.copy2(song_path, local_song)

    judge = load_json(os.path.join(ep_dir, "audio_judge.json")) or {}
    bpm_hint = 135.0
    if judge.get("takes"):
        bpm_hint = float(judge["takes"][0].get("estimated_bpm") or 135.0)

    print(f"[1/4] DSP beat & vocal analysis ({os.path.basename(local_song)}) ...")
    dsp = dsp_analyse(local_song, bpm_hint=bpm_hint)
    save_json(os.path.join(ep_dir, "song_timing.json"), dsp)
    print(f"      BPM={dsp['bpm']} bar={dsp['bar']}s origin={dsp['origin']}s onsets={len(dsp['onsets'])}")

    if map_path:  # hand-made map (e.g. when the Gemini quota is out): same JSON shape as gemini_song_map returns
        print(f"[2/4] Using hand-made song map {map_path} ...")
        smap = load_json(map_path)
    else:
        print("[2/4] Gemini Audio semantic section mapping ...")
        smap = gemini_song_map(local_song, ep, dsp)
    save_json(os.path.join(ep_dir, "song_map.json"), smap)

    bpm, bar, orig = dsp["bpm"], dsp["bar"], dsp["origin"]
    step = bar / 16.0
    nsyl = max(s for w in ep["words"] for s in w["syl"]) + 1

    # Snap clip0 to nearest bar line near hook_start_sec (if intro > 2.2s) so frame 0 opens right on the hook
    raw_hook = float(smap.get("hook_start_sec") or 0.0)
    if raw_hook > 2.2:
        hook_bar = max(1, int(round((raw_hook - orig) / bar)) + 1)
        clip0 = round(max(0.0, orig + (hook_bar - 1) * bar - 0.12), 3)
    else:
        clip0 = 0.0

    raw_end = float(smap.get("clip_end_sec") or (clip0 + 58.0))
    raw_end = max(clip0 + 36.0, min(dsp["duration_raw"] - 0.1, min(clip0 + 78.0, raw_end)))
    end_bar = max(1, int(round((raw_end - orig) / bar)) + 1)
    clip1 = round(min(dsp["duration_raw"] - 0.05, orig + (end_bar - 1) * bar), 3)
    duration = round(clip1 - clip0, 3)

    def c(t):
        return round(float(t) - clip0, 3)

    def in_clip(t0, t1):
        return t0 is not None and t1 is not None and t1 > clip0 + 0.1 and t0 < clip1 - 0.1

    lines, cards = [], []

    def add_thai(t0, t1, lid, **kw):
        if not in_clip(t0, t1):
            return
        ct0, ct1 = max(0.0, c(t0)), min(duration, c(t1))
        syls = [round(x - clip0, 3) for x in syllable_times(max(clip0, t0), min(clip1, t1), nsyl, dsp["onsets"])]
        lines.append(dict(id=lid, t0=ct0, t1=ct1, rom=ep["line_rom"], th=ep["line_th"], words=True, syl=syls, **kw))

    def add_sub(t0, t1, lid, **kw):
        if not in_clip(t0, t1):
            return
        lines.append(dict(id=lid, t0=max(0.0, c(t0)), t1=min(duration, c(t1)), **kw))

    # Hook lines (alternate line1 & line2 if episode has a 2-part tongue-twister)
    hooks = smap.get("hook_lines") or [{"t0": clip0, "t1": clip0 + bar * 2}, {"t0": clip0 + bar * 2, "t1": clip0 + bar * 4}]
    for i, h in enumerate(hooks[:3]):
        if ep.get("line2_th") and i % 2 == 1:
            add_sub(h["t0"], h["t1"], f"H{i+1}", rom=ep["line2_rom"], th=ep["line2_th"],
                    en=ep["line_en"] if i == len(hooks[:3]) - 1 else None)
        else:
            add_thai(h["t0"], h["t1"], f"H{i+1}", en=ep["line_en"] if i == len(hooks[:3]) - 1 else None)

    if smap.get("can_you_say"):
        add_sub(smap["can_you_say"]["t0"], smap["can_you_say"]["t1"], "Q1", rom="Can you say it 3x fast?", size=24, cta=True)
    if smap.get("thai_is_easy"):
        add_sub(smap["thai_is_easy"]["t0"], smap["thai_is_easy"]["t1"], "E1", rom="Thai is easy, innit?")

    # Gloss cards
    gcards = smap.get("gloss_cards") or []
    for i, g in enumerate(gcards):
        wi = int(g.get("word_index", i)) % len(ep["words"])
        wd = ep["words"][wi]
        q_t = float(g.get("q_t", 0))
        a_t = float(g.get("a_t", q_t + 0.6))
        nxt = float(gcards[i + 1]["q_t"]) if i + 1 < len(gcards) else (a_t + 1.2)
        if in_clip(q_t, nxt):
            cards.append(dict(
                id=f"G{i}", t0=max(0.0, c(q_t - 0.1)), t1=min(duration, c(nxt - 0.08)),
                q=wd["en"] + "?", rom=wd["rom"], th=wd["th"], pop=max(0.0, c(a_t)),
            ))

    if smap.get("trap_card"):
        tc = smap["trap_card"]
        if in_clip(tc.get("t0"), tc.get("t1")):
            cards.append(dict(
                id="G_TRAP", t0=max(0.0, c(tc["t0"])), t1=min(duration, c(tc["t1"])),
                q=ep["trap"]["q"], rom=ep["trap"]["rom"], th=ep["trap"]["th"],
                pop=max(0.0, c(tc.get("pop_t", tc["t0"] + 0.4))),
                easy=max(0.0, c(tc.get("easy_t", tc["t1"] - 0.7))),
            ))

    fail_span = None
    if smap.get("fail_stutter") and in_clip(smap["fail_stutter"].get("t0"), smap["fail_stutter"].get("t1")):
        ft0, ft1 = smap["fail_stutter"]["t0"], smap["fail_stutter"]["t1"]
        fail_span = [max(0.0, c(ft0)), min(duration, c(ft1))]
        add_sub(ft0, ft1, "F1", rom=ep["fail_line"]["rom"], th=ep["fail_line"]["th"], en="(tongue-tied!)", fail=True)

    if smap.get("say_3x_go") and in_clip(smap["say_3x_go"].get("t0"), smap["say_3x_go"].get("t1")):
        sg = smap["say_3x_go"]
        go_t = float(sg.get("go_t", sg["t1"] - 1.0))
        add_sub(sg["t0"], go_t, "Q2", rom="Say it three times fast...")
        add_sub(go_t, sg["t1"], "Q3", rom="GO!", size=40, cta=True)

    for i, ch in enumerate(smap.get("chant_lines") or []):
        if ep.get("line2_th") and i % 2 == 1:
            add_sub(ch["t0"], ch["t1"], f"C{i}", rom=ep["line2_rom"], th=ep["line2_th"], count=ch.get("label") or f"{i+1}x")
        else:
            add_thai(ch["t0"], ch["t1"], f"C{i}", count=ch.get("label") or f"{i+1}x")

    drop_t = float(smap.get("drop_sec") or (clip0 + duration * 0.62))
    drop_clip = max(4.0, min(duration - 6.0, c(drop_t)))
    for i, dl in enumerate(smap.get("drop_lines") or []):
        if ep.get("line2_th") and i % 2 == 1:
            add_sub(dl["t0"], dl["t1"], f"D{i}", rom=ep["line2_rom"], th=ep["line2_th"])
        else:
            add_thai(dl["t0"], dl["t1"], f"D{i}", count="DROP" if i == 0 else None)

    outro_t = max(duration - 3.6, min(duration - 1.8, c(float(smap.get("outro_sec") or (clip1 - 3.0)))))
    # Trim any line colliding with END
    for ln in lines:
        if ln["t1"] > outro_t:
            ln["t1"] = round(outro_t, 3)
    lines = [ln for ln in lines if ln["t1"] - ln["t0"] > 0.25]
    lines.append(dict(id="END", t0=round(outro_t, 3), t1=round(duration + 0.1, 3),
                      rom="Your turn! Say it 3x fast", th=ep["line_th"], size=22, cta=True))

    # Avoid overlap between consecutive subtitle lines
    lines.sort(key=lambda x: x["t0"])
    for i in range(len(lines) - 1):
        if lines[i]["t1"] > lines[i + 1]["t0"]:
            lines[i]["t1"] = round(max(lines[i]["t0"] + 0.2, lines[i + 1]["t0"] - 0.03), 3)

    # Dynamic camera shots cut cleanly on bar boundaries
    shot_names = ["S1_hook_wide", "S2_dj_decks", "S3_actor_action", "S4_dj_cta", "S5_two_shot",
                  "S6_gloss_low", "S7_actor_close", "S8_fail_dj", "S9_go_push", "S10_drop_orbit",
                  "S11_dj_hype", "S12_crane", "S13_dj_solo", "S14_your_turn"]
    shots = []
    cur = 0.0
    bar_idx = 0
    while cur < duration - 0.1:
        # Cut every 2 bars (or 1 bar near fail/outro)
        span_bars = 2
        nxt = min(duration, round(cur + span_bars * bar, 3))
        if duration - nxt < bar * 0.8:
            nxt = duration
        # Pick semantically matching shot name
        if cur < bar * 2:
            name = "S1_hook_wide"
        elif cur < bar * 4:
            name = "S2_dj_decks"
        elif fail_span and cur < fail_span[1] and nxt > fail_span[0]:
            name = "S8_fail_dj"
        elif cur >= outro_t - 0.2:
            name = "S14_your_turn"
        elif cur >= drop_clip - 0.3:
            name = ["S10_drop_orbit", "S11_dj_hype", "S12_crane", "S13_dj_solo"][bar_idx % 4]
        else:
            name = ["S3_actor_action", "S4_dj_cta", "S5_two_shot", "S6_gloss_low", "S7_actor_close"][bar_idx % 5]
        shots.append(dict(t0=round(cur, 3), t1=round(nxt, 3), name=name))
        cur = nxt
        bar_idx += 1

    # DJ Gor Gai poses across the clip
    poses = []
    for sh in shots:
        if sh["name"] == "S8_fail_dj":
            poses.append([sh["t0"], sh["t1"], "fail", "fail"])
        elif sh["name"] == "S14_your_turn":
            poses.append([sh["t0"], sh["t1"] + 0.5, "point", "happy"])
        elif sh["name"] in ("S10_drop_orbit", "S13_dj_solo"):
            poses.append([sh["t0"], sh["t1"], "scratch", "smug"])
        elif sh["name"] == "S11_dj_hype":
            poses.append([sh["t0"], sh["t1"], "hype", "laugh"])
        elif sh["name"] in ("S4_dj_cta", "S9_go_push"):
            poses.append([sh["t0"], sh["t1"], "point", "happy"])
        elif sh["name"] == "S2_dj_decks":
            poses.append([sh["t0"], sh["t1"], "shrug", "smug"])
        else:
            poses.append([sh["t0"], sh["t1"], "idle", "happy"])

    # Sky transition: late afternoon -> Bangkok dusk with lamps at the drop. Peak 0.5, not 1.0: full night made the
    # last third of the clip dark and the actors silhouettes (user: "ตอนหลังมันฉากมืดตลอด").
    night = [[0.0, 0.12], [max(2.0, round(drop_clip - bar, 2)), 0.25], [round(drop_clip, 2), 0.5]]

    # Slice vocal envelope from clip0
    i0 = int(clip0 * FPS)
    venv = dsp["env"][i0 : i0 + int(math.ceil(duration * FPS)) + 10]

    # Convert bar-index drum spans to clip-relative bars
    bar_shift = int(round(clip0 / bar))
    drums_rel = [[max(1, a - bar_shift), max(1, b - bar_shift)] for a, b in dsp["drums_ranges"] if b > bar_shift]
    drop_rel = [[max(1, a - bar_shift), max(1, b - bar_shift)] for a, b in dsp["drop_ranges"] if b > bar_shift]

    script = {
        "slug": slug,
        "line_th": ep["line_th"],
        "line2_th": ep.get("line2_th"),
        "line_rom": ep["line_rom"],
        "line_en": ep["line_en"],
        "emoji": ep["emoji"],
        "theme": ep["theme"],
        "scene": ep["scene"],
        "bpm": bpm,
        "bar": bar,
        "step": round(step, 5),
        "origin": round(orig - clip0, 4),
        "clip0": clip0,
        "fps": FPS,
        "width": 1080,
        "height": 1920,
        "duration": duration,
        "drop_t": round(drop_clip, 3),
        "fail": fail_span or [round(drop_clip - bar * 2, 3), round(drop_clip - bar, 3)],
        "words": ep["words"],
        "lines": lines,
        "cards": cards,
        "shots": shots,
        "poses": poses,
        "night": night,
        "music": {"drums": drums_rel or [[1, 40]], "drop": drop_rel},
        "venv": venv,
        "venv_fps": FPS,
        "built_at": now_utc(),
    }
    save_json(os.path.join(ep_dir, "script.json"), script)
    write_ig_md(ep, cfg, os.path.join(ep_dir, "ig.md"))

    print(f"[3/4] Cutting & normalizing audio.wav ({duration}s from {clip0}s, -14 LUFS) ...")
    audio_wav = os.path.join(ep_dir, "audio.wav")
    render_audio_wav(local_song, clip0, duration, audio_wav)

    print(f"[4/4] Done: {ep_dir}/script.json ({duration}s, {len(lines)} lines, {len(cards)} cards, {len(shots)} shots)")
    return script


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--song", help="Path to winning song.mp3 (defaults to episodes/<slug>/song.mp3)")
    ap.add_argument("--map", help="Use this song_map.json instead of asking Gemini (quota out / offline)")
    a = ap.parse_args()
    song = a.song or os.path.join(EPISODES_DIR, a.slug, "song.mp3")
    if not os.path.exists(song):
        raise SystemExit(f"Song file not found: {song}")
    build_script(a.slug, song, a.map)


if __name__ == "__main__":
    main()
