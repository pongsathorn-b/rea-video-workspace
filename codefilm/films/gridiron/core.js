// Gridiron Oddities engine: shared helpers (window.GX). Loaded after engine/lib.js, before scenes.js.
// Every function is a pure function of time; nothing here keeps state between frames except the image cache.
(function () {
  const { g, rect, el, key, clamp, prog, lerp, rng, mix, ease, circle, ellipse, line, path, poly, T } = CF;
  const W = 1080, H = 1920;
  // Shorts safe area (YouTube app UI covers the top bar, the right action column and the bottom title block)
  const SAFE = { x0: 60, y0: 170, x1: 900, y1: 1420, cx: 490 };
  const GX = { W, H, SAFE, A: {}, EP: '', USED: new Set(), FR: 0 };

  GX.txt = (x, y, s, o = {}) => el('text', { x, y, fontFamily: 'Kanit', fontWeight: 600, textAnchor: 'middle', ...o }, s);
  GX.esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  GX.pulse = (t, at, len = 0.35) => { const k = (t - at) / len; return k < 0 || k > 1 ? 0 : Math.sin(Math.PI * k); };
  GX.shake = (t, at, amp, len = 0.5, seed = 1) => { const k = clamp((t - at) / len); if (t < at || k >= 1) return [0, 0];
    const a = amp * (1 - k) * (1 - k); return [a * CF.noise1(t * 40, seed), a * CF.noise1(t * 40 + 9, seed + 3)]; };
  // wrap text to lines of at most n characters
  GX.wrap = (s, n) => { const out = []; let cur = ''; for (const w of String(s).split(/\s+/)) { if ((cur + ' ' + w).trim().length > n && cur) { out.push(cur); cur = w; } else cur = (cur + ' ' + w).trim(); } if (cur) out.push(cur); return out; };
  // a number inside a string counts up: "$500,000" at k=0.5 -> "$250,000"
  GX.countUp = (s, k) => String(s).replace(/\d[\d,]*(\.\d+)?/, (m) => { const v = parseFloat(m.replace(/,/g, '')), dec = (m.split('.')[1] || '').length;
    const x = v * ease.outCubic(clamp(k)); return dec ? x.toFixed(dec) : Math.round(x).toLocaleString('en-US'); });

  GX.defs = (FR) => `<defs>
    <radialGradient id="vig" cx="50%" cy="45%" r="75%"><stop offset="0.55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.7"/></radialGradient>
    <radialGradient id="crtVig" cx="50%" cy="50%" r="70%"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.65"/></radialGradient>
    <radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#9fc4ff" stop-opacity="0.55"/><stop offset="1" stop-color="#9fc4ff" stop-opacity="0"/></radialGradient>
    <radialGradient id="warmGlow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ffcf7a" stop-opacity="0.5"/><stop offset="1" stop-color="#ffcf7a" stop-opacity="0"/></radialGradient>
    <radialGradient id="spot" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ffffff" stop-opacity="0.35"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
    <linearGradient id="wood" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7a4a25"/><stop offset="1" stop-color="#4a2a12"/></linearGradient>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6fb2e8"/><stop offset="1" stop-color="#d7ecf7"/></linearGradient>
    <linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#070b1c"/><stop offset="1" stop-color="#1b2342"/></linearGradient>
    <linearGradient id="paper" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6efdc"/><stop offset="1" stop-color="#e4d8b8"/></linearGradient>
    <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe680"/><stop offset="0.5" stop-color="#e0a826"/><stop offset="1" stop-color="#9c6a10"/></linearGradient>
    <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="#000" opacity="0.28"/></pattern>
    <filter id="static" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9 0.35" numOctaves="1" seed="${FR % 23}"/><feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncA type="linear" slope="0" intercept="1"/></feComponentTransfer></filter>
    <filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="${FR % 12}"/><feColorMatrix type="saturate" values="0"/></filter>
    <filter id="blur18" filterUnits="userSpaceOnUse" x="-200" y="-200" width="1480" height="2320"><feGaussianBlur stdDeviation="18"/></filter>
  </defs>`;

  // ---------- backgrounds ----------
  GX.fieldBg = (t, { tint = 0.35, speed = 40 } = {}) => {
    let bg = rect(0, 0, W, H, { fill: '#2f6e31' });
    for (let i = -2; i < 14; i++) { const y = i * 170 + (t * speed) % 170; bg += rect(0, y, W, 85, { fill: '#2a652c' }) + line(0, y, W, y, { stroke: '#e8f3e0', strokeWidth: 6, opacity: 0.5 }); }
    return bg + rect(0, 0, W, H, { fill: '#000', opacity: tint });
  };
  GX.studioBg = (t, col = '#10241a') => {
    let s = rect(0, 0, W, H, { fill: '#0b1a12' });
    for (let i = 0; i < 8; i++) s += rect(i * 170 - ((t * 20) % 170), 0, 85, H, { fill: col });
    return s + ellipse(SAFE.cx, 760, 640, 640, { fill: 'url(#spot)' });
  };
  // light rays behind a hero object
  GX.rays = (t, cx, cy, col = '#ffd400', a = 0.18) => {
    let r = ''; for (let i = 0; i < 12; i++) { const an = (i / 12) * Math.PI * 2 + t * 0.25, b = an + 0.13;
      r += poly([[cx, cy], [cx + Math.cos(an) * 1400, cy + Math.sin(an) * 1400], [cx + Math.cos(b) * 1400, cy + Math.sin(b) * 1400]], { fill: col, opacity: a }); }
    return r;
  };

  // ---------- real footage (free-licensed, prepared by tools/media.py into episodes/<ep>/assets) ----------
  GX.has = (id) => !!GX.A[id];
  GX.href = (h) => { GX.USED.add(h); return h; };
  GX.footage = (id, u, { y0 = 200, boxH = 1120, zoom = 1, focus, focusY, flip = false, tint = 0 } = {}) => {
    const a = GX.A[id]; if (!a) return '';
    const base = `episodes/${GX.EP}/assets/${id}`;
    const fi = a.kind === 'video' ? String(1 + clamp(Math.floor(u * 30), 0, a.frames - 1)).padStart(4, '0') : '';
    const main = a.kind === 'video' ? `${base}/f${fi}.jpg` : `${base}/p.jpg`, bg = a.kind === 'video' ? `${base}/b${fi}.jpg` : `${base}/b.jpg`;
    const sc = (boxH / a.h) * zoom, w = a.w * sc, h = a.h * sc, fx = focus ?? a.focus_x ?? 0.5;
    const fy = focusY ?? a.focus_y ?? 0.5, x = clamp(540 - fx * w, 1080 - w, 0), y = h > boxH ? clamp(y0 + boxH / 2 - fy * h, y0 + boxH - h, y0) : y0 + (boxH - h) / 2, cid = 'fc_' + id;
    return g({}, el('image', { href: GX.href(bg), x: 0, y: 0, width: W, height: H, preserveAspectRatio: 'xMidYMid slice' }),
      el('clipPath', { id: cid }, rect(0, y0, W, boxH)),
      g({ clipPath: `url(#${cid})` }, el('image', { href: GX.href(main), x, y, width: w, height: h, preserveAspectRatio: 'none', transform: flip ? 'translate(1080 0) scale(-1 1)' : undefined })),
      tint ? rect(0, y0, W, boxH, { fill: '#000', opacity: tint }) : '');
  };

  // broadcast score bug {home:{abbr,score,color}, away:{...}, period, clock}
  GX.bug = (b, y = 1180) => {
    if (!b) return '';
    const h = b.home || {}, a = b.away || {};
    return g({ transform: T(SAFE.cx, y) }, rect(-330, -42, 660, 84, { rx: 10, fill: '#0d1626', opacity: 0.95 }),
      rect(-330, -42, 170, 84, { rx: 10, fill: h.color || '#1f6b45' }), GX.txt(-245, 16, `${h.abbr || ''} ${h.score ?? ''}`, { fill: '#fff', fontSize: 40 }),
      rect(-160, -42, 170, 84, { fill: a.color || '#555b66' }), GX.txt(-75, 16, `${a.abbr || ''} ${a.score ?? ''}`, { fill: '#fff', fontSize: 40 }),
      GX.txt(85, 16, b.period || '', { fill: '#ffd400', fontSize: 40 }), GX.txt(240, 18, b.clock || '', { fill: '#fff', fontSize: 44 }));
  };

  // ---------- word-timed effects (script.json lines[].fx) ----------
  // stamp: big rotated rubber stamp; flash: white flash; shake; touchdown: TOUCHDOWN! burst; money: $ coins rain; static: TV static burst
  GX.fx = (t, list) => {
    let over = '', dx = 0, dy = 0;
    for (const f of list || []) {
      const at = f.at, k = t - at;
      if (k < -0.05 || k > (f.dur || 1.6)) continue;
      if (f.type === 'stamp') {
        const s = lerp(2.4, 1, ease.outCubic(clamp(k / 0.16))), a = clamp(k / 0.08) * (1 - clamp((k - (f.dur || 1.6) + 0.3) / 0.3));
        const col = f.color || '#e02b20', txt = GX.esc(f.text || 'BANNED'), fs = Math.min(150, 1100 / (0.62 * txt.length + 1));
        over += g({ transform: `translate(${SAFE.cx} ${f.y || 640}) rotate(-12) scale(${s})`, opacity: a },
          rect(-fs * 0.36 * txt.length - 40, -fs * 0.8, fs * 0.72 * txt.length + 80, fs * 1.15, { rx: 18, fill: 'none', stroke: col, strokeWidth: 16 }),
          GX.txt(0, fs * 0.18, txt, { fill: col, fontSize: fs, letterSpacing: 6 }));
        const [sx, sy] = GX.shake(t, at + 0.12, 22, 0.4, 7); dx += sx; dy += sy;
      } else if (f.type === 'flash') over += rect(0, 0, W, H, { fill: f.color || '#fff', opacity: 0.6 * GX.pulse(t, at, 0.25) });
      else if (f.type === 'shake') { const [sx, sy] = GX.shake(t, at, f.amp || 26, 0.6, 3); dx += sx; dy += sy; }
      else if (f.type === 'touchdown') {
        const kk = prog(t, at, at + 1.0); if (kk > 0 && kk < 1) over += g({ opacity: Math.sin(Math.PI * kk), transform: T(SAFE.cx, f.y || 700, 0.62 + 0.4 * ease.outBack(clamp(kk * 3))) },
          GX.txt(0, 0, GX.esc(f.text || 'TOUCHDOWN!'), { fill: '#ffd400', fontSize: 132, stroke: '#111', strokeWidth: 14, paintOrder: 'stroke', strokeLinejoin: 'round' }));
        over += rect(0, 0, W, H, { fill: '#fff', opacity: 0.35 * GX.pulse(t, at, 0.25) });
        const [sx, sy] = GX.shake(t, at, 18, 0.5, 2); dx += sx; dy += sy;
      } else if (f.type === 'money') {
        const r = rng(13); for (let i = 0; i < 26; i++) { const x = 60 + r() * 840, v = 700 + r() * 600, y = -80 + v * k + 300 * k * k - r() * 400, rot = (r() - 0.5) * 360 * k;
          if (y > -100 && y < 1500) over += g({ transform: `translate(${x} ${y}) rotate(${rot})` }, rect(-60, -30, 120, 60, { rx: 6, fill: '#3b9a4a', stroke: '#1d5a27', strokeWidth: 4 }), GX.txt(0, 14, '$', { fill: '#dff5d0', fontSize: 40 })); }
      } else if (f.type === 'static') {
        if (k < 0.5) over += g({}, rect(0, 0, W, H, { fill: '#888' }), rect(0, 0, W, H, { filter: 'url(#static)', opacity: 0.95 }), rect(0, (k * 2600) % H, W, 30, { fill: '#000' }));
      }
    }
    return { over, dx, dy };
  };

  // ---------- headline: the whole oddity in a few words, on screen from frame 0 until the hook line ends ----------
  // (the "sound-off test": a viewer must see what is strange before a word is said; no grow-in, it is simply there)
  GX.headlineBox = (TL) => {
    const lines = GX.wrap(String(TL.headline).toUpperCase(), 16).slice(0, 3), fs = Math.min(96, 760 / (0.6 * Math.max(...lines.map((l) => l.length))));
    const lh = fs * 1.08; return { lines, fs, lh, h: lines.length * lh + 56, y0: SAFE.y0 + 30 };
  };
  GX.headline = (t, TL) => {
    if (!TL.headline || t >= TL.headline_end) return '';
    const { lines, fs, lh, h, y0 } = GX.headlineBox(TL), a = 1 - clamp((t - (TL.headline_end - 0.15)) / 0.15);
    const w = Math.min(SAFE.x1 - SAFE.x0, Math.max(...lines.map((l) => l.length)) * fs * 0.62 + 90);
    return g({ opacity: a, transform: `rotate(-2 ${SAFE.cx} ${y0 + h / 2})` },
      rect(SAFE.cx - w / 2 + 8, y0 + 10, w, h, { rx: 22, fill: '#000', opacity: 0.45 }),
      rect(SAFE.cx - w / 2, y0, w, h, { rx: 22, fill: '#ffd400', stroke: '#111', strokeWidth: 8 }),
      ...lines.map((l, i) => GX.txt(SAFE.cx, y0 + 28 + (i + 0.8) * lh, GX.esc(l), { fill: '#111', fontSize: fs, letterSpacing: 1 })));
  };

  // ---------- captions: 1-3 words, centre of the safe area, white + heavy outline, numbers / hot words yellow ----------
  GX.captions = (t, caps, y = 990) => {
    const c = caps.find((x) => t >= x.start && t < x.end);
    if (!c) return '';
    const k = clamp((t - c.start) / 0.09), s = lerp(0.82, 1, ease.outBack(k));
    const spans = c.text.split(' ').map((w) => `<tspan fill="${c.hot.includes(w) ? '#ffd400' : '#ffffff'}">${GX.esc(w)}</tspan>`).join(' ');
    const fs = Math.min(104, 720 / (0.56 * c.text.length));
    return g({ transform: `translate(${SAFE.cx} ${y}) scale(${s})` },
      el('text', { x: 0, y: 0, fontFamily: 'Kanit', fontWeight: 600, fontSize: fs, textAnchor: 'middle', stroke: '#000', strokeWidth: 18, strokeLinejoin: 'round', paintOrder: 'stroke' }, spans));
  };

  window.GX = GX;
})();
