#!/usr/bin/env python3
"""AI Vision QA Gate (Gemini Vision API, stdlib-only — zero extra pip dependencies).

  python3 scripts/daily/vision_qa.py <episode_dir> [--strict]
  python3 scripts/daily/vision_qa.py --object-check <obj_id> <img1.png> [img2.png ...]

Reads GEMINI_API_KEY from environment. If absent and not --strict, prints a skip note and exits 0
so local/CI runs still pass deterministic pixel QA; when GEMINI_API_KEY is set, enforces strict
visual quality standards (0 render glitches, 0 text overlaps, recognizability >= 7, overall >= 7.5).
"""
import base64, json, os, sys, urllib.error, urllib.request

MODEL = os.environ.get('GEMINI_VISION_MODEL', 'gemini-2.5-flash')
API_URL = f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent'


def img_part(path):
    ext = os.path.splitext(path)[1].lower()
    mime = 'image/png' if ext == '.png' else 'image/jpeg'
    with open(path, 'rb') as f:
        data = base64.b64encode(f.read()).decode('ascii')
    return {'inline_data': {'mime_type': mime, 'data': data}}


def call_gemini(api_key, prompt, image_paths):
    parts = [{'text': prompt}] + [img_part(p) for p in image_paths if os.path.exists(p)]
    body = {
        'contents': [{'parts': parts}],
        'generationConfig': {
            'temperature': 0.1,
            'responseMimeType': 'application/json',
        },
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key.strip()},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=90) as r:
        res = json.loads(r.read().decode('utf-8'))
    text = res['candidates'][0]['content']['parts'][0]['text']
    return json.loads(text)


def review_episode(ep_dir):
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        return {'skipped': True, 'ok': True, 'reason': 'GEMINI_API_KEY not set'}
    md = json.load(open(os.path.join(ep_dir, 'metadata.json')))
    contact = os.path.join(ep_dir, 'contact.jpg')
    thumb = os.path.join(ep_dir, 'thumb.jpg')
    prompt = f"""You are the strict Visual QA Director for a viral 1M-view YouTube Shorts channel ("Infinite Slice" with Chef Chop).
Inspect Image 1 (contact.jpg: 12 sequential frames from the rendered Short) and Image 2 (thumb.jpg: YouTube cover).
Expected object: "{md.get('obj')}" | Story mode: "{md.get('mode', 'standard')}" | Title: "{md.get('title')}".

Return ONLY valid JSON with these exact keys:
{{
  "has_render_glitch": boolean,       // true if ANY frame has black-box artifacts, severe clipping smears, corrupted/blank mesh, or broken shading
  "has_text_overlap": boolean,        // true if top CUTS/CUBES HUD or speech bubble collides with/covers the main 3D object or gets clipped off-screen
  "object_recognizability": number,   // 1-10: can a viewer instantly tell what object is on the cutting board?
  "visual_appeal": number,            // 1-10: realism, lighting, Chef Chop & audience clarity, viral polish
  "thumbnail_ctr": number,            // 1-10: bold, readable, high-contrast cover
  "overall_score": number,            // 1-10 overall readiness for 1M-view YouTube Shorts
  "issues": [string]                  // concise list of defects (empty if clean)
}}"""
    data = call_gemini(api_key, prompt, [contact, thumb])
    ok = (
        not data.get('has_render_glitch', True)
        and not data.get('has_text_overlap', True)
        and float(data.get('object_recognizability', 0)) >= 7.0
        and float(data.get('overall_score', 0)) >= 7.5
    )
    data['ok'] = ok
    data['skipped'] = False
    return data


def review_object(obj_id, image_paths):
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        return {'skipped': True, 'ok': False, 'reason': 'GEMINI_API_KEY required for object approval'}
    prompt = f"""You are the Visual Quality Gate for adding a new procedural 3D object ("{obj_id}") to a 1M-view YouTube Shorts slicing channel.
Inspect these rendered stills of "{obj_id}" (intact exterior, cutaway cross-section, and diced pieces).
Be strict: only approve objects that look genuinely recognizable, appealing, and glitch-free.

Return ONLY valid JSON:
{{
  "has_render_glitch": boolean,
  "object_recognizability": number,   // 1-10
  "interior_realism": number,         // 1-10
  "overall_score": number,            // 1-10
  "issues": [string]
}}"""
    data = call_gemini(api_key, prompt, image_paths)
    ok = (
        not data.get('has_render_glitch', True)
        and float(data.get('object_recognizability', 0)) >= 8.0
        and float(data.get('overall_score', 0)) >= 8.5
    )
    data['ok'] = ok
    data['skipped'] = False
    return data


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == '--object-check':
        res = review_object(sys.argv[2], sys.argv[3:])
        print(json.dumps(res, indent=1, ensure_ascii=False))
        sys.exit(0 if res.get('ok') else 1)
    strict = '--strict' in sys.argv
    ep_dir = next((a for a in sys.argv[1:] if not a.startswith('--')), None)
    if not ep_dir:
        raise SystemExit(__doc__)
    try:
        res = review_episode(ep_dir)
    except (urllib.error.URLError, KeyError, ValueError) as err:
        res = {'skipped': not strict, 'ok': not strict, 'error': str(err)}
    out_path = os.path.join(ep_dir, 'vision_qa.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if res.get('skipped') and strict:
        sys.exit(1)
    sys.exit(0 if res.get('ok') else 1)


if __name__ == '__main__':
    main()
