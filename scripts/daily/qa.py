#!/usr/bin/env python3
"""Dual Quality Gate for one rendered episode (Technical QA + Deterministic Pixel Visual QA + Gemini Vision QA).
Exit code 1 if any check fails; writes qa.json and contact.jpg.

  python3 scripts/daily/qa.py <episode dir>
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def pixel_visual_checks(sheet_path, thumb_path, check):
    """Deterministic visual checks (runs everywhere with ZERO API keys)."""
    if not os.path.exists(sheet_path):
        check('visual: contact sheet exists', False, 'missing contact.jpg')
        return
    im = np.asarray(Image.open(sheet_path).convert('RGB'), dtype=np.float32)
    # contact.jpg is 6 cols x 2 rows of 270x480 tiles
    h, w, _ = im.shape
    tw, th = w // 6, h // 2
    tile_lumas = []
    center_stds = []
    for r in range(2):
        for c in range(6):
            tile = im[r * th:(r + 1) * th, c * tw:(c + 1) * tw]
            # center subject band (y: 24%..72%, x: 15%..85%) — excludes top HUD & bottom podium
            center = tile[int(th * 0.24):int(th * 0.72), int(tw * 0.15):int(tw * 0.85)]
            luma = 0.299 * center[:, :, 0] + 0.587 * center[:, :, 1] + 0.114 * center[:, :, 2]
            tile_lumas.append(float(luma.mean()))
            center_stds.append(float(luma.std()))

    min_luma, base_luma = min(tile_lumas), tile_lumas[0]
    min_std = min(center_stds)
    # Catch dark-blob / black-box rendering glitches (mid-frame collapse vs intact frame)
    dark_glitch = (base_luma > 60 and min_luma < 26) or (min_luma < 18)
    check('visual: no dark-blob glitch', not dark_glitch, f'min_luma={min_luma:.1f} base={base_luma:.1f}')
    check('visual: 3D subject detail present', min_std >= 16.0, f'min_std={min_std:.1f}')

    if os.path.exists(thumb_path):
        tim = np.asarray(Image.open(thumb_path).convert('RGB'), dtype=np.float32)
        tluma = 0.299 * tim[:, :, 0] + 0.587 * tim[:, :, 1] + 0.114 * tim[:, :, 2]
        tstd = float(tluma.std())
        tmean = float(tluma.mean())
        check('visual: thumbnail contrast & pop', 40.0 <= tmean <= 230.0 and tstd >= 35.0, f'mean={tmean:.1f} std={tstd:.1f}')


def main(d):
    mp4, info, md = (
        os.path.join(d, 'episode.mp4'),
        json.load(open(os.path.join(d, 'info.json'))),
        json.load(open(os.path.join(d, 'metadata.json'))),
    )
    checks = []

    def check(name, ok, detail=''):
        checks.append({'check': name, 'ok': bool(ok), 'detail': detail})

    pr = json.loads(sh('ffprobe', '-v', 'error', '-count_frames', '-show_entries',
                       'stream=codec_type,codec_name,width,height,nb_read_frames,sample_rate,channels:format=duration',
                       '-of', 'json', mp4).stdout or '{}')
    v = next((s for s in pr.get('streams', []) if s['codec_type'] == 'video'), {})
    a = next((s for s in pr.get('streams', []) if s['codec_type'] == 'audio'), {})
    fps = 30
    want_frames = round(info['duration'] * fps)
    dur = float(pr.get('format', {}).get('duration', 0))
    mb = os.path.getsize(mp4) / (1024 * 1024)
    check('video 1080x1920 h264', v.get('codec_name') == 'h264' and v.get('width') == 1080 and v.get('height') == 1920,
          f"{v.get('codec_name')} {v.get('width')}x{v.get('height')}")
    check('frame count', int(v.get('nb_read_frames', 0)) == want_frames, f"{v.get('nb_read_frames')} / {want_frames}")
    check('duration', abs(dur - info['duration']) < 0.15, f'{dur:.2f}s / {info["duration"]:.2f}s')
    check('duration fits Shorts (<= 180 s)', dur <= 180, f'{dur:.1f}s')
    check('file size <= 75 MB', mb <= 75.0, f'{mb:.1f} MB')
    check('audio aac stereo 48k', a.get('codec_name') == 'aac' and a.get('channels') == 2 and a.get('sample_rate') == '48000',
          f"{a.get('codec_name')} {a.get('channels')}ch {a.get('sample_rate')}")

    ln = sh('ffmpeg', '-hide_banner', '-i', mp4, '-af', 'loudnorm=I=-14:TP=-1.5:print_format=json', '-f', 'null', '-').stderr
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', ln, re.S)
    if m:
        L = json.loads(m.group(0))
        check('loudness -14 LUFS +-1.5', abs(float(L['input_i']) + 14) <= 1.5, f"{L['input_i']} LUFS")
        check('true peak <= -1 dBTP', float(L['input_tp']) <= -0.9, f"{L['input_tp']} dBTP")
    else:
        check('loudness measured', False, 'no loudnorm output')

    bd = sh('ffmpeg', '-hide_banner', '-i', mp4, '-vf', 'blackdetect=d=0.1:pix_th=0.08', '-an', '-f', 'null', '-').stderr
    blacks = re.findall(r'black_start:([\d.]+)', bd)
    check('no black frames', not blacks, ', '.join(blacks[:5]))
    hold = info['rounds'][-1]['end'] - 4.5
    fz = sh('ffmpeg', '-hide_banner', '-i', mp4, '-vf', 'freezedetect=n=0.0005:d=2.5', '-an', '-f', 'null', '-').stderr
    frozen = [float(x) for x in re.findall(r'freeze_start: ([\d.]+)', fz) if float(x) < hold]
    check('no frozen picture', not frozen, ', '.join(f'{x:.1f}s' for x in frozen[:5]))

    th = os.path.join(d, 'thumb.jpg')
    check('thumbnail < 2 MB', os.path.exists(th) and os.path.getsize(th) < 2e6,
          f'{os.path.getsize(th) // 1024 if os.path.exists(th) else 0} KB')
    check('title 1-100 chars', 0 < len(md['title']) <= 100, md['title'])
    check('description <= 5000 chars', len(md['description']) <= 5000, f"{len(md['description'])} chars")
    check('tags <= 500 chars', len(','.join(md['tags'])) <= 500, f"{len(','.join(md['tags']))} chars")
    check('no < > in title/description', not re.search('[<>]', md['title'] + md['description']), '')

    # contact sheet: 12 frames across the episode, 6 x 2
    sheet = os.path.join(d, 'contact.jpg')
    n = 12
    sh('ffmpeg', '-v', 'error', '-y', '-i', mp4, '-vf', f'fps={n}/{dur:.3f},scale=270:480,tile=6x2', '-frames:v', '1', '-q:v', '4', sheet)
    check('contact sheet', os.path.exists(sheet), '')

    # Gate 1B: Deterministic Pixel Visual QA
    pixel_visual_checks(sheet, th, check)

    # Gate 2: AI Vision QA (runs automatically when GEMINI_API_KEY is present)
    if os.environ.get('GEMINI_API_KEY'):
        vqa_script = os.path.join(os.path.dirname(__file__), 'vision_qa.py')
        r = sh(sys.executable, vqa_script, d)
        vqa_file = os.path.join(d, 'vision_qa.json')
        if os.path.exists(vqa_file):
            vq = json.load(open(vqa_file))
            detail = (f"score={vq.get('overall_score')}/10 recog={vq.get('object_recognizability')}/10 "
                      f"glitch={vq.get('has_render_glitch')} overlap={vq.get('has_text_overlap')}")
            if vq.get('issues'):
                detail += ' | ' + '; '.join(vq['issues'][:2])
            check('AI Vision QA (Gemini)', vq.get('ok', False), detail)
        else:
            check('AI Vision QA (Gemini)', r.returncode == 0, (r.stderr or r.stdout)[:140])

    ok = all(c['ok'] for c in checks)
    json.dump({'ok': ok, 'checks': checks}, open(os.path.join(d, 'qa.json'), 'w'), indent=1, ensure_ascii=False)
    for c in checks:
        print(('PASS ' if c['ok'] else 'FAIL ') + c['check'] + (f'  ({c["detail"]})' if c['detail'] else ''))
    print('QA', 'PASSED' if ok else 'FAILED')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main(sys.argv[1])
