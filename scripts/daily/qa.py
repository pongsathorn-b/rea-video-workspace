#!/usr/bin/env python3
"""Quality gates for one rendered episode. Exit code 1 if any check fails; writes qa.json and contact.jpg.

  python3 scripts/daily/qa.py <episode dir>      (expects episode.mp4, info.json, metadata.json, thumb.jpg)

Checks: duration and frame count match the film, 1080x1920 H.264 + AAC stereo 48 kHz, loudness -14 LUFS +-1.5
and true peak <= -1 dBTP, no black frames, no frozen picture (outside the final hold), thumbnail size, metadata limits.
The contact sheet (12 frames) is what a person looks at before approving.
"""
import json, os, re, subprocess, sys

def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main(d):
    mp4, info, md = os.path.join(d, 'episode.mp4'), json.load(open(os.path.join(d, 'info.json'))), json.load(open(os.path.join(d, 'metadata.json')))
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
    check('video 1080x1920 h264', v.get('codec_name') == 'h264' and v.get('width') == 1080 and v.get('height') == 1920, f"{v.get('codec_name')} {v.get('width')}x{v.get('height')}")
    check('frame count', abs(int(v.get('nb_read_frames', 0)) - want_frames) <= 1, f"{v.get('nb_read_frames')} / {want_frames}")
    check('duration', abs(dur - info['duration']) < 0.15, f'{dur:.2f}s / {info["duration"]:.2f}s')
    check('duration fits Shorts (<= 180 s)', dur <= 180, f'{dur:.1f}s')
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
    hold = info['rounds'][-1]['end'] - 4.5          # the last seconds are a calm hold on the heap: allowed to be still
    fz = sh('ffmpeg', '-hide_banner', '-i', mp4, '-vf', 'freezedetect=n=0.0005:d=2.5', '-an', '-f', 'null', '-').stderr
    frozen = [float(x) for x in re.findall(r'freeze_start: ([\d.]+)', fz) if float(x) < hold]
    check('no frozen picture', not frozen, ', '.join(f'{x:.1f}s' for x in frozen[:5]))

    th = os.path.join(d, 'thumb.jpg')
    check('thumbnail < 2 MB', os.path.exists(th) and os.path.getsize(th) < 2e6, f'{os.path.getsize(th) // 1024 if os.path.exists(th) else 0} KB')
    check('title 1-100 chars', 0 < len(md['title']) <= 100, md['title'])
    check('description <= 5000 chars', len(md['description']) <= 5000, f"{len(md['description'])} chars")
    check('tags <= 500 chars', len(','.join(md['tags'])) <= 500, f"{len(','.join(md['tags']))} chars")
    check('no < > in title/description', not re.search('[<>]', md['title'] + md['description']), '')

    # contact sheet: 12 frames across the episode, 4 x 3
    sheet = os.path.join(d, 'contact.jpg')
    n = 12
    sh('ffmpeg', '-v', 'error', '-y', '-i', mp4, '-vf', f'fps={n}/{dur:.3f},scale=270:480,tile=6x2', '-frames:v', '1', '-q:v', '4', sheet)
    check('contact sheet', os.path.exists(sheet), '')

    ok = all(c['ok'] for c in checks)
    json.dump({'ok': ok, 'checks': checks}, open(os.path.join(d, 'qa.json'), 'w'), indent=1, ensure_ascii=False)
    for c in checks:
        print(('PASS ' if c['ok'] else 'FAIL ') + c['check'] + (f'  ({c["detail"]})' if c['detail'] else ''))
    print('QA', 'PASSED' if ok else 'FAILED')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main(sys.argv[1])
