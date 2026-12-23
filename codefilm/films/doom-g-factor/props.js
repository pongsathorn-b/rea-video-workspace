// Drawing helpers and characters for doom-g-factor. Everything is flat vector, every function is pure.
(function () {
  const { g, el, rect, circle, ellipse, line, path, poly, clamp, lerp, prog, ease, rng, fmt } = CF;
  const C = { ink: '#0a0f14', green: '#3ddc84', deep: '#1d7a4b', gold: '#ffd166', red: '#ff5a4f', cream: '#f4f1e6', cyan: '#6fd3ff', violet: '#b78bff', board: '#17342b', grey: '#9fb3aa', card: '#12241d' };
  const pop = (t, at, d = 0.35) => ease.outBack(prog(t, at, at + d));        // 0 -> 1 with overshoot
  const fade = (t, at, d = 0.25) => ease.outCubic(prog(t, at, at + d));
  const at = (x, y, s, inner, o = {}) => (s <= 0.001 ? '' : g({ transform: `translate(${fmt(x)} ${fmt(y)}) scale(${+s.toFixed(4)})` + (o.r ? ` rotate(${fmt(o.r)})` : ''), opacity: o.op }, inner));

  const txt = (x, y, s, str, o = {}) => el('text', { x, y, fontFamily: 'Kanit', fontWeight: o.w || 600, fontSize: s, fill: o.fill || C.cream, textAnchor: o.a || 'middle', opacity: o.op,
    ...(o.out ? { stroke: C.ink, strokeWidth: o.out, paintOrder: 'stroke', strokeLinejoin: 'round' } : {}) }, str);
  const math = (x, y, s, str, o = {}) => el('text', { x, y, fontFamily: 'Stix, Kanit', fontSize: s, fill: o.fill || C.cream, textAnchor: o.a || 'middle', opacity: o.op, 'xml:space': 'preserve' }, str);
  const sub = (s, size) => `<tspan font-size="${size}" dy="${fmt(size * 0.35)}">${s}</tspan><tspan dy="${fmt(-size * 0.35)}">\u200b</tspan>`;

  // fixed-advance digits, so any single digit can be coloured / circled. Returns { svg, x(i), width }
  function digits(str, cx, y, s, o = {}) {
    const adv = [...str].map((c) => (c === '.' || c === ',' ? 0.3 : 0.62) * s), W = adv.reduce((a, b) => a + b, 0);
    const xs = []; let x = cx - W / 2;
    adv.forEach((a) => { xs.push(x + a / 2); x += a; });
    const svg = [...str].map((c, i) => {
      const a = o.show === undefined ? 1 : clamp(o.show - i);
      if (a <= 0) return '';
      return txt(xs[i], y + (1 - a) * s * 0.15, s, c, { fill: (o.color && o.color(i)) || o.fill || C.cream, w: o.w || 600, op: a * ((o.op && o.op(i)) ?? 1), out: o.out });
    }).join('');
    return { svg, x: (i) => xs[i], W };
  }

  function defs() {
    return `<defs>
      <radialGradient id="bg" cx="50%" cy="42%" r="75%"><stop offset="0" stop-color="#17392c"/><stop offset=".55" stop-color="#0c1f18"/><stop offset="1" stop-color="#06100c"/></radialGradient>
      <radialGradient id="vig" cx="50%" cy="46%" r="75%"><stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>
      <radialGradient id="glowGold"><stop offset="0" stop-color="#ffd166" stop-opacity=".55"/><stop offset="1" stop-color="#ffd166" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowGreen"><stop offset="0" stop-color="#3ddc84" stop-opacity=".5"/><stop offset="1" stop-color="#3ddc84" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowViolet"><stop offset="0" stop-color="#b78bff" stop-opacity=".7"/><stop offset="1" stop-color="#b78bff" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowRed"><stop offset="0" stop-color="#ff5a4f" stop-opacity=".55"/><stop offset="1" stop-color="#ff5a4f" stop-opacity="0"/></radialGradient>
      <linearGradient id="steel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#dfe7ea"/><stop offset=".5" stop-color="#93a3aa"/><stop offset="1" stop-color="#5d6c74"/></linearGradient>
      <linearGradient id="copper" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a8632f"/><stop offset=".45" stop-color="#f0b27a"/><stop offset="1" stop-color="#8d4f24"/></linearGradient>
      <linearGradient id="cloak" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f8f5b"/><stop offset="1" stop-color="#14492f"/></linearGradient>
      <linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1b34"/><stop offset="1" stop-color="#27466a"/></linearGradient>
      <linearGradient id="day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#59b7e8"/><stop offset="1" stop-color="#cdeefb"/></linearGradient>
      <linearGradient id="stone" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b9c3c7"/><stop offset="1" stop-color="#7f8c92"/></linearGradient>
      <filter id="chalk" filterUnits="userSpaceOnUse" x="0" y="0" width="1080" height="1920"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5" result="d"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -5 3.9" result="m"/><feComposite in="d" in2="m" operator="in"/></filter>
    </defs>`;
  }

  const DUST = (() => { const r = rng(5); return Array.from({ length: 46 }, () => [r() * 1080, r() * 1920, 1.2 + r() * 2.6, 8 + r() * 22, r() * 6.28]); })();
  function backdrop(t) {
    let grid = '';
    for (let x = 0; x <= 1080; x += 90) grid += `M${x} 0V1920`;
    for (let y = 15; y <= 1920; y += 90) grid += `M0 ${y}H1080`;
    return rect(0, 0, 1080, 1920, { fill: 'url(#bg)' }) + path(grid, { stroke: '#3ddc84', strokeOpacity: 0.045, strokeWidth: 2 }) +
      DUST.map(([x, y, r, v, p]) => circle(x + Math.sin(t * 0.5 + p) * 18, (((y - t * v) % 1920) + 1920) % 1920, r, { fill: '#a8f0c8', opacity: 0.16 + 0.12 * Math.sin(t * 1.3 + p) })).join('');
  }
  const credit = (t) => txt(540, 168, 32, 'เรียบเรียงจากโพสต์ของ @ekapob บน X', { fill: '#cfe3d8', w: 500, op: 0.75 });

  // section headline
  const head = (t, t0, str, o = {}) => at(540, o.y || 300, pop(t, t0), txt(0, 0, o.s || 84, str, { fill: o.fill || C.cream, out: 14 }));
  const pill = (x, y, s, str, o = {}) => {
    const w = o.wd || str.length * s * 0.5 + s * 1.4;
    return rect(x - w / 2, y - s * 0.95, w, s * 1.7, { rx: s * 0.85, fill: o.bg || C.card, stroke: o.st || C.green, strokeWidth: 4 }) + txt(x, y + s * 0.28, s, str, { fill: o.fill || C.cream, w: 500 });
  };

  // happy little electron; look = [-1..1, -1..1]
  function electron(x, y, r, o = {}) {
    const e = o.look || [0, 0], L = o.outline || Math.max(4, r * 0.045);
    const ex = r * 0.3, ey = -r * 0.08, m = o.mouth || 'smile';
    const mouth = m === 'o' ? ellipse(e[0] * r * 0.1, r * 0.34, r * 0.11, r * 0.14, { fill: C.ink })
      : m === 'flat' ? line(-r * 0.16, r * 0.34, r * 0.16, r * 0.34, { stroke: C.ink, strokeWidth: r * 0.06, strokeLinecap: 'round' })
      : path(`M${-r * 0.2} ${r * 0.26}Q0 ${r * 0.5} ${r * 0.2} ${r * 0.26}`, { stroke: C.ink, strokeWidth: r * 0.06, fill: 'none', strokeLinecap: 'round' });
    const eye = (sx) => ellipse(sx * ex + e[0] * r * 0.12, ey + e[1] * r * 0.1, r * 0.085, r * 0.13 * (o.blink ? 0.12 : 1), { fill: C.ink }) + (o.blink ? '' : circle(sx * ex + e[0] * r * 0.12 + r * 0.03, ey + e[1] * r * 0.1 - r * 0.05, r * 0.032, { fill: '#fff' }));
    return (o.glow === false ? '' : circle(x, y, r * 2, { fill: 'url(#glowGold)' })) + g({ transform: `translate(${fmt(x)} ${fmt(y)}) rotate(${fmt(o.r || 0)})` },
      circle(0, 0, r, { fill: C.gold, stroke: C.ink, strokeWidth: L }),
      path(`M${-r * 0.86} ${r * 0.42}A${r * 0.96} ${r * 0.96} 0 0 0 ${r * 0.94} ${r * 0.1}A${r * 1.1} ${r * 1.1} 0 0 1 ${-r * 0.86} ${r * 0.42}Z`, { fill: '#e6a93c', opacity: 0.75 }),
      ellipse(-r * 0.42, -r * 0.55, r * 0.2, r * 0.11, { fill: '#fff6d8', transform: `rotate(-32 ${-r * 0.42} ${-r * 0.55})` }),
      ellipse(-r * 0.56, r * 0.2, r * 0.13, r * 0.08, { fill: '#f19b94' }), ellipse(r * 0.56, r * 0.2, r * 0.13, r * 0.08, { fill: '#f19b94' }),
      eye(-1), eye(1), mouth);
  }

  // ring arrow around a body (front half drawn over, back half under); phase in turns
  function spinRing(x, y, rx, ry, ph, col, w, part) {
    const pt = (a) => [x + rx * Math.cos(a), y + ry * Math.sin(a)];
    let out = '';
    for (let k = 0; k < 2; k++) {
      const a0 = (ph + k / 2) * 2 * Math.PI, n = 18, len = Math.PI * 0.72;
      for (let i = 0; i < n; i++) {
        const a = a0 + (i / n) * len, b = a0 + ((i + 1.15) / n) * len, front = Math.sin((a + b) / 2) > 0;
        if (front !== (part === 'front')) continue;
        const [x1, y1] = pt(a), [x2, y2] = pt(b);
        out += line(x1, y1, x2, y2, { stroke: col, strokeWidth: w * (0.25 + 0.75 * (i / n)), strokeLinecap: 'round' });
      }
      const h = a0 + len; if ((Math.sin(h) > 0) === (part === 'front')) {
        const [hx, hy] = pt(h), dx = -rx * Math.sin(h), dy = ry * Math.cos(h), q = Math.atan2(dy, dx);
        out += poly([[1.9, 0], [-0.8, 1.3], [-0.8, -1.3]].map(([a, b]) => [hx + w * (a * Math.cos(q) - b * Math.sin(q)), hy + w * (a * Math.sin(q) + b * Math.cos(q))]), { fill: col });
      }
    }
    return out;
  }
  const arrow = (x1, y1, x2, y2, col, w) => {
    const q = Math.atan2(y2 - y1, x2 - x1), h = w * 2.6, bx = x2 - Math.cos(q) * h, by = y2 - Math.sin(q) * h;
    return line(x1, y1, bx, by, { stroke: col, strokeWidth: w, strokeLinecap: 'round' }) + poly([[x2, y2], [bx - Math.sin(q) * h * 0.62, by + Math.cos(q) * h * 0.62], [bx + Math.sin(q) * h * 0.62, by - Math.cos(q) * h * 0.62]], { fill: col });
  };
  // wavy photon along a param curve f(u) -> [x, y], drawn between u0 and u1
  function photon(f, u0, u1, ph, amp, n, col, w, op = 1) {
    let d = ''; const N = 70;
    for (let i = 0; i <= N; i++) {
      const u = lerp(u0, u1, i / N), [x, y] = f(u), [x2, y2] = f(u + 0.002), q = Math.atan2(y2 - y, x2 - x), a = amp * Math.sin(2 * Math.PI * (u * n - ph)) * Math.min(1, u * 8, (1 - u) * 8);
      d += `${i ? 'L' : 'M'}${fmt(x - Math.sin(q) * a)} ${fmt(y + Math.cos(q) * a)}`;
    }
    return path(d, { stroke: col, strokeWidth: w, fill: 'none', strokeLinecap: 'round', strokeLinejoin: 'round', opacity: op });
  }

  // steel glove holding chalk; (0,0) = chalk tip
  const glove = () => rect(-7, -4, 15, 74, { rx: 6, fill: '#fffdf2', stroke: C.ink, strokeWidth: 4, transform: 'rotate(-38)' }) +
    path('M34 34L84 20Q112 18 128 44L150 104L92 132L52 104Q26 80 34 34Z', { fill: 'url(#steel)', stroke: C.ink, strokeWidth: 6, strokeLinejoin: 'round' }) +
    path('M38 40Q20 44 22 64Q26 80 50 72M46 74Q34 84 42 98Q54 108 72 94M84 22L98 62M108 24L120 62', { fill: 'none', stroke: C.ink, strokeWidth: 5, strokeLinecap: 'round' });
  // hooded villain seen from behind (original design): (x, y) = bottom centre, hand at (hx, hy)
  function hooded(x, y, hx, hy, breath) {
    const sx = x + 150, sy = y - 330 + breath, wx = hx + 118, wy = hy + 112, mx = (sx + wx) / 2 + 120, my = (sy + wy) / 2 + 90;
    return path(`M${sx - 60} ${sy + 40}Q${mx} ${my} ${wx} ${wy}`, { stroke: C.ink, strokeWidth: 132, fill: 'none', strokeLinecap: 'butt' }) +
      path(`M${sx - 60} ${sy + 40}Q${mx} ${my} ${wx - 3} ${wy - 4}`, { stroke: '#2a8053', strokeWidth: 118, fill: 'none' }) +
      g({ transform: `translate(${fmt(hx)} ${fmt(hy)})` }, glove()) +
      g({ transform: `translate(${x} ${y + breath})` },
        path('M-350 420Q-350 -240 -150 -350Q0 -420 150 -350Q330 -240 350 420Z', { fill: 'url(#cloak)', stroke: C.ink, strokeWidth: 8 }),
        path('M-190 420Q-180 -160 -90 -300M190 420Q185 -160 95 -300M-20 420Q-30 -120 -8 -270', { stroke: '#0f3a25', strokeWidth: 9, fill: 'none', strokeLinecap: 'round' }),
        path('M-178 -300Q-190 -560 0 -640Q190 -560 178 -300Q90 -238 0 -236Q-90 -238 -178 -300Z', { fill: '#2f8f5b', stroke: C.ink, strokeWidth: 8, strokeLinejoin: 'round' }),
        path('M0 -636Q-14 -440 0 -240M-120 -540Q-150 -420 -128 -290M120 -540Q150 -420 128 -290', { stroke: '#1b5f3c', strokeWidth: 8, fill: 'none', strokeLinecap: 'round' }),
        circle(-150, -300, 30, { fill: C.gold, stroke: C.ink, strokeWidth: 6 }), circle(150, -300, 30, { fill: C.gold, stroke: C.ink, strokeWidth: 6 }),
        path('M-126 -292Q0 -226 126 -292', { stroke: C.gold, strokeWidth: 9, fill: 'none', strokeDasharray: '16 8' }));
  }

  // simple bust of a person: hair style + clothes
  function person(o = {}) {
    const m = o.mouth || 'smile', talk = o.talk || 0, sk = o.skin || '#f6cfae';
    return path('M-190 330Q-190 160 -70 140L70 140Q190 160 190 330Z', { fill: o.cloth || '#3a4a62', stroke: C.ink, strokeWidth: 7 }) + (o.suit ?
      path('M-60 142L0 250L60 142Z', { fill: '#fff', stroke: C.ink, strokeWidth: 5 }) + path('M-14 172L14 172L22 270L0 300L-22 270Z', { fill: o.tie || C.red, stroke: C.ink, strokeWidth: 5 }) + path('M-62 142L-96 210L-34 300M62 142L96 210L34 300', { fill: 'none', stroke: C.ink, strokeWidth: 6, strokeLinejoin: 'round' })
      : path('M-54 144Q0 196 54 144', { fill: sk, stroke: C.ink, strokeWidth: 6 })) +
      rect(-34, 90, 68, 66, { fill: sk, stroke: 'none' }) + ellipse(-118, 14, 22, 30, { fill: sk, stroke: C.ink, strokeWidth: 6 }) + ellipse(118, 14, 22, 30, { fill: sk, stroke: C.ink, strokeWidth: 6 }) +
      path('M-116 -20Q-116 -130 0 -130Q116 -130 116 -20Q116 122 0 130Q-116 122 -116 -20Z', { fill: sk, stroke: C.ink, strokeWidth: 7 }) +
      (o.hair === 'cap' ? path('M-126 -40Q-130 -160 0 -164Q130 -160 126 -40Q0 -74 -126 -40Z', { fill: C.green, stroke: C.ink, strokeWidth: 7 }) + path('M-10 -66Q120 -78 196 -26Q110 -20 -6 -40Z', { fill: C.deep, stroke: C.ink, strokeWidth: 7, strokeLinejoin: 'round' })
        : path('M-122 -10Q-140 -150 -10 -160Q134 -160 122 -10Q112 -70 70 -92Q-10 -60 -86 -86Q-112 -60 -122 -10Z', { fill: o.hairCol || '#3b2f2a', stroke: C.ink, strokeWidth: 7, strokeLinejoin: 'round' })) +
      ellipse(-44, 6, 9, o.blink ? 2 : 14, { fill: C.ink }) + ellipse(44, 6, 9, o.blink ? 2 : 14, { fill: C.ink }) +
      path(o.worry ? 'M-66 -20L-28 -34M66 -20L28 -34' : 'M-66 -28Q-46 -40 -26 -30M66 -28Q46 -40 26 -30', { stroke: C.ink, strokeWidth: 7, fill: 'none', strokeLinecap: 'round' }) +
      path('M0 20Q12 38 -4 42', { stroke: '#c98d6a', strokeWidth: 6, fill: 'none', strokeLinecap: 'round' }) +
      (o.stache ? path('M-36 62Q0 40 36 62Q0 72 -36 62Z', { fill: o.hairCol || '#3b2f2a' }) : '') +
      ellipse(-74, 44, 18, 10, { fill: '#f19b94', opacity: 0.8 }) + ellipse(74, 44, 18, 10, { fill: '#f19b94', opacity: 0.8 }) +
      (talk > 0.05 ? ellipse(0, 86, 24, 5 + 17 * talk, { fill: '#7a2430', stroke: C.ink, strokeWidth: 5 }) : m === 'wobble' ? path('M-32 88Q-16 76 0 88T32 88', { stroke: C.ink, strokeWidth: 7, fill: 'none', strokeLinecap: 'round' })
        : path('M-30 80Q0 104 30 80', { stroke: C.ink, strokeWidth: 7, fill: 'none', strokeLinecap: 'round' }));
  }
  const check = (x, y, s, col = C.green) => path(`M${x - s * 0.5} ${y}L${x - s * 0.12} ${y + s * 0.4}L${x + s * 0.55} ${y - s * 0.45}`, { stroke: col, strokeWidth: s * 0.24, fill: 'none', strokeLinecap: 'round', strokeLinejoin: 'round' });
  const cross = (x, y, s, col = C.red) => path(`M${x - s * 0.45} ${y - s * 0.45}L${x + s * 0.45} ${y + s * 0.45}M${x + s * 0.45} ${y - s * 0.45}L${x - s * 0.45} ${y + s * 0.45}`, { stroke: col, strokeWidth: s * 0.24, strokeLinecap: 'round' });

  window.PROPS = { C, pop, fade, at, txt, math, sub, digits, defs, backdrop, credit, head, pill, electron, spinRing, arrow, photon, glove, hooded, person, check, cross };
})();
