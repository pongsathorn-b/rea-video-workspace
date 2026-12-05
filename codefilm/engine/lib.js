// codefilm helper library (browser global `CF`).
// Everything is a pure function of time: a frame is drawn from scratch for every t, so any frame
// can be rendered in any order by any worker, and the same t always gives the same pixels.
(function () {
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, k) => a + (b - a) * k;
  // progress of t through [a, b], 0..1
  const prog = (t, a, b) => clamp((t - a) / (b - a));

  const ease = {
    linear: (k) => k,
    inSine: (k) => 1 - Math.cos((k * Math.PI) / 2),
    outSine: (k) => Math.sin((k * Math.PI) / 2),
    inOutSine: (k) => -(Math.cos(Math.PI * k) - 1) / 2,
    inQuad: (k) => k * k,
    outQuad: (k) => 1 - (1 - k) * (1 - k),
    inCubic: (k) => k * k * k,
    outCubic: (k) => 1 - Math.pow(1 - k, 3),
    inOutCubic: (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2),
    outQuint: (k) => 1 - Math.pow(1 - k, 5),
    inOutQuint: (k) => (k < 0.5 ? 16 * k ** 5 : 1 - Math.pow(-2 * k + 2, 5) / 2),
    outBack: (k) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); },
    outElastic: (k) => (k === 0 || k === 1 ? k : Math.pow(2, -10 * k) * Math.sin((k * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1),
  };

  // Keyframes: [[t, value], ...] with an easing per segment (string name or fn, default inOutCubic).
  // value may be a number or an array of numbers.
  function key(t, frames, e = 'inOutCubic') {
    if (t <= frames[0][0]) return frames[0][1];
    for (let i = 0; i < frames.length - 1; i++) {
      const [ta, va, ea] = frames[i];
      const [tb, vb] = frames[i + 1];
      if (t <= tb) {
        const fn = typeof (ea || e) === 'function' ? (ea || e) : ease[ea || e];
        const k = fn(prog(t, ta, tb));
        return Array.isArray(va) ? va.map((x, j) => lerp(x, vb[j], k)) : lerp(va, vb, k);
      }
    }
    return frames[frames.length - 1][1];
  }

  // Seeded RNG (mulberry32) so random scenery is identical in every frame and every worker.
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  // Smooth 1-D value noise in [-1, 1].
  function noise1(x, seed = 0) {
    const h = (i) => { const r = rng((i * 374761393 + seed * 668265263) >>> 0); r(); return r() * 2 - 1; };
    const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
    return lerp(h(i), h(i + 1), u);
  }

  // Colours
  function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  function rgb2hex([r, g, b]) { return '#' + [r, g, b].map((v) => Math.round(clamp(v, 0, 255)).toString(16).padStart(2, '0')).join(''); }
  const mix = (a, b, k) => rgb2hex(hex2rgb(a).map((v, i) => lerp(v, hex2rgb(b)[i], clamp(k))));

  // SVG string helpers
  const attrs = (o) => Object.entries(o).filter(([, v]) => v !== undefined && v !== null && v !== false)
    .map(([k, v]) => `${k.replace(/[A-Z]/g, (m) => '-' + m.toLowerCase())}="${typeof v === 'number' ? +v.toFixed(2) : v}"`).join(' ');
  const el = (tag, o = {}, inner) => (inner === undefined ? `<${tag} ${attrs(o)}/>` : `<${tag} ${attrs(o)}>${inner}</${tag}>`);
  const g = (o, ...kids) => el('g', o, kids.flat().join(''));
  const path = (d, o = {}) => el('path', { d, ...o });
  const rect = (x, y, w, h, o = {}) => el('rect', { x, y, width: w, height: h, ...o });
  const circle = (cx, cy, r, o = {}) => el('circle', { cx, cy, r, ...o });
  const ellipse = (cx, cy, rx, ry, o = {}) => el('ellipse', { cx, cy, rx, ry, ...o });
  const line = (x1, y1, x2, y2, o = {}) => el('line', { x1, y1, x2, y2, ...o });
  const poly = (pts, o = {}) => el('polygon', { points: pts.map((p) => p.map((v) => +v.toFixed(2)).join(',')).join(' '), ...o });
  const T = (x = 0, y = 0, s = 1, r = 0) => `translate(${+x.toFixed(2)} ${+y.toFixed(2)})` + (r ? ` rotate(${+r.toFixed(3)})` : '') + (s !== 1 ? ` scale(${+s.toFixed(4)})` : '');
  const fmt = (v) => +v.toFixed(2);

  // Rain streaks over a w×h box. intensity 0..1 scales how many drops are visible; wind tilts them.
  function rain(t, { w = 1920, h = 1080, n = 420, seed = 7, speed = 1900, len = 46, wind = 0.18, intensity = 1,
    color = '#dfe8ee', opacity = 0.55, width = 1.6, depth = [0.45, 1] } = {}) {
    const r = rng(seed);
    let d = '';
    let d2 = '';
    const count = Math.floor(n * clamp(intensity, 0, 1.5));
    for (let i = 0; i < n; i++) {
      const x0 = r() * (w + 400) - 200, ph = r(), z = lerp(depth[0], depth[1], r()), keep = r();
      if (i >= count) continue;
      const sp = speed * z;
      const y = ((ph * (h + 200) + t * sp) % (h + 200)) - 100;
      const x = x0 + y * wind;
      const L = len * z;
      const seg = `M${fmt(x)} ${fmt(y)}l${fmt(L * wind)} ${fmt(L)}`;
      if (z > 0.8 || keep > 0.97) d += seg; else d2 += seg;
    }
    return path(d2, { stroke: color, strokeWidth: width * 0.75, strokeOpacity: opacity * 0.6, strokeLinecap: 'round', fill: 'none' }) +
      path(d, { stroke: color, strokeWidth: width, strokeOpacity: opacity, strokeLinecap: 'round', fill: 'none' });
  }

  // Expanding ripples on a puddle (ellipses in perspective). area = [x, y, w, h]
  function ripples(t, area, { n = 14, seed = 3, rate = 1, color = '#e9f1f5', maxR = 26, intensity = 1 } = {}) {
    const r = rng(seed);
    let out = '';
    const [ax, ay, aw, ah] = area;
    for (let i = 0; i < n; i++) {
      const x = ax + r() * aw, y = ay + r() * ah, per = 0.7 + r() * 0.9, off = r() * per, alive = r();
      if (alive > intensity) continue;
      const k = (((t * rate + off) % per) / per);
      const R = maxR * (0.3 + 0.7 * ease.outCubic(k)) * (0.6 + 0.4 * (y - ay) / Math.max(1, ah));
      out += ellipse(x, y, R, R * 0.32, { fill: 'none', stroke: color, strokeWidth: 1.6, strokeOpacity: (1 - k) * 0.7 });
    }
    return out;
  }

  // Steam rising from (x, y): soft puffs that grow, drift and fade. The whole group is blurred once.
  function steam(t, x, y, { n = 4, h = 160, seed = 11, color = '#ffffff', opacity = 0.5, spread = 40, width = 14 } = {}) {
    const r = rng(seed);
    let out = '';
    const m = n * 3;
    for (let i = 0; i < m; i++) {
      const per = 1.8 + r() * 1.4, off = r() * per, dx = (r() - 0.5) * spread, sw = 0.8 + r() * 1.6;
      const k = ((t + off) % per) / per;
      const yy = y - k * h;
      const xx = x + dx * (0.5 + k) + Math.sin((t + off) * sw + i) * 18 * k;
      const a = opacity * Math.sin(Math.PI * k) * 0.55;
      out += ellipse(xx, yy, width * (0.6 + k * 1.6), width * (0.9 + k * 2.2), { fill: color, opacity: a });
    }
    return g({ filter: 'url(#steamBlur)' }, out);
  }

  window.CF = { clamp, lerp, prog, ease, key, rng, noise1, mix, hex2rgb, rgb2hex, el, g, path, rect, circle, ellipse, line, poly, T, fmt, rain, ripples, steam };
})();
