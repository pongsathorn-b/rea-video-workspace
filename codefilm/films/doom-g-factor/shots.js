// One function per scene: SHOTS[i](t, scene) -> svg.  p(k) = the moment subtitle phrase k starts.
(function () {
  const { g, el, rect, circle, ellipse, line, path, poly, clamp, lerp, prog, ease, key, rng, noise1, fmt } = CF;
  const { C, pop, fade, at, txt, math, sub, digits, head, pill, electron, spinRing, arrow, photon, hooded, person, check, cross } = PROPS;
  const P = (s) => (k) => s.phrases[k].t;
  const talk = (t) => clamp(0.5 + 0.5 * Math.sin(t * 21) + 0.35 * Math.sin(t * 13.3));
  const blink = (t) => (t % 3.1) > 2.98;

  // 1 ---- the hooded villain writes 2.0024 twice
  const WR = { a0: -1.1, a1: 2.1 };
  function s1(t, s) {
    const p = P(s), B = [p(2) + 0.35, p(3) - 0.05];
    const ka = prog(t, WR.a0, WR.a1), kb = prog(t, B[0], B[1]);
    const one = digits('2.0024', 540, 640, 210), two = digits('2.0024', 540, 880, 210);
    const X0 = 540 - one.W / 2;
    const rev = (k, y, id) => `<clipPath id="${id}"><rect x="${X0 - 20}" y="${y - 200}" width="${fmt(k * (one.W + 40))}" height="260"/></clipPath>`;
    const pen = (k, y) => [X0 + k * one.W, y - 70 + 62 * Math.sin(k * 6 * Math.PI * 2)];
    let h;                                                       // where the chalk is
    if (t < WR.a1) h = pen(ka, 640);
    else if (t < B[0]) h = key(t, [[WR.a1, pen(1, 640)], [WR.a1 + 0.45, [900, 800]], [B[0] - 0.4, [900, 800]], [B[0], pen(0, 880)]]);
    else if (t < B[1]) h = pen(kb, 880);
    else h = key(t, [[B[1], pen(1, 880)], [B[1] + 0.6, [930, 1130]]]);
    const wrong = p(6), z = key(t, [[p(5), 1], [wrong + 0.1, 1.42]]), st = wrong + 0.75;
    const sh = t > st ? 16 * Math.exp(-(t - st) * 7) * Math.sin((t - st) * 70) : 0;
    const x4 = two.x(5), cx = lerp(540, x4 - 175, clamp((z - 1) / 0.42)), cy = lerp(850, 830, clamp((z - 1) / 0.42));
    const scr = prog(t, wrong + 0.15, wrong + 0.6);
    const red = clamp((t - wrong - 0.1) / 0.2), n4 = (i) => (i === 5 && red > 0 ? CF.mix('#f7f5ea', C.red, red) : '#f7f5ea');
    const boardArt = rect(60, 380, 960, 900, { rx: 16, fill: '#7a5230', stroke: C.ink, strokeWidth: 8 }) + rect(92, 412, 896, 836, { rx: 6, fill: C.board, stroke: C.ink, strokeWidth: 5 }) +
      g({ opacity: 0.2, filter: 'url(#chalk)' }, math(300, 476, 46, 'ψ → e^{iθ}ψ'.replace('^{iθ}', '<tspan dy="-16" font-size="30">iθ</tspan><tspan dy="16">​</tspan>'), {}), math(760, 486, 48, 'μ = −g (e/2m) S'), circle(220, 1080, 76, { fill: 'none', stroke: C.cream, strokeWidth: 5 }), ellipse(220, 1080, 130, 38, { fill: 'none', stroke: C.cream, strokeWidth: 4 }), path('M640 1130q40 -70 80 0t80 0t80 0', { fill: 'none', stroke: C.cream, strokeWidth: 5 }));
    const d1 = digits('2.0024', 540, 640, 210, { fill: '#f7f5ea', w: 500 }).svg, d2 = digits('2.0024', 540, 880, 210, { color: n4, w: 500 }).svg;
    const twice = pop(t, p(3) + 0.05);
    const world = `<defs>${rev(ka, 640, 'w1')}${rev(kb, 880, 'w2')}</defs>` + boardArt +
      g({ filter: 'url(#chalk)' }, g({ clipPath: 'url(#w1)' }, d1), g({ clipPath: 'url(#w2)' }, d2),
        t > p(3) ? path(`M${X0} 672H${X0 + one.W * ease.outCubic(prog(t, p(3), p(3) + 0.3))}M${X0} 912H${X0 + one.W * ease.outCubic(prog(t, p(3) + 0.12, p(3) + 0.42))}`, { stroke: C.gold, strokeWidth: 9 }) : '') +
      at(930, 450, twice * (1 - prog(t, p(5), p(5) + 0.3)), circle(0, 0, 76, { fill: C.gold, stroke: C.ink, strokeWidth: 7 }) + txt(0, 26, 74, '×2', { fill: C.ink })) +
      (scr > 0 ? path(`M${x4 + 88} 800C${x4 + 90} 690 ${x4 - 88} 680 ${x4 - 92} 810C${x4 - 92} 950 ${x4 + 100} 950 ${x4 + 96} 800C${x4 + 90} 700 ${x4 - 60} 690 ${x4 - 80} 760`, { fill: 'none', stroke: C.red, strokeWidth: 14, strokeLinecap: 'round', strokeDasharray: `${fmt(scr * 100)} 200` }).replace('<path', '<path pathLength="100"') : '');
    const away = ease.inCubic(prog(t, p(5), wrong - 0.3));        // the villain leaves the frame as the camera moves in
    const villain = away >= 1 ? '' : hooded(300, 1570 + 1000 * away, h[0], h[1] + 1000 * away, Math.sin(t * 2) * 4);
    const cam = `translate(${fmt(540 + sh)} 850) scale(${fmt(z)}) translate(${fmt(-cx)} ${fmt(-cy)})`;
    const stamp = prog(t, st - 0.14, st);
    return `<clipPath id="win"><rect x="0" y="372" width="1080" height="990"/></clipPath>` + g({ clipPath: 'url(#win)' }, g({ transform: cam }, world)) + g({ transform: cam }, villain) +
      txt(540, 300, 88, t < p(4) ? 'Doom เขียนเลขนี้ทำไม?' : t < wrong ? 'ก็แค่เลขธรรมดา?' : 'ผิดตรงไหน?', { out: 14, fill: t < wrong ? C.cream : C.red }) +
      (stamp > 0 ? at(300, 1130, lerp(2.6, 1, ease.inCubic(stamp)), rect(-190, -98, 380, 196, { rx: 22, fill: '#2a0f0e', stroke: C.red, strokeWidth: 14 }) + txt(0, 48, 138, 'ผิด!', { fill: C.red }), { r: -9, op: stamp }) : '') +
      g({ opacity: 1 - prog(t, p(2), p(2) + 0.4) }, pill(540, 1590, 34, 'มีสปอยล์เล็กน้อย', { st: C.gold, wd: 330 }) );
  }

  // 2 ---- what g is, then 2.0023 vs 2.0024
  function s2(t, s) {
    const p = P(s), out = prog(t, p(3) - 0.15, p(3) + 0.25), y = 700;
    const a = pop(t, p(0) + 0.1, 0.45), fld = fade(t, p(1) + 1.1, 0.7), spn = fade(t, p(2), 0.4), pulse = 1 + 0.05 * Math.sin(t * 5) * fld;
    let field = '';
    for (const sx of [-1, 1]) for (const [w, h] of [[170, 190], [270, 270], [380, 330]])
      field += path(`M${540 + sx * 14} ${y - 130}C${540 + sx * w * 0.5} ${y - h * 1.35} ${540 + sx * w * 1.25} ${y - h * 0.6} ${540 + sx * w * 1.1} ${y}C${540 + sx * w * 1.25} ${y + h * 0.6} ${540 + sx * w * 0.5} ${y + h * 1.35} ${540 + sx * 14} ${y + 130}`,
        { fill: 'none', stroke: C.cyan, strokeWidth: 7, strokeOpacity: 0.75 - w / 900, strokeDasharray: '26 20', strokeDashoffset: fmt(-t * 90), strokeLinecap: 'round' });
    const ph = t * 0.55;
    const partA = g({ opacity: 1 - out, transform: `translate(540 ${y}) scale(${fmt(1 - out * 0.3)}) translate(-540 ${-y})` },
      g({ opacity: fld, transform: `translate(540 ${y}) scale(${pulse.toFixed(4)}) translate(-540 ${-y})` }, field),
      at(0, 0, 1, spn > 0 ? g({ opacity: spn }, spinRing(540, y, 215, 62, ph, C.green, 20, 'back')) : ''),
      at(540, y, a, g({ opacity: fld }, arrow(0, 140, 0, -245, C.red, 22)) + electron(0, 0, 132, { look: [Math.sin(t * 1.1) * 0.6, 0], blink: blink(t) })),
      spn > 0 ? g({ opacity: spn }, spinRing(540, y, 215, 62, ph, C.green, 20, 'front')) : '',
      g({ opacity: fld }, txt(620, y - 215, 56, 'N', { fill: C.red, out: 10 }), txt(470, y + 235, 56, 'S', { fill: C.cyan, out: 10 })),
      t < p(1) + 0.9 ? at(540, y + 260, fade(t, p(0) + 0.5) * (1 - prog(t, p(1) + 0.6, p(1) + 0.9)), txt(0, 0, 54, 'อิเล็กตรอน', { fill: C.gold, out: 10 })) : '',
      at(540, 1185, pop(t, p(1) + 1.5), rect(-430, -92, 860, 176, { rx: 32, fill: C.card, stroke: C.green, strokeWidth: 5 }) +
        el('text', { x: 0, y: 24, fontFamily: 'Kanit', fontWeight: 600, fontSize: 56, textAnchor: 'middle', fill: C.cream, 'xml:space': 'preserve' },
          `<tspan font-family="Stix" font-size="84" fill="${C.gold}">g</tspan> = <tspan fill="${C.red}">แรงแม่เหล็ก</tspan> <tspan fill="${C.grey}">เทียบกับ</tspan> <tspan fill="${C.green}">สปิน</tspan>`)));
    const q = p(3), cut = q + 0.85, kc = prog(t, cut, cut + 0.2), sz = 84;
    const real = '2.00231930436';
    const dr = digits(real, 540, 560, sz + 24, { show: prog(t, q, q + 0.6) * 14, color: (i) => (i < 6 ? C.gold : C.cream), op: (i) => (i < 6 ? 1 : 1 - 0.68 * kc) });
    const cutx = (dr.x(5) + dr.x(6)) / 2;
    const partB = out <= 0 ? '' : g({ opacity: out },
      txt(540, 445, 50, 'ค่าที่วัดได้จริง', { fill: C.grey, w: 500 }), dr.svg,
      kc > 0 ? line(cutx, 465, cutx, 465 + 125 * kc, { stroke: C.red, strokeWidth: 7, strokeDasharray: '16 12' }) + txt(cutx + 16, 640, 38, 'ปัดทศนิยม 4 ตำแหน่ง', { fill: C.red, w: 500, a: 'start', op: kc }) : '',
      at(540, 830, pop(t, cut + 0.25), rect(-430, -115, 860, 220, { rx: 36, fill: C.card, stroke: C.green, strokeWidth: 7 }) + txt(-395, -62, 34, 'ค่าจริง', { a: 'start', fill: C.green, w: 500 }) + digits('2.0023', -10, 66, 150, { color: (i) => (i > 3 ? C.green : C.cream) }).svg + check(345, 6, 88)),
      at(540, 1105, pop(t, cut + 0.95), rect(-430, -115, 860, 220, { rx: 36, fill: '#2a1412', stroke: C.red, strokeWidth: 7 }) + txt(-395, -62, 34, 'ของ Doom', { a: 'start', fill: C.red, w: 500 }) + digits('2.0024', -10, 66, 150, { color: (i) => (i > 3 ? C.red : C.cream) }).svg + cross(345, 0, 88)));
    return head(t, s.start + 0.05, t < p(3) ? 'ค่า g คืออะไร?' : 'ต้องเป็น 2.0023') + partA + partB;
  }

  // 3 ---- Dirac says exactly 2
  function s3(t, s) {
    const p = P(s), b = pop(t, p(2) - 0.05), nl = fade(t, p(2) + 0.5, 0.5), y = 1170;
    let ticks = '';
    for (let i = 0; i <= 10; i++) ticks += line(150 + i * 78, y - (i % 5 ? 16 : 30), 150 + i * 78, y + (i % 5 ? 16 : 30), { stroke: C.grey, strokeWidth: 6, strokeLinecap: 'round' });
    const drop = ease.outElastic(prog(t, p(2) + 0.75, p(2) + 1.5));
    return head(t, s.start + 0.05, 'ปี 1928', { s: 110, fill: C.gold }) +
      at(320, 700, pop(t, p(0) + 0.2, 0.45), circle(0, 60, 270, { fill: '#1e4a39', stroke: C.green, strokeWidth: 6 }) + `<clipPath id="bust"><circle cx="0" cy="60" r="267"/></clipPath>` + g({ clipPath: 'url(#bust)' }, g({ transform: `translate(0 ${fmt(18 + 4 * Math.sin(t * 3))})` }, person({ suit: true, cloth: '#4c4a5e', tie: '#8b3a4a', hairCol: '#4a3a30', stache: true, blink: blink(t + 1), talk: t > p(1) && t < p(2) + 1.8 ? talk(t) : 0 })))) +
      at(800, 800, fade(t, p(1)), txt(0, 0, 76, 'Paul Dirac', { out: 10 }) + txt(0, 64, 42, 'รวมควอนตัม', { fill: C.grey, w: 500 }) + txt(0, 118, 42, 'กับสัมพัทธภาพพิเศษ', { fill: C.grey, w: 500 })) +
      at(600, 560, b, path('M20 40L-60 110L60 96Z', { fill: C.cream, stroke: C.ink, strokeWidth: 7 }) + rect(0, -130, 420, 250, { rx: 60, fill: C.cream, stroke: C.ink, strokeWidth: 7 }) + path('M22 48L-42 100L66 92Z', { fill: C.cream }) + math(210, 40, 150, 'g = 2', { fill: C.ink })) +
      (nl > 0 ? g({ opacity: nl }, line(130, y, 950, y, { stroke: C.grey, strokeWidth: 8, strokeLinecap: 'round' }), ticks, txt(150, y + 90, 46, '1.9', { fill: C.grey }), txt(540, y + 96, 60, '2.0', { fill: C.gold }), txt(930, y + 90, 46, '2.1', { fill: C.grey }),
        t > p(2) + 0.7 ? g({ transform: `translate(540 ${fmt(y - 40 - (1 - drop) * 170)})`, opacity: prog(t, p(2) + 0.7, p(2) + 0.85) }, path('M0 40C-10 0 -52 -20 -52 -62A52 52 0 1 1 52 -62C52 -20 10 0 0 40Z', { fill: C.red, stroke: C.ink, strokeWidth: 7 }), circle(0, -62, 20, { fill: C.cream })) : '',
        ) : '');
  }

  // 4 ---- the vacuum is busy; Schwinger; the headstone
  const PAIRS = (() => { const r = rng(21); return Array.from({ length: 26 }, () => ({ x: 130 + r() * 820, y: 440 + r() * 600, per: 0.9 + r() * 0.9, off: r() * 2, a: r() * 6.28, c: r() })); })();
  const STARS = (() => { const r = rng(8); return Array.from({ length: 60 }, () => [r() * 960 + 60, 390 + r() * 480, 1.5 + r() * 2.5, r() * 6]); })();
  function s4(t, s) {
    const p = P(s), sw = prog(t, p(3) - 0.2, p(3) + 0.15);
    let A = '', B = '';
    if (sw < 1) {
      const on = fade(t, p(0) + 0.75, 0.5), ex = 540, ey = 740;
      const vac = PAIRS.map((q) => {
        const k = ((t + q.off) % q.per) / q.per, d = 34 * Math.sin(Math.PI * k), a = Math.sin(Math.PI * k) * on;
        if (Math.hypot(q.x - ex, q.y - ey) < 190) return '';
        return g({ opacity: a.toFixed(3) }, circle(q.x + d * Math.cos(q.a), q.y + d * Math.sin(q.a), 11, { fill: C.cyan }), circle(q.x - d * Math.cos(q.a), q.y - d * Math.sin(q.a), 11, { fill: C.violet }));
      }).join('');
      let ph = '';
      if (t > p(1) + 0.4) for (let k = 0; k < 3; k++) {
        const per = 1.5, u = ((t - p(1) - 0.4 + k * 0.5) / per), c = Math.floor(u), f = u - c, ang = (c * 2.4 + k * 2.09) % 6.283;
        const loop = (v) => { const R = 118, th = v * Math.PI * 2; return [ex + Math.cos(ang) * (110 + R * (1 - Math.cos(th))) - Math.sin(ang) * R * 0.95 * Math.sin(th), ey + Math.sin(ang) * (110 + R * (1 - Math.cos(th))) * 0.92 + Math.cos(ang) * R * 0.95 * Math.sin(th)]; };
        if (u < 0 || (c === 0 && k > 0 && f < k / 3)) continue;
        ph += photon(loop, clamp(f * 1.5 - 0.5), clamp(f * 1.5), t * 0.6, 17, 13, C.cyan, 9, Math.sin(Math.PI * clamp(f, 0.02, 0.98)) ** 0.4);
      }
      const push = ease.inOutCubic(prog(t, p(2) + 0.3, p(2) + 1.6)), gv = (2 + 0.00232 * push).toFixed(5);
      const wob = t > p(1) ? 7 : 2;
      A = g({ opacity: 1 - sw }, head(t, s.start + 0.05, t < p(2) ? '“ที่ว่าง” ไม่ว่าง' : 'g ถูกดันให้เกิน 2'), rect(90, 390, 900, 700, { rx: 44, fill: '#050c14', stroke: C.cyan, strokeOpacity: 0.55, strokeWidth: 5 }), vac, ph,
        electron(ex + wob * noise1(t * 6, 3), ey + wob * noise1(t * 6, 9), 100, { mouth: t > p(1) + 0.4 ? 'o' : 'smile', look: [noise1(t * 2, 4), noise1(t * 2, 5)], blink: blink(t) }),
        t > p(1) + 1.2 ? txt(540, 1055, 42, '~ โฟตอนเสมือน ~', { fill: C.cyan, w: 500, out: 12, op: fade(t, p(1) + 1.2) }) : '',
        at(540, 1225, pop(t, p(2) - 0.05), rect(-400, -92, 800, 184, { rx: 34, fill: C.card, stroke: C.gold, strokeWidth: 6 }) + math(-300, 34, 110, 'g', { fill: C.gold }) + txt(-228, 34, 80, '=') + digits(gv, 90, 42, 122, { color: (i) => (i > 3 && push > 0.02 ? C.gold : C.cream) }).svg));
    }
    if (sw > 0) {
      const zoom = key(t, [[p(5) - 0.2, 1], [p(5) + 1.2, 1.14]]), gl = fade(t, p(5) + 0.6, 0.6), f = pop(t, p(4) - 0.1);
      const tomb = path('M250 1230V820Q250 660 540 650Q830 660 830 820V1230Z', { fill: 'url(#stone)', stroke: C.ink, strokeWidth: 9 }) + path('M284 1230V834Q284 694 540 684Q796 694 796 834V1230', { fill: 'none', stroke: '#5f6c72', strokeWidth: 6 }) +
        (gl > 0 ? circle(540, 830, 190, { fill: 'url(#glowGold)', opacity: gl * (0.8 + 0.2 * Math.sin(t * 6)) }) : '') +
        math(540, 806, 96, 'α', { fill: gl > 0.4 ? '#fff3cf' : '#333d42' }) + line(470, 830, 610, 830, { stroke: gl > 0.4 ? '#fff3cf' : '#333d42', strokeWidth: 8 }) + math(540, 918, 96, '2π', { fill: gl > 0.4 ? '#fff3cf' : '#333d42' }) +
        txt(540, 1030, 48, 'JULIAN SCHWINGER', { fill: '#333d42' }) + txt(540, 1096, 42, '1918 – 1994', { fill: '#4b565b', w: 500 });
      B = g({ opacity: sw }, head(t, p(3), 'ปี 1948', { s: 110, fill: C.gold }),
        `<clipPath id="nt"><rect x="60" y="380" width="960" height="930" rx="44"/></clipPath>`, g({ clipPath: 'url(#nt)' }, g({ transform: `translate(540 900) scale(${fmt(zoom)}) translate(-540 -900)` },
          rect(0, 340, 1080, 1000, { fill: 'url(#night)' }), STARS.map(([x, y, r, q]) => circle(x, y, r, { fill: '#fff', opacity: 0.5 + 0.4 * Math.sin(t * 2 + q) })).join(''), circle(880, 500, 58, { fill: '#fff4cf' }), circle(856, 486, 52, { fill: '#15294a' }),
          path('M0 1180Q270 1120 540 1170T1080 1150V1400H0Z', { fill: '#1f4d3a' }), tomb, path('M0 1240Q200 1200 420 1236T820 1226T1080 1240V1400H0Z', { fill: '#2c6a4d', stroke: C.ink, strokeWidth: 6 }))),
        rect(60, 380, 960, 930, { rx: 44, fill: 'none', stroke: C.gold, strokeWidth: 5, strokeOpacity: 0.7 }),
        at(540, 520, f * (1 - prog(t, p(5) - 0.1, p(5) + 0.2)), rect(-420, -90, 840, 176, { rx: 32, fill: C.card, stroke: C.gold, strokeWidth: 6 }) + el('text', { x: 0, y: 26, fontFamily: 'Stix, Kanit', fontSize: 74, textAnchor: 'middle', fill: C.cream, 'xml:space': 'preserve' }, `(g − 2) / 2 ≈ <tspan fill="${C.gold}">α / 2π</tspan>`)));
    }
    return A + B;
  }

  // 5 ---- Penning trap
  function s5(t, s) {
    const p = P(s), cx = 430, cy = 740, frq = fade(t, p(3) - 0.1, 0.35), spin = fade(t, p(4) - 0.05, 0.35), num = prog(t, p(5) - 0.15, p(5) + 0.2);
    const cold = ease.inOutCubic(prog(t, p(2) + 0.2, p(2) + 1.4));
    const ang = 2 * Math.PI * (t - s.start) * 0.62, ox = cx + 118 * Math.cos(ang), oy = cy + 40 * Math.sin(ang);
    const field = [-210, -105, 0, 105, 210].map((d) => line(cx + d, 440, cx + d, 1040, { stroke: C.cyan, strokeWidth: 6, strokeOpacity: 0.32, strokeDasharray: '24 18', strokeDashoffset: fmt(t * 60), strokeLinecap: 'round' })).join('');
    const cap = (sg) => path(`M${cx - 200} ${cy + sg * 270}Q${cx} ${cy + sg * 90} ${cx + 200} ${cy + sg * 270}Z`, { fill: 'url(#copper)', stroke: C.ink, strokeWidth: 8, strokeLinejoin: 'round' });
    const ring = (sg) => path(`M${cx + sg * 320} ${cy - 130}Q${cx + sg * 130} ${cy} ${cx + sg * 320} ${cy + 130}Z`, { fill: 'url(#copper)', stroke: C.ink, strokeWidth: 8, strokeLinejoin: 'round' });
    const lean = 24, sa = 2 * Math.PI * (t - s.start) * 0.72, tip = [40 * Math.cos(sa), -124 + 12 * Math.sin(sa)];
    const e = g({ transform: `translate(${fmt(ox)} ${fmt(oy)})` }, spin > 0 ? g({ opacity: spin }, ellipse(0, -124, 40, 12, { fill: 'none', stroke: C.green, strokeWidth: 5 }), arrow(-tip[0] * 0.5, 74, tip[0], tip[1], C.green, 14)) : '', electron(0, 0, 46, { mouth: t < p(2) ? 'o' : 'flat', blink: blink(t) }));
    const thermo = at(860, 700, pop(t, p(2) - 0.05), rect(-34, -250, 68, 430, { rx: 34, fill: '#0b1512', stroke: C.cream, strokeWidth: 7 }) + circle(0, 205, 62, { fill: CF.mix('#ff5a4f', '#6fd3ff', cold), stroke: C.cream, strokeWidth: 7 }) + rect(-17, lerp(-190, 130, cold), 34, 330 - lerp(0, 320, cold) + 20, { rx: 14, fill: CF.mix('#ff5a4f', '#6fd3ff', cold) }) +
      [0, 1, 2, 3].map((i) => line(46, -180 + i * 100, 76, -180 + i * 100, { stroke: C.grey, strokeWidth: 6 })).join('') + txt(0, 335, 60, cold > 0.97 ? '~0.05 K' : `${Math.round(lerp(300, 0, cold))} K`, { fill: cold > 0.9 ? C.cyan : C.cream, out: 10 }));
    const flakes = cold > 0.5 ? [[150, 480], [690, 520], [170, 1000], [700, 980]].map(([x, y], i) => at(x, y, (cold - 0.5) * 2, [0, 60, 120].map((r) => line(-26, 0, 26, 0, { stroke: '#d8f4ff', strokeWidth: 6, strokeLinecap: 'round', transform: `rotate(${r})` })).join(''), { r: t * 20 + i * 30, op: 0.8 })).join('') : '';
    const dial = (x, col, lab, thai, hz, k) => at(x, 1190, k, circle(0, 0, 92, { fill: C.card, stroke: col, strokeWidth: 9 }) + [...Array(12)].map((_, i) => line(0, -76, 0, -64, { stroke: C.grey, strokeWidth: 5, transform: `rotate(${i * 30})` })).join('') + g({ transform: `rotate(${fmt(((t - p(3)) * hz * 360) % 360)})` }, line(0, 0, 0, -60, { stroke: col, strokeWidth: 11, strokeLinecap: 'round' })) + circle(0, 0, 11, { fill: C.cream }) +
      math(118, -4, 76, `f<tspan font-size="44" dy="16">${lab}</tspan>`, { a: 'start', fill: col }) + txt(118, 62, 40, thai, { a: 'start', w: 500 }));
    const trap = g({ opacity: 1 - 0.9 * num, transform: `translate(${fmt(540 - 540)} 0)` }, field, cap(-1), cap(1), g({ opacity: 0.85 }, ring(-1), ring(1)), frq > 0 ? ellipse(cx, cy, 118, 40, { fill: 'none', stroke: C.gold, strokeWidth: 6, strokeDasharray: '12 12', opacity: frq }) : '', e, thermo, flakes,
      t > p(1) - 0.1 ? txt(cx, 1072, 44, 'Penning trap', { fill: C.grey, w: 500, op: fade(t, p(1)) * (1 - frq * 0) }) : '');
    const dials = g({ opacity: 1 - num }, dial(200, C.gold, 'c', 'วิ่งวน', 0.62, pop(t, p(3) - 0.05)), dial(640, C.green, 's', 'สปินควง', 0.72, pop(t, p(4) - 0.05)));
    let N = '';
    if (num > 0) {
      const str = '2.002319304361', q = p(5) + 0.1;
      const d = digits(str, 540, 780, 112, { show: prog(t, q, q + 1.3) * 15, color: (i) => (i > 1 ? C.gold : C.cream) });
      const w0 = d.x(2) - 34, w1 = d.x(13) + 34, br = prog(t, q + 1.0, q + 1.35);
      N = g({ opacity: num }, circle(540, 740, 460, { fill: 'url(#glowGold)', opacity: 0.35 }), math(540, 560, 72, `(g − 2)/2 = (f<tspan font-size="44" dy="14">s</tspan><tspan dy="-14"> − f</tspan><tspan font-size="44" dy="14">c</tspan><tspan dy="-14">) / f</tspan><tspan font-size="44" dy="14">c</tspan>`, { fill: C.cream }), d.svg,
        br > 0 ? path(`M${w0} 830V860H${lerp(w0, w1, br)}V830`, { fill: 'none', stroke: C.green, strokeWidth: 8, strokeLinejoin: 'round' }) + txt((w0 + w1) / 2, 940, 64, '12 ตำแหน่ง', { fill: C.green, op: br, out: 10 }) : '');
    }
    return head(t, s.start + 0.05, t < p(1) - 0.05 ? 'วัดยังไง?' : t < p(3) - 0.1 ? 'ขังอิเล็กตรอน 1 ตัว' : t < p(5) - 0.1 ? 'เทียบ 2 ความถี่' : 'แม่นสุดขีด') + trap + dials + N;
  }

  // 6 ---- how wrong is it?
  const RATIO = (2.0024 - 2.00231930436092) / 3.6e-13;             // 2.24e8
  const comma = (n) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  function s6(t, s) {
    const p = P(s), b = prog(t, p(2) - 0.15, p(2) + 0.15), z = p(3), go = ease.inOutCubic(prog(t, p(2) + 0.85, z + 0.55));
    const imp = t > z + 0.55 ? 14 * Math.exp(-(t - z - 0.55) * 7) * Math.sin((t - z - 0.55) * 65) : 0;
    const A = b >= 1 ? '' : g({ opacity: 1 - b },
      digits('2.0024', 540, 580, 150, { color: (i) => (i > 3 ? C.red : C.cream) }).svg, txt(180, 700, 100, '−', { fill: C.grey }), digits('2.00232', 540, 740, 150, { color: (i) => (i > 3 ? C.green : C.cream), show: prog(t, p(0) + 0.2, p(0) + 0.7) * 8 }).svg,
      line(170, 800, 910 * prog(t, p(0) + 0.7, p(0) + 1) + 170 * (1 - prog(t, p(0) + 0.7, p(0) + 1)), 800, { stroke: C.grey, strokeWidth: 8, strokeLinecap: 'round' }),
      at(540, 990, pop(t, p(0) + 0.95), digits('0.00008', 0, 0, 190, { fill: C.gold }).svg),
      at(540, 1150, pop(t, p(1)), txt(0, 0, 60, 'นิดเดียวเอง... จริงเหรอ?', { fill: C.cream, out: 10 })));
    const x0 = 150, x1 = 930, y = 960, xc = lerp(x0, x1, go);
    const B = b <= 0 ? '' : g({ opacity: b, transform: `translate(${fmt(imp)} 0)` },
      at(540, 500, pop(t, p(2)), rect(-440, -92, 880, 190, { rx: 34, fill: C.card, stroke: C.green, strokeWidth: 6 }) + circle(-370, 4, 11, { fill: C.green }) + txt(-320, -14, 46, 'ถ้าการทดลองคลาดเคลื่อน', { a: 'start', w: 500 }) + txt(-320, 58, 60, 'แค่ 1 มิลลิเมตร', { a: 'start', fill: C.green })),
      txt(540, 730, 46, 'เลขของ Doom พลาดไปไกล', { w: 500, op: fade(t, p(2) + 0.7) }), at(540, 860, fade(t, p(2) + 0.7), txt(0, 0, 130, `${Math.round(go * RATIO / 1e6)} กิโลเมตร`, { fill: C.red, out: 14 })),
      g({ opacity: fade(t, p(2) + 0.7) }, rect(100, y - 26, 880, 76, { rx: 38, fill: '#26302c', stroke: C.ink, strokeWidth: 6 }), line(130, y + 12, 950, y + 12, { stroke: C.gold, strokeWidth: 6, strokeDasharray: '40 28' }),
        rect(100, y - 26, Math.max(0, xc - 100), 76, { rx: 38, fill: C.red, opacity: 0.35 }),
        g({ transform: `translate(${fmt(xc)} ${fmt(y + 4 + Math.sin(t * 30) * 2)})` }, path('M-78 0V-34Q-76 -50 -58 -52L-30 -84Q-24 -92 -10 -92H26Q40 -92 46 -82L62 -52Q80 -48 80 -30V0Z', { fill: C.deep, stroke: C.ink, strokeWidth: 6, strokeLinejoin: 'round' }), path('M-40 -54L-20 -78H4V-54ZM16 -54V-78H28Q34 -78 38 -70L46 -54Z', { fill: '#cdeefb', stroke: C.ink, strokeWidth: 4 }), circle(-42, 2, 19, { fill: '#222', stroke: C.cream, strokeWidth: 6 }), circle(42, 2, 19, { fill: '#222', stroke: C.cream, strokeWidth: 6 })),
        txt(150, y + 104, 36, 'กรุงเทพฯ', { fill: C.grey, w: 500 }), txt(880, y + 104, 36, 'เลยหัวหินไปอีก', { fill: C.grey, w: 500, op: prog(t, z + 0.2, z + 0.5) })),
      at(540, 1230, lerp(2, 1, ease.inCubic(prog(t, z + 0.4, z + 0.55))), circle(0, -30, 420, { fill: 'url(#glowRed)', opacity: 0.6 }) + txt(0, 10, 132, `×${comma(RATIO / 1e6)},000,000`, { fill: C.gold, out: 18 }), { op: prog(t, z + 0.4, z + 0.52) }));
    return head(t, s.start + 0.05, t < p(2) ? 'เพี้ยนแค่นี้เอง?' : 'ผิดระดับจักรวาล', { fill: t < p(2) ? C.cream : C.red }) + A + B;
  }

  // 7 ---- two readings
  function molecule(x, y, br, t) {
    const d = br * 90, w = br * 8 * Math.sin(t * 30);
    const H = (sx) => { const hx = sx * (120 + d), hy = 78 + d * 0.6; return (br < 0.55 ? line(0, 0, hx, hy, { stroke: C.cream, strokeWidth: 20 * (1 - br), strokeLinecap: 'round' }) : line(sx * 46, 30, sx * 76, 50, { stroke: C.red, strokeWidth: 10, strokeLinecap: 'round' })) + circle(hx + w, hy, 46, { fill: C.cream, stroke: C.ink, strokeWidth: 7 }) + txt(hx + w, hy + 18, 48, 'H', { fill: C.ink }); };
    return g({ transform: `translate(${x + w} ${y})` }, H(-1), H(1), circle(0, 0, 74, { fill: C.red, stroke: C.ink, strokeWidth: 7 }), txt(0, 24, 68, 'O', { fill: '#fff' }));
  }
  function sun(x, y, r, weird, t) {
    let d = ''; for (let i = 0; i <= 72; i++) { const a = (i / 72) * 2 * Math.PI, R = r * (1.16 + 0.09 * Math.sin(a * 12 + t * 3) + weird * 0.28 * noise1(a * 3 + t * 3, 2) * Math.sin(a / 2) ** 2); d += `${i ? 'L' : 'M'}${fmt(x + R * Math.cos(a))} ${fmt(y + R * Math.sin(a))}`; }
    return circle(x, y, r * 2, { fill: weird > 0.5 ? 'url(#glowViolet)' : 'url(#glowGold)' }) + path(d + 'Z', { fill: CF.mix('#ff9f43', '#8b5cf6', weird) }) + circle(x, y, r, { fill: CF.mix('#ffd166', '#c9b0ff', weird), stroke: C.ink, strokeWidth: 7 }) +
      (weird > 0.5 ? path(`M${x - 44} ${y - 28}l28 24m0 -24l-28 24M${x + 16} ${y - 28}l28 24m0 -24l-28 24`, { stroke: C.ink, strokeWidth: 8, strokeLinecap: 'round' }) + ellipse(x, y + 34, 18, 22, { fill: C.ink }) : circle(x - 30, y - 12, 9, { fill: C.ink }) + circle(x + 30, y - 12, 9, { fill: C.ink }) + path(`M${x - 24} ${y + 20}Q${x} ${y + 42} ${x + 24} ${y + 20}`, { stroke: C.ink, strokeWidth: 7, fill: 'none', strokeLinecap: 'round' }));
  }
  const FP = (x, y, s, k) => g({ transform: `translate(${x} ${y}) scale(${s})`, opacity: k }, [18, 34, 50, 66, 82].map((r, i) => path(`M${-r * 0.72} ${r * 0.95}Q${-r} ${r * 0.2} ${-r * 0.8} ${-r * 0.5}A${r * 0.85} ${r * 0.95} 0 0 1 ${r * 0.8} ${-r * 0.5}Q${r} ${r * 0.2} ${r * 0.72} ${r * 0.95}`, { fill: 'none', stroke: C.violet, strokeWidth: 8, strokeLinecap: 'round', strokeDasharray: i % 2 ? '58 5 40 5' : '30 5 70 5' }).replace('<path', '<path pathLength="100"')).join(''));
  function s7(t, s) {
    const p = P(s), a = prog(t, p(1) - 0.2, p(1) + 0.1), b = prog(t, p(4) - 0.2, p(4) + 0.1), c = prog(t, p(7) - 0.15, p(7) + 0.15);
    let out = '';
    if (a < 1) out += g({ opacity: 1 - a }, head(t, s.start + 0.05, 'ถ้าหนังจงใจล่ะ?'), circle(540, 800, 330, { fill: 'url(#glowGreen)' }), [0, 1, 2, 3, 4].map((i) => ellipse(540, 800, 130 + i * 48, 170 + i * 48, { fill: 'none', stroke: C.green, strokeOpacity: 0.85 - i * 0.16, strokeWidth: 9, strokeDasharray: `${90 + i * 30} 34`, transform: `rotate(${fmt(t * (50 - i * 16))} 540 800)` })).join(''), at(540, 800, pop(t, p(0)), txt(0, 88, 250, '?', { fill: C.gold, out: 18 })));
    if (a > 0 && b < 1) {
      const k = ease.inOutCubic(prog(t, p(1) + 1.2, p(1) + 2.6)), w = ease.inOutCubic(prog(t, p(3), p(3) + 0.7)), xx = pop(t, p(3) + 1.15);
      out += g({ opacity: a * (1 - b) }, head(t, p(1) - 0.1, 'ทฤษฎี 1: แรงเปลี่ยน'),
        rect(90, 390, 900, 330, { rx: 40, fill: C.card, stroke: C.green, strokeWidth: 6 }), txt(540, 458, 42, 'ความแรงแม่เหล็กไฟฟ้า (α)', { fill: C.grey, w: 500 }), txt(330, 600, 110, '1/137', { fill: C.cream }), arrow(490, 562, 590, 562, C.gold, 16), txt(750, 600, 110, `1/${Math.round(lerp(137, 132, k))}`, { fill: k > 0.05 ? C.gold : C.cream }), txt(540, 684, 46, `แรงขึ้น ~${(3.5 * k).toFixed(1)}%`, { fill: C.gold, op: fade(t, p(1) + 1.2) }),
        rect(90, 760, 435, 480, { rx: 40, fill: '#0a1a24', stroke: C.cyan, strokeOpacity: 0.6, strokeWidth: 5 }), rect(555, 760, 435, 480, { rx: 40, fill: '#0b0c22', stroke: C.violet, strokeOpacity: 0.7, strokeWidth: 5 }),
        molecule(307, 940, w * 0.62, t), sun(772, 975, 105, w, t), txt(307, 1200, 48, 'เคมี', {}), txt(772, 1200, 48, 'ดวงดาว', {}),
        xx > 0 ? at(540, 1100, xx, rect(-400, -90, 800, 180, { rx: 28, fill: '#2a0f0e', stroke: C.red, strokeWidth: 12 }) + txt(0, 30, 78, 'แต่ในหนังดูปกติ!', { fill: C.red }), { r: -5 }) : '');
    }
    if (b > 0 && c < 1) {
      const hid = fade(t, p(5) + 0.5, 0.6), n = p(6);
      const bld = [[120, 210, 330], [270, 150, 250], [400, 190, 400], [800, 160, 300], [640, 170, 230]];
      out += g({ opacity: b * (1 - c) }, head(t, p(4) - 0.1, 'ทฤษฎี 2: มีของซ่อนอยู่'), `<clipPath id="cty"><rect x="70" y="400" width="940" height="820" rx="44"/></clipPath>`,
        g({ clipPath: 'url(#cty)' }, rect(70, 400, 940, 820, { fill: 'url(#day)' }), sun(850, 540, 66, 0, t), [[200, 520], [560, 470]].map(([x, y], i) => g({ transform: `translate(${fmt(x + ((t * 14) % 60) + i * 20)} ${y})` }, path('M-70 20Q-80 -20 -36 -20Q-20 -56 20 -40Q66 -46 66 0Q90 20 60 26H-60Z', { fill: '#fff', opacity: 0.95 }))).join(''),
          bld.map(([x, w, h], i) => rect(x, 1110 - h, w, h, { fill: ['#f3a683', '#778beb', '#f7d794', '#63cdda', '#cf6a87'][i], stroke: C.ink, strokeWidth: 6 }) + [...Array(Math.floor(h / 80))].map((_, r) => [...Array(Math.floor(w / 62))].map((_, c2) => rect(x + 24 + c2 * 58, 1140 - h + r * 76, 32, 42, { fill: '#fff8dd', stroke: C.ink, strokeWidth: 4 })).join('')).join('')).join(''),
          rect(70, 1106, 940, 120, { fill: '#5a6a64', stroke: C.ink, strokeWidth: 6 }), line(70, 1166, 1010, 1166, { stroke: C.cream, strokeWidth: 7, strokeDasharray: '46 34' }),
          hid > 0 ? [[250, 640], [585, 760], [760, 720], [470, 560]].map(([x, y], i) => at(x + 22 * noise1(t * 0.9, i), y + 22 * noise1(t * 0.9, i + 9), hid * (0.85 + 0.12 * Math.sin(t * 4 + i)), circle(0, 0, 110, { fill: 'url(#glowViolet)' }) + circle(0, 0, 48, { fill: '#2b1a4d', stroke: C.violet, strokeWidth: 7, strokeDasharray: '16 10' }) + txt(0, 24, 66, '?', { fill: C.violet }), { op: 0.92 * (1 - 0.72 * prog(t, n - 0.1, n + 0.3)) })).join('') : ''),
        rect(70, 400, 940, 820, { rx: 44, fill: 'none', stroke: C.violet, strokeWidth: 6 }),
        at(540, 800, pop(t, n), rect(-330, -80, 660, 160, { rx: 80, fill: C.card, stroke: C.green, strokeWidth: 8 }) + txt(-50, 26, 72, 'ดูปกติทุกอย่าง') + check(260, 4, 62)));
    }
    if (c > 0) {
      const q = p(7), hit = q + 2.1, mv = ease.inOutCubic(prog(t, q + 0.35, hit)), d = digits('2.0024', 540, 850, 250, { color: (i) => (i === 5 ? CF.mix(C.cream, C.gold, prog(t, hit - 0.1, hit + 0.2)) : C.cream) });
      const mx = lerp(d.x(0) - 40, d.x(5), mv), my = 765 + 26 * Math.sin(mv * 12), R = 128, k = prog(t, hit - 0.15, hit + 0.2);
      out += g({ opacity: c }, head(t, q - 0.05, 'รอยนิ้วมือควอนตัม', { fill: C.violet }), circle(540, 780, 480, { fill: 'url(#glowViolet)', opacity: 0.35 }), d.svg,
        [2, 3, 4, 5].map((i) => txt(d.x(i), 945, 42, String(i - 1), { fill: i === 5 ? C.violet : C.grey, w: 500, op: fade(t, q + 0.9) })).join('') + txt(540, 1015, 42, 'ตำแหน่งทศนิยม', { fill: C.grey, w: 500, op: fade(t, q + 0.9) }),
        FP(d.x(5), 765, 1.15 + 0.35 * (1 - ease.outBack(k)), k * 0.95),
        g({ transform: `translate(${fmt(mx)} ${fmt(my)})` }, line(R * 0.74, R * 0.74, R * 1.5, R * 1.5, { stroke: C.ink, strokeWidth: 46, strokeLinecap: 'round' }), line(R * 0.76, R * 0.76, R * 1.5, R * 1.5, { stroke: C.gold, strokeWidth: 30, strokeLinecap: 'round' }), circle(0, 0, R, { fill: '#cdeefb', fillOpacity: 0.1, stroke: C.ink, strokeWidth: 26 }), circle(0, 0, R, { fill: 'none', stroke: C.gold, strokeWidth: 15 }), path(`M${-R * 0.62} ${-R * 0.35}A${R * 0.72} ${R * 0.72} 0 0 1 ${-R * 0.2} ${-R * 0.68}`, { stroke: '#fff', strokeWidth: 9, fill: 'none', strokeLinecap: 'round', opacity: 0.8 })));
    }
    if (t > p(1)) out += g({ opacity: fade(t, p(1)) }, pill(540, 1300, 32, 'เป็นการตีความของเจ้าของโพสต์ ยังไม่มีการยืนยัน', { wd: 760, st: C.gold }));
    return out;
  }

  // 8 ---- or the prop team just got it wrong
  const CONF = (() => { const r = rng(77); return Array.from({ length: 70 }, () => [r() * 1080, r() * 500, r() * 360, 220 + r() * 300, r()]); })();
  function s8(t, s) {
    const p = P(s), a = prog(t, p(1) - 0.15, p(1) + 0.2), f = p(2), end = s.phrases[2].end, e = prog(t, end - 0.1, end + 0.25);
    let out = '';
    if (a < 1) out += g({ opacity: 1 - a }, head(t, s.start + 0.05, 'อย่าเพิ่งปักใจเชื่อ'), at(540, 780, pop(t, p(0) + 0.15, 0.4), rect(-380, -250, 760, 500, { rx: 48, fill: C.card, stroke: C.gold, strokeWidth: 8 }) + txt(0, -40, 120, 'ทฤษฎี', { fill: C.gold }) + txt(0, 100, 120, 'แฟนหนัง', { fill: C.cream }) + txt(0, 190, 44, 'ยังไม่มีการยืนยัน', { fill: C.grey, w: 500 }), { r: -3 + Math.sin(t * 2) }));
    if (a > 0) {
      const hap = t > f, sw = (t * 90) % 60, bub = pop(t, p(1) + 1.0);
      const conf = hap ? CONF.map(([x, y0, r, v, c], i) => { const k = t - f, y = 300 + y0 * 0.4 - 330 * Math.sin(Math.min(k * 3, 1.57)) + v * k * k * 0.75; return y > 1380 ? '' : rect(-11, -7, 22, 14, { fill: [C.gold, C.green, C.red, C.cyan, C.violet][i % 5], transform: `translate(${fmt(x + 30 * Math.sin(k * 4 + r))} ${fmt(y)}) rotate(${fmt(r + k * 260)}) scale(1 ${fmt(Math.cos(k * 8 + r))})` }); }).join('') : '';
      out += g({ opacity: a }, head(t, p(1) - 0.05, hap ? 'เรียน QED ฟรี!' : 'หรือแค่พร็อพผิด?', { fill: hap ? C.gold : C.cream }),
        g({ transform: `translate(540 ${fmt(790 + (hap ? -Math.abs(Math.sin((t - f) * 7)) * 26 : 0))}) scale(1.32)`, opacity: 1 - e }, person({ hair: 'cap', cloth: '#e8a33d', worry: !hap, mouth: hap ? 'smile' : 'wobble', blink: blink(t), talk: hap && t < end ? talk(t) * 0.8 : 0 }), hap ? '' : path(`M134 ${-70 + sw}q-16 26 0 36q16 -10 0 -36Z`, { fill: C.cyan, stroke: C.ink, strokeWidth: 4, opacity: 1 - sw / 70 })),
        g({ opacity: 1 - e, transform: `translate(540 1160) rotate(${fmt(-3 + 1.5 * Math.sin(t * 3))})` }, rect(-330, -110, 660, 220, { rx: 18, fill: C.board, stroke: '#7a5230', strokeWidth: 18 }), digits(hap ? '2.0023' : '2.0024', 0, 56, 160, { color: (i) => (i === 5 ? (hap ? C.green : C.red) : '#f7f5ea'), w: 500 }).svg, [-1, 1].map((q) => ellipse(q * 332, 14, 40, 48, { fill: '#f6cfae', stroke: C.ink, strokeWidth: 7 })).join('')),
        hap ? '' : at(770, 500, bub, rect(-215, -90, 430, 150, { rx: 56, fill: C.cream, stroke: C.ink, strokeWidth: 7 }) + path('M-120 56L-150 112L-60 60Z', { fill: C.cream, stroke: C.ink, strokeWidth: 7, strokeLinejoin: 'round' }) + rect(-150, 40, 100, 16, { fill: C.cream }) + txt(0, 8, 56, 'อุ๊ย... 2.0023?', { fill: C.ink })), conf);
      if (e > 0) out += at(540, 850, lerp(0.92, 1, ease.outBack(e)), rect(-430, -330, 860, 660, { rx: 44, fill: C.card, stroke: C.green, strokeWidth: 7 }) + txt(0, -225, 62, 'เรื่องและไอเดีย', { fill: C.grey, w: 500 }) + txt(0, -130, 92, '@ekapob', { fill: C.gold }) + line(-340, -70, 340, -70, { stroke: C.green, strokeOpacity: 0.5, strokeWidth: 4 }) +
        txt(0, 0, 42, 'อ้างอิงตัวเลข', { fill: C.grey, w: 500 }) + txt(0, 66, 44, 'CODATA 2022', {}) + txt(0, 126, 44, 'Fan et al., PRL 130, 071801 (2023)', {}) + txt(0, 186, 44, 'Schwinger, Phys. Rev. 73, 416 (1948)', {}) + txt(0, 270, 36, 'คลิปแฟนเมด ไม่เกี่ยวข้องกับ Marvel', { fill: C.grey, w: 400 }), { op: e });
    }
    return out;
  }

  window.SHOTS = [s1, s2, s3, s4, s5, s6, s7, s8];

  // sound cues for audio.py: [time, kind, length]
  window.SFX = () => {
    const S = TL.scenes, q = (i, k) => S[i].phrases[k].t, ev = [];
    const add = (t, kind, d = 0) => ev.push({ t: +t.toFixed(3), kind, d: +d.toFixed(3) });
    S.slice(1).forEach((s) => add(s.start - 0.18, 'whoosh'));
    add(0, 'chalk', WR.a1); add(q(0, 2) + 0.35, 'chalk', q(0, 3) - q(0, 2) - 0.4); add(q(0, 3) + 0.05, 'ding'); add(q(0, 6) + 0.15, 'chalk', 0.45); add(q(0, 6) + 0.75, 'stamp');
    add(q(1, 0) + 0.1, 'pop'); add(q(1, 1) + 1.1, 'hum', 1.2); add(q(1, 1) + 1.5, 'pop'); add(q(1, 3) + 1.1, 'ding'); add(q(1, 3) + 1.8, 'buzz');
    add(q(2, 0) + 0.2, 'pop'); add(q(2, 2) - 0.05, 'pop'); add(q(2, 2) + 0.95, 'thud');
    for (let i = 0; i < 6; i++) add(q(3, 0) + 0.8 + i * 0.75, 'bubble'); add(q(3, 2) + 0.3, 'rise', 1.3); add(q(3, 2) + 1.6, 'ding'); add(q(3, 3) - 0.1, 'whoosh'); add(q(3, 4) - 0.1, 'pop'); add(q(3, 5) + 0.7, 'shine');
    add(q(4, 1), 'thud'); add(q(4, 2) + 0.2, 'freeze', 1.2); add(q(4, 3) - 0.05, 'pop'); add(q(4, 4) - 0.05, 'pop'); for (let i = 0; i < 13; i++) add(q(4, 5) + 0.1 + i * 0.093, 'tick'); add(q(4, 5) + 1.35, 'ding');
    add(q(5, 0) + 0.95, 'pop'); add(q(5, 1), 'pop'); add(q(5, 2) + 0.85, 'rise', q(5, 3) + 0.55 - q(5, 2) - 0.85); add(q(5, 3) + 0.55, 'stamp');
    add(q(6, 0), 'shine'); add(q(6, 1) - 0.1, 'whoosh'); add(q(6, 1) + 1.2, 'rise', 1.4); add(q(6, 3) + 0.1, 'glitch', 0.6); add(q(6, 3) + 1.15, 'buzz'); add(q(6, 4) - 0.1, 'whoosh'); add(q(6, 5) + 0.5, 'hum', 1.6); add(q(6, 6), 'ding'); add(q(6, 7) - 0.1, 'whoosh'); add(q(6, 7) + 2.1, 'shine');
    add(q(7, 0) + 0.15, 'pop'); add(q(7, 1), 'whoosh'); add(q(7, 1) + 1.0, 'pop'); add(q(7, 2), 'fanfare'); add(S[7].phrases[2].end, 'whoosh');
    return ev.sort((a, b) => a.t - b.t);
  };
})();
