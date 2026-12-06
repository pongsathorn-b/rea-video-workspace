#!/usr/bin/env python3
"""Autonomous Object Builder: proposes and validates a brand-new procedural 3D object for infinite-slice
using viewer requests (daily/requests.json) + top-performing tags (daily/weights.json) + Gemini API.

Pipeline (safe by design — NEVER corrupts objects.js):
  1. Calls Gemini API to generate SDF + GLSL (skinColor & fleshColor) + catalogue metadata JSON.
  2. Injects into codefilm/objects/objects.js and tests syntax (`node --check`) + solid volume (zero NaNs).
  3. Renders 3 verification stills (intact, cutaway xsec=0.5, diced round-1) via headless Chromium.
  4. Runs Gemini Vision QA (`vision_qa.py --object-check`): must score >= 8.5/10 and recognizability >= 8/10.
  5. If ANY check fails, reverts objects.js & catalogue.json cleanly and exits non-zero.

  python3 scripts/daily/propose_object.py [--idea "pineapple"]
"""
import argparse, json, os, re, subprocess, sys, urllib.request
from common import ROOT, DAILY, CATALOGUE, WEIGHTS, load, save

MODEL = os.environ.get('GEMINI_CODE_MODEL', 'gemini-2.5-pro')
API_URL = f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent'
OBJECTS_JS = os.path.join(ROOT, 'codefilm', 'objects', 'objects.js')
REQUESTS = os.path.join(DAILY, 'requests.json')


def call_gemini(api_key, prompt):
    body = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'temperature': 0.35, 'responseMimeType': 'application/json'},
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key.strip()},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.loads(r.read().decode('utf-8'))
    return json.loads(res['candidates'][0]['content']['parts'][0]['text'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--idea', default='', help='Optional explicit object idea (otherwise picked from viewer requests / weights)')
    a = ap.parse_args()

    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        print('propose_object: GEMINI_API_KEY not set; skipping autonomous object creation.')
        return 0

    cat = load(CATALOGUE)
    existing = [o['id'] for o in cat['objects']]
    reqs = load(REQUESTS, {'unbuilt': []})
    weights = load(WEIGHTS, {})
    unbuilt = [u['text'] for u in reqs.get('unbuilt', [])[:10]]
    top_tags = sorted((weights.get('tags') or {}).items(), key=lambda kv: -kv[1])[:8]

    prompt = f"""You are a senior 3D graphics engineer & viral YouTube Shorts creator for "Infinite Slice" (Three.js MarchingCubes SDF + GLSL shaders).
Design ONE brand-new, ultra-recognizable, viral 1M-view object that is NOT in this existing list:
{json.dumps(existing)}

Viewer suggestions waiting to be built: {json.dumps(unbuilt)}
Top-performing tags so far: {json.dumps(top_tags)}
Explicit request (if non-empty, build this): {json.dumps(a.idea)}

Return ONLY valid JSON with these exact keys:
{{
  "id": "lowercase_snake_id",
  "name": "Display Name",
  "category": "space" | "food" | "materials" | "gems",
  "emoji": "single emoji",
  "sound": "crisp" | "juicy" | "soft" | "fluffy" | "wax" | "wood" | "stone" | "jelly" | "snap" | "glass" | "rocky_planet" | "gas_giant" | "ice_giant",
  "tags": ["3-5 lowercase tags", "viral"],
  "cake_eligible": true | false,
  "unbreakable": true | false,
  "scale_fact": "short punchy <=54 char on-screen fact",
  "fact": "verified 1-sentence description fact",
  "bounds": [[-x, -y, -z], [x, y, z]],
  "look": {{"roughness": 0.5, "clearcoat": 0.1}},
  "bump": 0.25,
  "sdf_body": "JS expression or function body returning signed distance (negative inside), using helpers: sd.sphere, sd.ellipsoid, sd.roundBox, sd.cylY, sd.cylX, sd.hexagon, noise3, abs, hypot, max, min, sqrt, floor, round, cos, sin, atan2, clamp. Must sit solidly inside bounds.",
  "glsl": "GLSL code defining vec3 skinColor(vec3 p) and vec3 fleshColor(vec3 p) in sRGB (0..1) using hash13, vnoise, fbm. Make the inside cutaway visually surprising and unmistakable!"
}}"""

    spec = call_gemini(api_key, prompt)
    oid = re.sub(r'[^a-z0-9_]', '', spec['id'].lower())
    if not oid or oid in existing:
        raise SystemExit(f'Invalid or duplicate object id: {oid}')
    print(f'Proposed new viral object: {oid} ({spec["name"]}, {spec["category"]})')

    orig_js = open(OBJECTS_JS, encoding='utf-8').read()
    orig_cat = open(CATALOGUE, encoding='utf-8').read()

    sdf_body = spec['sdf_body'].strip()
    sdf_fn = f'sdf(x, y, z) {{ {sdf_body} }}' if 'return ' in sdf_body else f'sdf: (x, y, z) => ({sdf_body})'
    js_entry = (
        f"  {oid}: {{\n"
        f"    sound: {json.dumps(spec['sound'])}, name: {json.dumps(spec['name'])}, "
        f"bounds: {json.dumps(spec['bounds'])},\n"
        f"    {sdf_fn},\n"
        f"    look: {json.dumps(spec.get('look', {'roughness': 0.5}))}, bump: {float(spec.get('bump', 0.25))},\n"
        f"    glsl: `{spec['glsl'].replace('`', '')}`,\n"
        f"  }},\n"
    )
    anchor = "};\nOBJECTS.planet = OBJECTS.earth;"
    if anchor not in orig_js:
        raise SystemExit('Could not find insertion anchor in objects.js')

    try:
        open(OBJECTS_JS, 'w', encoding='utf-8').write(orig_js.replace(anchor, js_entry + anchor, 1))
        # 1. JS syntax & solid SDF check
        subprocess.run(['node', '--check', OBJECTS_JS], check=True)
        chk = subprocess.run([
            'node', '--input-type=module', '-e',
            f"""import {{ OBJECTS }} from '{OBJECTS_JS}';
const o = OBJECTS['{oid}']; const [b0, b1] = o.bounds; let inside = 0, nans = 0;
for (let i = 0; i < 3000; i++) {{
  const d = o.sdf(b0[0]+Math.random()*(b1[0]-b0[0]), b0[1]+Math.random()*(b1[1]-b0[1]), b0[2]+Math.random()*(b1[2]-b0[2]));
  if (Number.isNaN(d)) nans++; if (d < 0) inside++;
}}
console.log('SDF volume:', inside, '/3000 nans:', nans);
if (nans > 0 || inside < 200 || inside > 2800) process.exit(1);"""
        ], check=True)

        # 2. Render 3 verification stills (intact, cutaway, diced)
        codefilm = os.path.join(ROOT, 'codefilm')
        out_dir = os.path.join(codefilm, 'films', 'infinite-slice', 'out')
        subprocess.run(['node', 'engine/render.mjs', 'films/infinite-slice',
                        '--query', f'obj={oid}&preset=test&seed=1&clean=1', '--prefix', f'cand_{oid}', '--stills', '0.2,7.2'], cwd=codefilm, check=True)
        subprocess.run(['node', 'engine/render.mjs', 'films/infinite-slice',
                        '--query', f'obj={oid}&preset=test&seed=1&clean=1&xsec=0.5', '--prefix', f'cand_{oid}_xsec', '--still', '0.1'], cwd=codefilm, check=True)

        imgs = [
            os.path.join(out_dir, f'cand_{oid}_0.20.png'),
            os.path.join(out_dir, f'cand_{oid}_xsec_0.10.png'),
            os.path.join(out_dir, f'cand_{oid}_7.20.png'),
        ]

        # 3. Strict Gemini Vision QA (>= 8.5/10, recognizability >= 8/10, 0 glitches)
        vqa = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'daily', 'vision_qa.py'), '--object-check', oid, *imgs], check=False)
        if vqa.returncode != 0:
            raise RuntimeError('Candidate object failed Gemini Vision QA (must score >= 8.5/10)')

        # 4. Append to daily/catalogue.json
        entry = {
            'id': oid, 'category': spec['category'], 'emoji': spec['emoji'],
            'tags': spec['tags'], 'approved': True,
            'scale_fact': spec['scale_fact'], 'fact': spec['fact'],
        }
        if spec.get('cake_eligible'):
            entry['cake_eligible'] = True
        if spec.get('unbreakable'):
            entry['unbreakable'] = True
        cat['objects'].append(entry)
        save(CATALOGUE, cat)
        print(f'APPROVED & ADDED new object "{oid}" to objects.js and daily/catalogue.json!')
    except Exception as err:
        print(f'REJECTED candidate "{oid}": {err} — reverting files cleanly.')
        open(OBJECTS_JS, 'w', encoding='utf-8').write(orig_js)
        open(CATALOGUE, 'w', encoding='utf-8').write(orig_cat)
        sys.exit(1)


if __name__ == '__main__':
    main()
