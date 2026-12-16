"""Checks a finished episode before upload. Usage: python3 tools/qa.py <ep>   (exit 1 on a hard failure)
Hard: video 1080x1920 30 fps with audio, 15-59 s, a headline (<= 42 chars) on screen from frame 0, loudness -16..-12 LUFS, first word < 0.5 s, sources.md with >= 2 links,
meta.json title <= 100 chars, credits in the description when free media was used, no shot longer than 6 s,
every real photo/clip passes tools/media_fit.py and has an ok in media_review.json.
Soft (warnings): 25-45 s sweet spot, caption chunk <= 16 chars, shots <= 4 s.  Also writes out/qa_sheet.jpg (safe-zone overlay)."""
import json, re, subprocess, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent; EP = HERE / 'episodes' / sys.argv[1]; ROOT = HERE.parents[2]
TL = json.load(open(EP / 'timeline.json')); vid = EP / 'out' / 'episode.mp4'
bad, warn = [], []
def chk(ok, msg, hard=True): (None if ok else (bad if hard else warn).append(msg))
chk(vid.exists(), 'no out/episode.mp4')
if vid.exists():
    pr = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(vid)]))
    vs = [s for s in pr['streams'] if s['codec_type'] == 'video'][0]; aus = [s for s in pr['streams'] if s['codec_type'] == 'audio']
    dur = float(pr['format']['duration'])
    chk((vs['width'], vs['height']) == (1080, 1920), f"size {vs['width']}x{vs['height']}")
    chk(vs['r_frame_rate'] in ('30/1',), f"fps {vs['r_frame_rate']}"); chk(bool(aus), 'no audio stream')
    chk(15 <= dur <= 59, f'duration {dur:.1f}s outside 15-59'); chk(25 <= dur <= 45, f'duration {dur:.1f}s outside the 25-45 s sweet spot', False)
    lo = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(vid), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', lo); lufs = float(m[-1]) if m else 0
    chk(-16 <= lufs <= -12, f'loudness {lufs} LUFS outside -16..-12')
    print(f'video {dur:.2f}s {vs["width"]}x{vs["height"]} {lufs} LUFS')
chk(TL['captions'][0]['start'] < 0.5, f"first word at {TL['captions'][0]['start']}s (hook must start at once)")
# sound-off test: frame 0 must already say what is strange (headline shown from frame 0 to the end of the hook line)
hl = TL.get('headline', ''); chk(bool(hl), 'no "headline" in script.json (the oddity in a few words, on screen from frame 0)')
chk(len(hl) <= 42, f'headline too long ({len(hl)} chars, max 42): {hl}')
for c in TL['captions']: chk(len(c['text']) <= 16, f"long caption: {c['text']}", False)
for s in TL['shots']:
    d = s['end'] - s['start']; chk(d <= 6, f"shot {s['line']}/{s['scene']['type']} is {d:.1f}s (> 6 s)"); chk(d <= 4.2, f"shot {s['line']}/{s['scene']['type']} is {d:.1f}s (> 4.2 s)", False)
src = (EP / 'sources.md').read_text() if (EP / 'sources.md').exists() else ''
chk(len(set(re.findall(r'https?://\S+', src))) >= 2, 'sources.md needs >= 2 source links (fact check)')
meta = json.load(open(EP / 'meta.json')) if (EP / 'meta.json').exists() else {}
chk(bool(meta), 'no meta.json')
if meta:
    chk(0 < len(meta.get('title', '')) <= 100, 'title missing or > 100 chars'); chk(len(meta.get('title', '')) <= 70, 'title > 70 chars (gets cut in the feed)', False)
    cr = (EP / 'credits.txt').read_text().strip() if (EP / 'credits.txt').exists() else ''
    for l in cr.splitlines()[1:]: chk(l.split(': ')[-1] in meta.get('description', ''), f'credit missing from description: {l}')
    chk('#shorts' in meta.get('description', '').lower() or '#shorts' in meta.get('title', '').lower(), 'no #shorts tag', False)
# real photos/clips must fit the narration (tools/media_fit.py: automatic checks + Claude's reviewed media_review.json)
sys.path.insert(0, str(HERE / 'tools')); import media_fit
for b in media_fit.review_state(sys.argv[1]): chk(False, 'media fit: ' + b)
# contact sheet: one frame per shot, with the Shorts UI overlay
if vid.exists():
    ts = [0.0] + [round((s['start'] + s['end']) / 2, 2) for s in TL['shots']][:10]; fr = []   # frame 0 first (sound-off test)
    for i, t in enumerate(ts):
        p = EP / 'out' / f'qa_{i:02d}.png'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', str(vid), '-frames:v', '1', str(p)], check=True); fr.append(str(p))
    subprocess.run([sys.executable, str(ROOT / 'scripts/shorts/safe_zone.py'), str(EP / 'out' / 'qa_sheet.jpg'), *fr], check=True)
for w in warn: print('WARN', w)
for b in bad: print('FAIL', b)
print('QA', 'PASS' if not bad else 'FAIL'); sys.exit(1 if bad else 0)
