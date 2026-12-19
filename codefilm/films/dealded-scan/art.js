// Product drawings for dealded-scan: every product is drawn from code (SVG paths), no photos.
// Each ART[i](t, o) returns SVG centred on (0,0), fitting about 640x640. o.c = colour variant index, o.still = no motion.
(function () {
  const { g, path, rect, circle, ellipse, el, line, T, mix, fmt } = CF;
  const TAU = Math.PI * 2;
  const grad = (id, stops, x2 = 0, y2 = 1) => el('linearGradient', { id, x1: 0, y1: 0, x2, y2 },
    stops.map(([o, c, a = 1]) => el('stop', { offset: o, stopColor: c, stopOpacity: a })).join(''));
  let uid = 0;
  const U = (s) => `${s}${++uid}`;

  // 1. ANTIMONSTER LOOP mini: short coiled Type-C to C cable, two-tone
  const CABLE = [['#ff7a3d', '#2a5bd7'], ['#ffd23f', '#3a3a46'], ['#7c5cff', '#9ef0d9'], ['#ff5c8a', '#f4f1ea']];
  function cable(t, o = {}) {
    const [ca, cb] = CABLE[(o.c || 0) % CABLE.length];
    const stretch = o.still ? 0 : 0.5 + 0.5 * Math.sin(t * 2.2);
    const L = 150 + 70 * stretch, N = 8, R = 62, n = 260;
    let back = '', front = '';
    let prev = null;
    for (let i = 0; i <= n; i++) {
      const u = i / n, th = TAU * N * u;
      const x = -L + 2 * L * u + 26 * Math.sin(th), y = R * Math.cos(th);
      if (prev) {
        const seg = `M${fmt(prev[0])} ${fmt(prev[1])}L${fmt(x)} ${fmt(y)}`;
        if (Math.sin(th) > 0) front += seg; else back += seg;
      }
      prev = [x, y];
    }
    const id = U('cg');
    const plug = (x, dir) => g({ transform: T(x, 0) },
      path(`M${-dir * 10} 0 L${dir * 40} 0`, { stroke: ca, strokeWidth: 20, strokeLinecap: 'round' }),
      rect(dir > 0 ? 34 : -124, -34, 90, 68, { rx: 22, fill: cb, stroke: '#0d1020', strokeWidth: 4 }),
      rect(dir > 0 ? 50 : -108, -22, 40, 10, { rx: 5, fill: '#ffffff', opacity: 0.35 }),
      rect(dir > 0 ? 120 : -152, -16, 32, 32, { rx: 9, fill: `url(#${id})`, stroke: '#0d1020', strokeWidth: 3 }),
      rect(dir > 0 ? 128 : -144, -6, 16, 12, { rx: 4, fill: '#1a1d2b' }));
    return el('defs', {}, grad(id, [[0, '#f4f6fb'], [0.5, '#9aa3b5'], [1, '#e7ebf3']])) +
      g({}, path(back, { stroke: mix(ca, '#000000', 0.45), strokeWidth: 15, fill: 'none', strokeLinecap: 'round' }),
        plug(-L - 22, -1), plug(L + 22, 1),
        path(front, { stroke: '#0d1020', strokeWidth: 21, fill: 'none', strokeLinecap: 'round', opacity: 0.5 }),
        path(front, { stroke: ca, strokeWidth: 16, fill: 'none', strokeLinecap: 'round' }),
        path(front, { stroke: '#ffffff', strokeWidth: 4, fill: 'none', strokeLinecap: 'round', opacity: 0.35, transform: T(-2, -4) }));
  }

  // 2. GOOJODOQ GFS007: handheld fan, round head, LED level display, 100 speed steps
  const FAN = ['#ffb3c7', '#2b2d38', '#b9a3ff', '#f4f1ea'];
  function fan(t, o = {}) {
    const body = FAN[(o.c || 0) % FAN.length];
    const dark = body === '#2b2d38';
    const spin = o.still ? 20 : t * 1400;
    const lvl = o.still ? 100 : Math.min(100, Math.floor(20 + t * 37) % 101);
    const id = U('fg');
    let blades = '';
    for (let k = 0; k < 7; k++) {
      blades += path('M0 0 C 40 -40, 110 -60, 150 -18 C 120 6, 60 18, 0 0 Z',
        { transform: `rotate(${fmt(spin + k * 360 / 7)})`, fill: dark ? '#4a4d5e' : mix(body, '#ffffff', 0.45), opacity: 0.8 });
    }
    let grille = '';
    for (let r = 40; r <= 168; r += 26) grille += circle(0, 0, r, { fill: 'none', stroke: dark ? '#6b6f82' : mix(body, '#000000', 0.25), strokeWidth: 3, opacity: 0.8 });
    for (let k = 0; k < 16; k++) { const a = k * TAU / 16; grille += line(Math.cos(a) * 40, Math.sin(a) * 40, Math.cos(a) * 170, Math.sin(a) * 170, { stroke: dark ? '#6b6f82' : mix(body, '#000000', 0.25), strokeWidth: 2.5, opacity: 0.7 }); }
    return el('defs', {}, grad(id, [[0, mix(body, '#ffffff', 0.35)], [1, mix(body, '#000000', 0.18)]], 1, 0)) + g({ transform: T(0, -10) },
      rect(-52, 120, 104, 300, { rx: 50, fill: `url(#${id})`, stroke: '#0d1020', strokeWidth: 5 }),
      rect(-30, 150, 16, 220, { rx: 8, fill: '#ffffff', opacity: 0.3 }),
      circle(0, 340, 14, { fill: mix(body, '#000000', 0.3) }),
      circle(0, -60, 200, { fill: `url(#${id})`, stroke: '#0d1020', strokeWidth: 6 }),
      circle(0, -60, 178, { fill: dark ? '#191b24' : mix(body, '#000000', 0.08) }),
      g({ transform: T(0, -60) }, blades, grille),
      circle(0, -60, 54, { fill: '#0f1322', stroke: '#0d1020', strokeWidth: 4 }),
      el('text', { x: 0, y: -44, fill: '#5ff3ff', fontFamily: 'Kanit', fontWeight: 600, fontSize: 44, textAnchor: 'middle' }, String(lvl)),
      ellipse(-90, -150, 46, 22, { fill: '#ffffff', opacity: 0.22, transform: 'rotate(-35 -90 -150)' }));
  }

  // 3. Simgot EG280: in-ear monitors, one mirror-silver faceplate, one clear-black faceplate, braided cable
  function iem(t, o = {}) {
    const wob = o.still ? 0 : Math.sin(t * 1.6) * 4;
    const ids = U('is'), idb = U('ib');
    const shell = 'M-20 -120 C 70 -130, 120 -60, 110 10 C 100 80, 40 120, -20 110 C -80 100, -100 40, -95 -20 C -90 -80, -70 -115, -20 -120 Z';
    let braid = '', braid2 = '';
    for (let i = 0; i <= 60; i++) {
      const y = 130 + i * 4.2, s = Math.sin(i * 0.9) * 7;
      braid += (i ? 'L' : 'M') + fmt(-120 + i * 2 + s) + ' ' + fmt(y);
      braid2 += (i ? 'L' : 'M') + fmt(120 - i * 2 - s) + ' ' + fmt(y);
    }
    const one = (x, sx, fill, inner) => g({ transform: `${T(x, wob * sx)} scale(${sx} 1)` },
      rect(-130, -40, 70, 54, { rx: 24, fill: '#7d8597', stroke: '#0d1020', strokeWidth: 4, transform: 'rotate(-20)' }),
      path(shell, { fill, stroke: '#0d1020', strokeWidth: 6 }), inner,
      rect(30, -150, 26, 40, { rx: 6, fill: '#c9ced9', stroke: '#0d1020', strokeWidth: 3 }));
    return g({ transform: T(0, -150) }, el('defs', {}, grad(ids, [[0, '#ffffff'], [0.35, '#9aa3b5'], [0.55, '#f2f5fa'], [1, '#6c7488']], 1, 1) +
      grad(idb, [[0, '#3b4152', 0.95], [1, '#0d0f16', 0.95]], 1, 1)) +
      path(braid, { stroke: '#cfd5e2', strokeWidth: 9, fill: 'none', strokeLinejoin: 'round' }) +
      path(braid2, { stroke: '#cfd5e2', strokeWidth: 9, fill: 'none', strokeLinejoin: 'round' }) +
      path('M0 380 L0 470', { stroke: '#cfd5e2', strokeWidth: 12 }) + rect(-14, 372, 28, 30, { rx: 6, fill: '#9aa3b5' }) +
      one(-140, 1, `url(#${ids})`, path('M-50 -70 L40 -90 L-10 40 Z', { fill: '#ffffff', opacity: 0.45 })) +
      one(140, -1, `url(#${idb})`, circle(5, 0, 46, { fill: 'none', stroke: '#7d8597', strokeWidth: 5, opacity: 0.8 }) + circle(5, 0, 18, { fill: '#d2a64a', opacity: 0.85 }) +
        path('M-60 -80 C -20 -100, 30 -100, 60 -70', { stroke: '#ffffff', strokeWidth: 8, fill: 'none', opacity: 0.25 })));
  }

  // 4. GOOJODOQ 5000mAh mini power bank: cylinder, fold-out Type-C, built-in Lightning, 4 LEDs
  const PB = ['#9ef0d9', '#ffd6a5', '#c7b8ff', '#ffb3c7', '#f4f1ea'];
  function powerbank(t, o = {}) {
    const body = PB[(o.c || 0) % PB.length];
    const fold = o.still ? 1 : Math.min(1, Math.max(0, (Math.sin(t * 1.4) + 0.6)));
    const leds = o.still ? 4 : 1 + (Math.floor(t * 3) % 4);
    const id = U('pg');
    let ledsS = '';
    for (let k = 0; k < 4; k++) ledsS += circle(-36 + k * 24, 120, 7, { fill: k < leds ? '#5ff3ff' : '#2a3040', stroke: '#0d1020', strokeWidth: 2 });
    return el('defs', {}, grad(id, [[0, mix(body, '#000000', 0.15)], [0.3, mix(body, '#ffffff', 0.4)], [1, mix(body, '#000000', 0.22)]], 1, 0)) + g({},
      g({ transform: `translate(0 -190) rotate(${fmt(-90 * (1 - fold))} 0 0)` },
        rect(-26, -78, 52, 80, { rx: 10, fill: mix(body, '#000000', 0.25), stroke: '#0d1020', strokeWidth: 4 }),
        rect(-17, -116, 34, 42, { rx: 9, fill: '#c9ced9', stroke: '#0d1020', strokeWidth: 3 }), rect(-9, -108, 18, 12, { rx: 3, fill: '#1a1d2b' })),
      rect(-92, -200, 184, 420, { rx: 70, fill: `url(#${id})`, stroke: '#0d1020', strokeWidth: 6 }),
      el('text', { x: 0, y: 20, fill: mix(body, '#000000', 0.45), fontFamily: 'Kanit', fontWeight: 600, fontSize: 38, textAnchor: 'middle', transform: 'rotate(-90 0 20)' }, '5000mAh'),
      ledsS,
      path('M60 200 C 120 240, 150 300, 90 330', { stroke: '#f4f6fb', strokeWidth: 10, fill: 'none', strokeLinecap: 'round' }),
      rect(70, 318, 40, 28, { rx: 7, fill: '#f4f6fb', stroke: '#0d1020', strokeWidth: 3 }),
      rect(-70, -170, 22, 300, { rx: 11, fill: '#ffffff', opacity: 0.3 }));
  }

  // 5. USB RGB light bar behind a monitor: ambient glow cycles through hues, screen colours follow
  function rgbbar(t, o = {}) {
    const h0 = ((o.still ? 0 : t * 70) + (o.c || 0) * 110) % 360;
    const hsl = (h, l = 60) => `hsl(${fmt(((h % 360) + 360) % 360)} 95% ${l}%)`;
    const id = U('rg'), idg = U('rgl');
    let bar = '';
    for (let k = 0; k < 12; k++) bar += rect(-260 + k * 43.3, -232, 43.3, 16, { fill: hsl(h0 + k * 30, 62) });
    return el('defs', {},
      el('radialGradient', { id: idg }, el('stop', { offset: 0, stopColor: hsl(h0, 60), stopOpacity: 0.95 }) +
        el('stop', { offset: 0.5, stopColor: hsl(h0 + 120, 55), stopOpacity: 0.45 }) + el('stop', { offset: 1, stopColor: hsl(h0 + 240, 50), stopOpacity: 0 })) +
      grad(id, [[0, hsl(h0 + 200, 22)], [1, hsl(h0 + 260, 12)]])) +
      ellipse(0, -60, 420, 330, { fill: `url(#${idg})` }) +
      rect(-300, -240, 600, 360, { rx: 18, fill: '#0b0d14', stroke: '#0d1020', strokeWidth: 6 }) +
      rect(-282, -222, 564, 324, { rx: 8, fill: `url(#${id})` }) +
      path('M-282 60 L-150 -60 L-60 10 L40 -110 L180 30 L282 -40 L282 102 L-282 102 Z', { fill: hsl(h0 + 180, 30), opacity: 0.85 }) +
      circle(170, -140, 30, { fill: hsl(h0 + 40, 70) }) +
      g({ opacity: 0.95 }, bar) +
      path('M-40 120 L40 120 L60 220 L-60 220 Z', { fill: '#1b1e29', stroke: '#0d1020', strokeWidth: 5 }) +
      rect(-150, 214, 300, 26, { rx: 13, fill: '#1b1e29', stroke: '#0d1020', strokeWidth: 5 });
  }

  window.ART = [cable, fan, iem, powerbank, rgbbar];
  window.ART_VARIANTS = [CABLE.length, FAN.length, 2, PB.length, 3];
})();
