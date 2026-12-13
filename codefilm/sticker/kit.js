// sticker kit: LINE-sticker style "hand drawn" line art made only from code (browser global `SK`).
// Every function is pure (seeded), returns SVG strings. No image generation, no assets.
//
//  - ink(poly, opts)   a hand-drawn stroke: a ribbon with pressure (wide in the middle, tapered ends), wobble and an overshoot on closed shapes
//  - body(pts, opts)   a filled shape whose fill is slightly out of register with its outline (the "marker + colour layer" look)
//  - soft(...)         watercolour-ish patches (grey ears, blush, clouds): a blurred shape with a firmer core
//  - flower / heart / sparkle / cloud / star / text helpers
// Three "pens" reproduce the three looks of the reference sheet: PEN.brown (thin warm grey-brown, soft grey patches),
// PEN.black (thin even black, pastel flowers), PEN.grey (thick grey, open limb strokes).
(function () {
  const TAU = Math.PI * 2;
  const f1 = (x) => (Math.round(x * 10) / 10).toString();

  // ---------- random + noise ----------
  function rng(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function hash(i, seed) { const r = rng((Math.imul(i, 374761393) + Math.imul(seed, 668265263)) >>> 0); r(); return r() * 2 - 1; }
  function noise(x, seed = 0) { // smooth value noise in [-1,1]
    const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
    return hash(i, seed) * (1 - u) + hash(i + 1, seed) * u;
  }

  // ---------- pens ----------
  const PEN = {
    // row 1: thin warm grey-brown, slow pressure change, soft grey patches
    brown: { color: '#6d625e', w: 2.9, press: 0.22, wob: 1.1, taper: 0.9, fill: '#fffefd', shade: '#f6f5f5', patch: '#bdbdbd', text: '#6a5750' },
    // row 2: thin and even black
    black: { color: '#262626', w: 2.8, press: 0.08, wob: 0.8, taper: 0.5, fill: '#fffefe', shade: '#f6f6f8', patch: '#d3d3d6', text: '#3b2f2b' },
    // row 3: thick soft grey
    grey:  { color: '#a3a3a3', w: 6.2, press: 0.18, wob: 1.2, taper: 0.7, fill: '#fffefe', shade: '#f3f3f3', patch: '#e4e4e4', text: '#4a2d2b' },
  };
  const PAL = {
    blush: '#f6c4cc', blushDeep: '#f0aab6', blue: '#a9b4ec', blueDeep: '#7f89d6', pink: '#f4a8c6', pinkDeep: '#e5779f',
    yellow: '#fbdc68', cloud: '#cfe7f7', mint: '#b8e2dc', mintDeep: '#7dbfb5', red: '#ee6f6f', cream: '#f6e6b4', leaf: '#cfe8cc', leafDeep: '#7fb88a',
    peach: '#f9d6bd', pinkBg: '#fbd5de',
  };

  // ---------- geometry ----------
  // Catmull-Rom through points (closed or open) -> dense polyline
  function spline(pts, closed = false, step = 2.2) {
    const n = pts.length, out = [];
    const P = (i) => (closed ? pts[((i % n) + n) % n] : pts[Math.max(0, Math.min(n - 1, i))]);
    const segs = closed ? n : n - 1;
    for (let i = 0; i < segs; i++) {
      const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2);
      const len = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
      const m = Math.max(3, Math.ceil(len / step));
      for (let k = 0; k < m; k++) {
        const t = k / m, t2 = t * t, t3 = t2 * t;
        out.push([
          0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
          0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
        ]);
      }
    }
    if (!closed) out.push(pts[n - 1].slice());
    return out;
  }
  function lengths(poly) { const L = [0]; for (let i = 1; i < poly.length; i++) L.push(L[i - 1] + Math.hypot(poly[i][0] - poly[i - 1][0], poly[i][1] - poly[i - 1][1])); return L; }
  function pathOf(poly, close = true) { return 'M' + poly.map((p) => f1(p[0]) + ' ' + f1(p[1])).join('L') + (close ? 'Z' : ''); }
  function xform(poly, dx, dy, sx = 1, sy = 1, cx = 0, cy = 0) { return poly.map((p) => [cx + (p[0] - cx) * sx + dx, cy + (p[1] - cy) * sy + dy]); }

  // ellipse / superellipse "mochi" outline points (n = squareness, 2 = ellipse)
  function mochiPts(cx, cy, rx, ry, o = {}) {
    const n = o.n || 2.5, N = o.N || 14, sq = o.bottom || 0, tilt = o.tilt || 0, r = rng(o.seed || 1);
    const pts = [];
    for (let i = 0; i < N; i++) {
      const a = (i / N) * TAU - Math.PI / 2, c = Math.cos(a), s = Math.sin(a);
      let x = rx * Math.sign(c) * Math.pow(Math.abs(c), 2 / n), y = ry * Math.sign(s) * Math.pow(Math.abs(s), 2 / n);
      if (y > 0) x *= 1 + sq * (y / ry);            // wider at the bottom
      const j = 1 + (r() - 0.5) * (o.jit == null ? 0.03 : o.jit);
      x *= j; y *= j;
      const ct = Math.cos(tilt), st = Math.sin(tilt);
      pts.push([cx + x * ct - y * st, cy + x * st + y * ct]);
    }
    return pts;
  }

  // ---------- the hand-drawn stroke ----------
  // Turns a polyline into a filled ribbon path. opts: pen, w (scale of pen.w), seed, closed, over (overshoot fraction), cap, from/to (draw only part), taper
  function inkPath(poly, o = {}) {
    const pen = o.pen || PEN.brown, seed = (o.seed || 1) + SK.boil * 101;
    const closed = !!o.closed;
    let P = poly;
    if (closed) {
      // start somewhere, go around, overshoot past the start like a hand does
      const n = P.length, s0 = Math.floor((o.start == null ? (hash(seed, 7) * 0.5 + 0.5) : o.start) * n) % n;
      P = P.slice(s0).concat(P.slice(0, s0));
      const over = Math.floor(n * (o.over == null ? 0.035 : o.over));
      P = P.concat(P.slice(0, over + 1));
    }
    const L = lengths(P), total = L[L.length - 1] || 1;
    const base = (o.w == null ? 1 : o.w) * pen.w;
    const wob = (o.wob == null ? 1 : o.wob) * pen.wob;
    const L1 = [], R1 = [];
    const taperLen = Math.min(total * 0.4, base * 5 * (pen.taper || 0.7) + 6);
    for (let i = 0; i < P.length; i++) {
      const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)];
      let tx = b[0] - a[0], ty = b[1] - a[1]; const tl = Math.hypot(tx, ty) || 1; tx /= tl; ty /= tl;
      const nx = -ty, ny = tx, d = L[i];
      // wobble: low frequency drift + a little fast tremor
      const off = noise(d / 38, seed) * wob + noise(d / 9, seed + 11) * wob * 0.25;
      // pressure: slow variation + taper in/out (open strokes taper both ends; closed overlap tapers the end only)
      let k = 1 + noise(d / 55, seed + 5) * pen.press;
      if (!o.blunt) {
        const t0 = Math.min(1, d / taperLen), t1 = Math.min(1, (total - d) / taperLen);
        const e = (x) => 0.35 + 0.65 * Math.sin((x * Math.PI) / 2);
        k *= closed ? e(t1) * (0.7 + 0.3 * Math.min(1, d / (taperLen * 0.6))) : e(t0) * e(t1);
      }
      const hw = (base * k) / 2;
      const cx = P[i][0] + nx * off, cy = P[i][1] + ny * off;
      L1.push([cx + nx * hw, cy + ny * hw]); R1.push([cx - nx * hw, cy - ny * hw]);
    }
    // round caps
    const cap = (c, tdir, hw) => { // semicircle from L side to R side, bulging along tdir
      const pts = []; const ang0 = Math.atan2(tdir[1], tdir[0]);
      for (let k = 1; k < 6; k++) { const a = ang0 - Math.PI / 2 + (k / 6) * Math.PI; pts.push([c[0] + Math.cos(a) * hw, c[1] + Math.sin(a) * hw]); }
      return pts;
    };
    const e = P.length - 1;
    const dEnd = [P[e][0] - P[e - 1][0], P[e][1] - P[e - 1][1]], dStart = [P[0][0] - P[1][0], P[0][1] - P[1][1]];
    const hwEnd = Math.hypot(L1[e][0] - R1[e][0], L1[e][1] - R1[e][1]) / 2, hwStart = Math.hypot(L1[0][0] - R1[0][0], L1[0][1] - R1[0][1]) / 2;
    const ring = L1.concat(cap([(L1[e][0] + R1[e][0]) / 2, (L1[e][1] + R1[e][1]) / 2], dEnd, hwEnd).reverse().reverse(), R1.slice().reverse(),
      cap([(L1[0][0] + R1[0][0]) / 2, (L1[0][1] + R1[0][1]) / 2], dStart, hwStart));
    return pathOf(ring, true);
  }
  function ink(poly, o = {}) {
    const pen = o.pen || PEN.brown;
    return `<path d="${inkPath(poly, o)}" fill="${o.color || pen.color}" ${o.op ? `opacity="${o.op}"` : ''}/>`;
  }
  // a line through control points (open stroke)
  function line(pts, o = {}) { return ink(spline(pts, false, 2), o); }

  // filled shape + its outline. The fill is deliberately a bit out of register (dx,dy,scale), like a separate colour layer.
  function body(pts, o = {}) {
    const pen = o.pen || PEN.brown, seed = o.seed || 1;
    const poly = spline(pts, true, 2.2);
    const r = rng(seed * 31 + 7);
    const dx = (r() - 0.5) * (o.reg == null ? 2.2 : o.reg), dy = (r() - 0.5) * (o.reg == null ? 2.2 : o.reg);
    let cx = 0, cy = 0; for (const p of poly) { cx += p[0]; cy += p[1]; } cx /= poly.length; cy /= poly.length;
    const fillPoly = xform(poly, dx, dy, 0.985, 0.985, cx, cy);
    let s = '';
    if (o.fill !== null) s += `<path d="${pathOf(fillPoly)}" fill="${o.fill || pen.fill}"/>`;
    if (o.inner) s += o.inner(poly, { cx, cy }); // things clipped to the shape (shading)
    if (o.outline !== false) s += ink(poly, { pen, seed, closed: true, w: o.w, wob: o.wob, over: o.over, start: o.start });
    return s;
  }

  // ---------- soft colour patches (grey ear, blush, cloud) ----------
  let uid = 0;
  function soft(pts, color, o = {}) { // closed spline shape, blurred edge + firmer core
    const id = 'sb' + (uid++), poly = spline(pts, true, 3), blur = o.blur == null ? 2.5 : o.blur;
    return `<defs><filter id="${id}" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="${blur}"/></filter></defs>` +
      `<path d="${pathOf(poly)}" fill="${color}" opacity="${o.op == null ? 1 : o.op}" filter="url(#${id})"/>` +
      (o.core === false ? '' : `<path d="${pathOf(xform(poly, 0, 0, 0.8, 0.8, ...centroid(poly)))}" fill="${color}" opacity="${(o.op == null ? 1 : o.op) * 0.7}" filter="url(#${id})"/>`);
  }
  function centroid(poly) { let x = 0, y = 0; for (const p of poly) { x += p[0]; y += p[1]; } return [x / poly.length, y / poly.length]; }
  const ell = (cx, cy, rx, ry, n = 10, seed = 3, jit = 0.04) => mochiPts(cx, cy, rx, ry, { n: 2, N: n, seed, jit });

  // blush: a pink disc, soft edge, optional little tick marks (the "///" in the reference)
  function blush(cx, cy, rx, ry, o = {}) {
    const col = o.color || PAL.blush;
    let s = soft(ell(cx, cy, rx, ry, 9, o.seed || 4), col, { blur: o.blur == null ? 1.6 : o.blur, op: o.op == null ? 0.95 : o.op });
    if (o.ticks) {
      const k = o.ticks, dk = o.deep || PAL.blushDeep;
      for (let i = 0; i < k; i++) { const x = cx + (i - (k - 1) / 2) * rx * 0.34; s += `<path d="M${f1(x - 1.2)} ${f1(cy + ry * 0.28)}L${f1(x + 1.2)} ${f1(cy - ry * 0.18)}" stroke="${dk}" stroke-width="${f1(Math.max(1.4, rx * 0.07))}" stroke-linecap="round" fill="none"/>`; }
    }
    return s;
  }

  // ---------- small things ----------
  function heart(cx, cy, s, o = {}) {
    const pen = o.pen || PEN.brown, seed = o.seed || 2;
    const pts = [[0, 0.95], [-0.55, 0.45], [-1, -0.05], [-0.92, -0.62], [-0.45, -0.86], [0, -0.5], [0.45, -0.86], [0.92, -0.62], [1, -0.05], [0.55, 0.45]]
      .map(([x, y]) => [cx + x * s * 0.5, cy + y * s * 0.5]);
    const rot = o.rot || 0;
    const pr = pts.map(([x, y]) => { const dx = x - cx, dy = y - cy, c = Math.cos(rot), sn = Math.sin(rot); return [cx + dx * c - dy * sn, cy + dx * sn + dy * c]; });
    return body(pr, { pen: o.outlinePen || pen, seed, fill: o.fill || PAL.pink, w: o.w == null ? 0.55 : o.w, reg: 1 });
  }
  function sparkle(cx, cy, r, color, o = {}) { // 4-point soft star (no outline)
    const k = o.pinch == null ? 0.2 : o.pinch, op = o.op == null ? 1 : o.op;
    const d = `M${cx} ${cy - r}Q${cx + r * k} ${cy - r * k} ${cx + r} ${cy}Q${cx + r * k} ${cy + r * k} ${cx} ${cy + r}Q${cx - r * k} ${cy + r * k} ${cx - r} ${cy}Q${cx - r * k} ${cy - r * k} ${cx} ${cy - r}Z`;
    return `<path d="${d}" fill="${color}" opacity="${op}"/>`;
  }
  function plus(cx, cy, r, color, w = 2) { return `<path d="M${cx - r} ${cy}H${cx + r}M${cx} ${cy - r}V${cy + r}" stroke="${color}" stroke-width="${w}" stroke-linecap="round" fill="none"/>`; }
  function dot(cx, cy, r, color) { return `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${r}" fill="${color}"/>`; }
  function tick(x1, y1, x2, y2, color, w = 2.4) { return `<path d="M${x1} ${y1}L${x2} ${y2}" stroke="${color}" stroke-width="${w}" stroke-linecap="round" fill="none"/>`; }
  // "motion" lines that fan out like action marks
  function burst(cx, cy, r0, r1, n, a0, a1, color, w = 2.4, seed = 1) {
    let s = ''; const r = rng(seed);
    for (let i = 0; i < n; i++) { const a = a0 + ((a1 - a0) * i) / Math.max(1, n - 1), l0 = r0 * (0.95 + r() * 0.1), l1 = r1 * (0.85 + r() * 0.3); s += tick(cx + Math.cos(a) * l0, cy + Math.sin(a) * l0, cx + Math.cos(a) * l1, cy + Math.sin(a) * l1, color, w); }
    return s;
  }

  // five-petal flower with outline (row 2) – optional stem + leaves
  function flower(cx, cy, r, o = {}) {
    const pen = o.pen || PEN.black, seed = o.seed || 5, col = o.color || PAL.blue, deep = o.deep || PAL.blueDeep, rot = o.rot || 0;
    let s = '';
    const petals = o.petals || 5, pr = r * 0.62;
    if (o.stem) {
      const [sx, sy] = o.stem; // base point
      s += line([[cx, cy + r * 0.5], [(cx + sx) / 2 + (o.bend || 0), (cy + sy) / 2], [sx, sy]], { pen, seed: seed + 3, w: 0.55, color: o.stemColor || PAL.leafDeep });
      if (o.leaf) s += leaf((cx + sx) / 2, (cy + sy) / 2 + r * 0.2, r * 0.5, o.leaf, { seed: seed + 4 });
    }
    // one outline = union of petals approximated by a scalloped closed path
    const pts = [];
    for (let i = 0; i < petals * 2; i++) {
      const a = rot + (i / (petals * 2)) * TAU - Math.PI / 2, rr = i % 2 === 0 ? r : r * 0.58; pts.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]);
    }
    // smooth scallops: sample petals as circles for a rounder look
    const poly = [];
    for (let i = 0; i < petals; i++) {
      const a = rot + (i / petals) * TAU - Math.PI / 2, pc = [cx + Math.cos(a) * r * 0.42, cy + Math.sin(a) * r * 0.42];
      for (let k = -4; k <= 4; k++) { const aa = a + (k / 4) * 1.02; poly.push([pc[0] + Math.cos(aa) * pr, pc[1] + Math.sin(aa) * pr]); }
    }
    // hull-ish: keep only far points per angle
    const hull = []; const M = 72;
    for (let i = 0; i < M; i++) {
      const a = (i / M) * TAU; let best = 0;
      for (const p of poly) { const ang = Math.atan2(p[1] - cy, p[0] - cx); let d = Math.abs(((ang - a + Math.PI * 3) % TAU) - Math.PI); if (d > Math.PI) d = TAU - d; if (d < 0.07) best = Math.max(best, Math.hypot(p[0] - cx, p[1] - cy)); }
      hull.push([cx + Math.cos(a) * (best || r * 0.6), cy + Math.sin(a) * (best || r * 0.6)]);
    }
    const hp = spline(hull.filter((_, i) => i % 3 === 0), true, 1.6);
    s += `<path d="${pathOf(hp)}" fill="${col}"/>`;
    // petal creases
    for (let i = 0; i < petals; i++) { const a = rot + ((i + 0.5) / petals) * TAU - Math.PI / 2; s += line([[cx + Math.cos(a) * r * 0.3, cy + Math.sin(a) * r * 0.3], [cx + Math.cos(a) * r * 0.86, cy + Math.sin(a) * r * 0.86]], { pen, seed: seed + i, w: 0.4, color: deep }); }
    s += ink(hp, { pen, seed, closed: true, w: 0.62, over: 0.03 });
    s += dot(cx, cy, r * 0.2, '#fffdf2') + ink(ell(cx, cy, r * 0.2, r * 0.2, 8, seed), { pen, seed: seed + 9, closed: true, w: 0.4 });
    return s;
  }
  function leaf(cx, cy, r, ang, o = {}) {
    const pen = o.pen || PEN.black, a = ang, c = Math.cos(a), s2 = Math.sin(a), pts = [[0, 0], [r * 0.5, -r * 0.32], [r, 0], [r * 0.5, r * 0.3]].map(([x, y]) => [cx + x * c - y * s2, cy + x * s2 + y * c]);
    return body(pts, { pen, seed: o.seed || 8, fill: PAL.leaf, w: 0.5, reg: 0.8 });
  }

  // fluffy cloud, no outline (row 2 background)
  function cloud(cx, cy, w, color = PAL.cloud, o = {}) {
    const h = w * 0.62, pts = [[-0.5, 0.25], [-0.5, -0.05], [-0.28, -0.3], [-0.05, -0.12], [0.12, -0.42], [0.38, -0.22], [0.5, 0.05], [0.4, 0.3], [0.05, 0.38], [-0.28, 0.38]].map(([x, y]) => [cx + x * w, cy + y * h]);
    return soft(pts, color, { blur: o.blur == null ? 1.2 : o.blur, op: o.op == null ? 0.95 : o.op, core: false });
  }

  // gingham banner (the "thank you" plaque): a lumpy rounded rectangle with plaid
  function plaque(cx, cy, w, h, o = {}) {
    const pen = o.pen || PEN.black, seed = o.seed || 12, n = o.bumps || 9;
    const pts = [];
    for (let i = 0; i < n * 2; i++) { // top edge + bottom edge with bumps
      const k = i < n ? i / (n - 1) : 1 - (i - n) / (n - 1), x = cx - w / 2 + k * w, y = i < n ? cy - h / 2 : cy + h / 2, bump = Math.sin(k * n * Math.PI) * h * 0.06 * (i < n ? -1 : 1);
      pts.push([x, y + bump]);
    }
    const poly = spline(pts, true, 2.2), id = 'pq' + uid++;
    const fillc = o.fill || '#fbd0da', line2 = o.line || '#f4aabd';
    let g = `<defs><clipPath id="${id}"><path d="${pathOf(poly)}"/></clipPath></defs><path d="${pathOf(poly)}" fill="${fillc}"/><g clip-path="url(#${id})" opacity=".8">`;
    const cell = 16;
    for (let x = cx - w / 2; x < cx + w / 2; x += cell * 2) g += `<rect x="${x}" y="${cy - h / 2 - 4}" width="${cell}" height="${h + 8}" fill="${line2}" opacity=".5"/>`;
    for (let y = cy - h / 2; y < cy + h / 2; y += cell * 2) g += `<rect x="${cx - w / 2 - 4}" y="${y}" width="${w + 8}" height="${cell}" fill="${line2}" opacity=".5"/>`;
    return g + '</g>' + ink(poly, { pen, seed, closed: true, w: 0.7 });
  }

  // pin / map marker, drop etc via generic body()
  const shape = (pts, o) => body(pts, o);

  // ---------- text ----------
  // Thai text must stay horizontal. `style`: 'brush' (heavy rounded, row 1), 'pen' (thin spaced, row 2), 'hand' (medium, row 3)
  const FONT = {
    brush: { family: 'Mali', weight: 600, size: 1, ls: 0, stroke: 0.09 },
    pen:   { family: 'Mali', weight: 400, size: 1, ls: 0.1, stroke: 0 },
    hand:  { family: 'Itim', weight: 400, size: 1, ls: 0.02, stroke: 0.025 },
  };
  function text(str, x, y, size, o = {}) {
    const st = FONT[o.style || 'hand'], pen = o.pen || PEN.brown, col = o.color || pen.text;
    const rot = o.rot || 0, anchor = o.anchor || 'middle', lines = Array.isArray(str) ? str : [str], lh = (o.lh || 1.12) * size;
    const sw = (st.stroke + (o.bold || 0)) * size;
    let s = `<g transform="translate(${f1(x)} ${f1(y)}) rotate(${rot})" font-family="${st.family}, Kanit, sans-serif" font-weight="${st.weight}" font-size="${size}" fill="${col}" ` +
      `stroke="${col}" stroke-width="${f1(sw)}" stroke-linejoin="round" text-anchor="${anchor}" letter-spacing="${f1(st.ls * size)}">`;
    lines.forEach((ln, i) => { s += `<text x="${o.dx ? o.dx[i] || 0 : 0}" y="${f1(i * lh)}">${ln}</text>`; });
    return s + '</g>';
  }

  // ---------- the stage ----------
  function svg(w, h, inner, bg = '#ffffff') {
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><rect width="${w}" height="${h}" fill="${bg}"/>${inner}</svg>`;
  }
  const g = (inner, tr = '') => `<g${tr ? ` transform="${tr}"` : ''}>${inner}</g>`;
  const T = (x, y, s = 1, rot = 0) => `translate(${f1(x)} ${f1(y)}) rotate(${rot}) scale(${s})`;

  window.SK = { boil: 0, rng, noise, hash, PEN, PAL, spline, pathOf, xform, mochiPts, ell, ink, line, inkPath, body, soft, blush, heart, sparkle, plus, dot, tick, burst, flower, leaf, cloud, plaque, shape, text, FONT, svg, g, T, TAU, centroid };
})();
