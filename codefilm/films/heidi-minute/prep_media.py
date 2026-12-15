"""media.json + out/raw/<file> -> out/assets/<id>/ (frames for videos, one image for photos) + assets.json (what is available).
Video: 30 fps JPEG frames scaled to 1000 px tall (shown in a 9:16 frame) + a blurred 270x480 background sequence."""
import json, pathlib, subprocess, shutil
HERE = pathlib.Path(__file__).parent; RAW = HERE / 'out' / 'raw'; OUT = HERE / 'out' / 'assets'
M = json.load(open(HERE / 'media.json')); avail = {}
for it in M['items']:
    src = RAW / it['file']
    if not src.exists(): print('missing', it['id']); continue
    d = OUT / it['id']; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    if it['kind'] == 'video':
        cut = ['-ss', str(it['in']), '-t', str(it['dur'])]
        subprocess.run(['ffmpeg', '-v', 'error', *cut, '-i', str(src), '-vf', 'fps=30,scale=-2:1000:flags=lanczos,unsharp=5:5:0.6', '-q:v', '3', str(d / 'f%04d.jpg')], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', *cut, '-i', str(src), '-vf', 'fps=30,scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=12:2,eq=brightness=-0.12', '-q:v', '5', str(d / 'b%04d.jpg')], check=True)
        n = len(list(d.glob('f*.jpg'))); w, h = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(d / 'f0001.jpg')]).decode().strip().split(','))
        avail[it['id']] = {'kind': 'video', 'frames': n, 'w': w, 'h': h, 'focus_x': it.get('focus_x', 0.5)}
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-vf', 'scale=-2:1400:flags=lanczos', '-q:v', '2', str(d / 'p.jpg')], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-vf', 'scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=12:2,eq=brightness=-0.12', '-q:v', '5', str(d / 'b.jpg')], check=True)
        w, h = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(d / 'p.jpg')]).decode().strip().split(','))
        avail[it['id']] = {'kind': 'photo', 'w': w, 'h': h}
    print('ok', it['id'], avail[it['id']])
json.dump(avail, open(HERE / 'out' / 'assets.json', 'w'), indent=1)
lines = ['Footage and photos (Wikimedia Commons):'] + [f"- {it['author']}, {it['licence']}: {it['source']}" for it in M['items'] if it['id'] in avail]
(HERE / 'credits.txt').write_text('\n'.join(lines) + '\n'); print('\n'.join(lines))
