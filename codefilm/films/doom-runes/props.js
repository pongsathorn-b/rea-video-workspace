// Drawing helpers and characters for doom-runes. Everything is flat vector, every function is pure.
(function () {
  const { g, el, rect, circle, ellipse, line, path, poly, clamp, lerp, prog, ease, rng, fmt } = CF;
  const C = { ink: '#0a0f14', green: '#3ddc84', deep: '#1d7a4b', gold: '#ffd166', red: '#ff5a4f', cream: '#f4f1e6', cyan: '#6fd3ff', violet: '#b78bff', board: '#17342b', grey: '#9fb3aa', card: '#12241d' };
  const pop = (t, at, d = 0.35) => ease.outBack(prog(t, at, at + d));        // 0 -> 1 with overshoot
  const fade = (t, at, d = 0.25) => ease.outCubic(prog(t, at, at + d));
  const at = (x, y, s, inner, o = {}) => (s <= 0.001 ? '' : g({ transform: `translate(${fmt(x)} ${fmt(y)}) scale(${+s.toFixed(4)})` + (o.r ? ` rotate(${fmt(o.r)})` : ''), opacity: o.op }, inner));

  const txt = (x, y, s, str, o = {}) => el('text', { x, y, fontFamily: 'Kanit', fontWeight: o.w || 600, fontSize: s, fill: o.fill || C.cream, textAnchor: o.a || 'middle', opacity: o.op,
    ...(o.out ? { stroke: C.ink, strokeWidth: o.out, paintOrder: 'stroke', strokeLinejoin: 'round' } : {}) }, str);
  function defs() {
    return `<defs>
      <radialGradient id="bg" cx="50%" cy="42%" r="75%"><stop offset="0" stop-color="#17392c"/><stop offset=".55" stop-color="#0c1f18"/><stop offset="1" stop-color="#06100c"/></radialGradient>
      <radialGradient id="vig" cx="50%" cy="46%" r="75%"><stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>
      <radialGradient id="glowGold"><stop offset="0" stop-color="#ffd166" stop-opacity=".55"/><stop offset="1" stop-color="#ffd166" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowGreen"><stop offset="0" stop-color="#3ddc84" stop-opacity=".5"/><stop offset="1" stop-color="#3ddc84" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowViolet"><stop offset="0" stop-color="#b78bff" stop-opacity=".7"/><stop offset="1" stop-color="#b78bff" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowRed"><stop offset="0" stop-color="#ff5a4f" stop-opacity=".55"/><stop offset="1" stop-color="#ff5a4f" stop-opacity="0"/></radialGradient>
      <linearGradient id="steel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#dfe7ea"/><stop offset=".5" stop-color="#93a3aa"/><stop offset="1" stop-color="#5d6c74"/></linearGradient>
      <linearGradient id="cloak" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f8f5b"/><stop offset="1" stop-color="#14492f"/></linearGradient>
      <linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1b34"/><stop offset="1" stop-color="#27466a"/></linearGradient>
      <linearGradient id="day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#59b7e8"/><stop offset="1" stop-color="#cdeefb"/></linearGradient>
      <linearGradient id="stone" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b9c3c7"/><stop offset="1" stop-color="#7f8c92"/></linearGradient>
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
  const credit = (t) => txt(540, 168, 32, 'คำแปลเป็นผลงานของแฟน ๆ ไม่ใช่ประกาศจาก Marvel', { fill: '#cfe3d8', w: 500, op: 0.75 });

  // section headline
  const head = (t, t0, str, o = {}) => at(540, o.y || 300, pop(t, t0), txt(0, 0, o.s || 84, str, { fill: o.fill || C.cream, out: 14 }));
  const pill = (x, y, s, str, o = {}) => {
    const w = o.wd || str.length * s * 0.5 + s * 1.4;
    return rect(x - w / 2, y - s * 0.95, w, s * 1.7, { rx: s * 0.85, fill: o.bg || C.card, stroke: o.st || C.green, strokeWidth: 4 }) + txt(x, y + s * 0.28, s, str, { fill: o.fill || C.cream, w: 500 });
  };

  const arrow = (x1, y1, x2, y2, col, w) => {
    const q = Math.atan2(y2 - y1, x2 - x1), h = w * 2.6, bx = x2 - Math.cos(q) * h, by = y2 - Math.sin(q) * h;
    return line(x1, y1, bx, by, { stroke: col, strokeWidth: w, strokeLinecap: 'round' }) + poly([[x2, y2], [bx - Math.sin(q) * h * 0.62, by + Math.cos(q) * h * 0.62], [bx + Math.sin(q) * h * 0.62, by - Math.cos(q) * h * 0.62]], { fill: col });
  };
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


  // ---- the runes, redrawn by hand from photos of the coffee bag and the jacket. [width, strokes] in a 90-high box
  const R = {
    A: [38, 'M4 30L18 6V84L34 60'], C: [42, 'M5 6L37 84M37 6L5 84M16 4L23 21M19 69L26 86'], D: [46, 'M5 5V85M41 5V85M5 5L41 85M41 5L5 85'], E: [28, 'M7 85V5L24 27'],
    F: [48, 'M24 6L42 26V64L24 84L6 64V26ZM12 24L36 66M36 24L12 66'], G: [36, 'M33 24L23 6Q4 28 6 48Q9 70 25 85M12 38L32 57'], H: [36, 'M6 4L30 45L6 86M30 4L6 45L30 86'],
    I: [28, 'M7 5V85M7 36L25 58'], J: [42, 'M21 86V6M4 5L21 40L38 5'], K: [42, 'M21 14L38 45L21 76L4 45Z'], L: [48, 'M4 85L22 6L44 85M15 85L25 44M27 85L31 62'], M: [36, 'M31 5V85M31 5L7 27L28 45L7 63L31 85'],
    N: [44, 'M5 5V85M39 5V85M5 5L22 27L39 5M5 85L22 63L39 85'], O: [36, 'M5 24L15 6Q32 24 32 45Q32 66 15 84L5 66'], P: [34, 'M30 5V85M30 6L8 22M30 32L8 48M30 58L8 74'], R: [36, 'M31 5V85M7 6L11 44L31 26'],
    S: [42, 'M6 5V85M36 5V85M6 34L36 12M6 78L36 56'], T: [40, 'M5 30L20 5L35 30M20 6V42L34 62L20 84L6 62L20 42'], U: [32, 'M8 5L28 42L8 85'], V: [44, 'M5 5V85M39 5V85M5 5L22 28L39 5M5 44L22 67L39 44'],
    1: [38, 'M6 86L32 35L19 6L6 35L32 86'], 2: [34, 'M29 7V83L6 45Z'],                       // the two unread ones on the breast pocket
  };
  const GAP = 15, SPACE = 30, LW = { I: 26, E: 48, M: 68, O: 60, W: 80 };   // LW: room for the Latin letter when a rune flips
  const rw = (c, turn) => (c === ' ' ? SPACE : turn ? Math.max(R[c][0], LW[c] || 54) : R[c][0]);
  const runeW = (str, h) => ([...str].reduce((a, c) => a + rw(c) + GAP, 0) - GAP) * h / 90;
  // str centred on x with its middle at y.  o.at(i) = 0..1 how far rune i is drawn, o.turn(i) = 0..1 how far it has flipped to its letter
  function runes(str, x, y, h, o = {}) {
    const k = h / 90, sw = o.sw || 9, tw = !!o.turn, gap = tw ? 8 : GAP; let cx = -([...str].reduce((a, c) => a + rw(c, tw) + gap, 0) - gap) / 2, out = '';
    [...str].forEach((c, i) => {
      const v = rw(c, tw), w = rw(c), mid = cx + v / 2; cx += v + gap;
      if (c === ' ') return;
      const p = o.at ? clamp(o.at(i)) : 1, q = o.turn ? clamp(o.turn(i)) : 0, col = (o.color && o.color(i)) || o.fill || C.green;
      if (p <= 0) return;
      const sx = Math.abs(Math.cos(q * Math.PI));
      if (q < 0.5) {
        const base = { fill: 'none', stroke: col, strokeLinejoin: 'miter', strokeLinecap: 'butt', ...(p < 1 ? { pathLength: 100, strokeDasharray: `${fmt(p * 100)} 200` } : {}) };
        out += g({ transform: `translate(${fmt(mid)} 0) scale(${fmt(sx)} 1) translate(${fmt(-w / 2)} -45)`, opacity: o.op }, o.glow === false ? '' : path(R[c][1], { ...base, strokeWidth: sw * 2.6, strokeOpacity: 0.2 }), path(R[c][1], { ...base, strokeWidth: sw }));
      } else out += g({ transform: `translate(${fmt(mid)} 34) scale(${fmt(sx)} 1)`, opacity: o.op }, txt(0, 0, 88, c, { fill: (o.lcol && o.lcol(i)) || C.cream }));
    });
    return g({ transform: `translate(${fmt(x)} ${fmt(y)}) scale(${k.toFixed(4)})` + (o.r ? ` rotate(${fmt(o.r)})` : '') }, out);
  }
  const stag = (t, t0, d, step) => (i) => prog(t, t0 + i * step, t0 + i * step + d);   // one after another

  // Greek capitals for the Rosetta Stone, same stroke format
  const GR = { 'Π': 'M6 85V8H34V85', 'Τ': 'M4 8H36M20 8V85', 'Ο': 'M20 6L36 28V64L20 86L4 64V28Z', 'Λ': 'M4 85L20 6L36 85', 'Ε': 'M34 8H8V85H34M8 46H28', 'Μ': 'M5 85V8L20 48L35 8V85', 'Α': 'M4 85L20 6L36 85M10 58H30', 'Ι': 'M20 6V85', 'Σ': 'M34 8H7L23 46L7 85H34' };
  const greek = (str, x, y, h, col) => g({ transform: `translate(${x} ${y}) scale(${h / 90})` }, [...str].map((c, i) => path(GR[c], { fill: 'none', stroke: col, strokeWidth: 8, transform: `translate(${i * 54 - str.length * 27 + 7} -45)` })).join(''));

  // black blazer on a tailor's dummy, origin = middle of the chest. o.lit(name) = 0..1 brightness of each inscription
  const LAPEL = 'THERE IS NO PROMISE OF TOMORRO';
  function jacket(o = {}) {
    const lit = (n) => (o.lit ? clamp(o.lit(n)) : 1), E = '#4d6a5c', cl = '#101418', cl2 = '#171d21', S = { stroke: E, strokeWidth: 5, strokeLinejoin: 'round' };
    const col = (n) => CF.mix('#20382c', (o.col && o.col(n)) || C.green, lit(n));
    const ins = (n, str, x, y, h, r) => runes(str, x, y, h, { r, fill: col(n), glow: lit(n) > 0.5 });
    const sleeve = (s) => path(`M${s * 262} -372Q${s * 340} -350 ${s * 356} -240L${s * 424} 330L${s * 286} 352L${s * 250} -120Z`, { fill: cl, ...S }) + path(`M${s * 419} 288L${s * 282} 310`, { stroke: E, strokeWidth: 3, fill: 'none' });
    const flap = (s) => path(`M${s * 82} 222L${s * 262} 212L${s * 264} 286Q${s * 260} 298 ${s * 246} 298L${s * 98} 300Q${s * 84} 300 ${s * 83} 288Z`, { fill: cl2, ...S, strokeWidth: 4 });
    return path('M-70 -470V-560Q-70 -590 0 -590Q70 -590 70 -560V-470Z', { fill: '#cdb894', stroke: C.ink, strokeWidth: 7 }) + ellipse(0, -588, 40, 14, { fill: '#8a6a44', stroke: C.ink, strokeWidth: 6 }) +
      path('M-120 -440Q0 -500 120 -440L60 60H-60Z', { fill: '#1d3a2d', stroke: C.ink, strokeWidth: 6 }) + sleeve(-1) + sleeve(1) +
      path('M-112 -462L-280 -384Q-300 -370 -298 -330L-288 480Q-150 512 -8 500L0 90ZM112 -462L280 -384Q300 -370 298 -330L288 480Q150 512 8 500L0 90Z', { fill: cl, ...S }) +
      path('M0 90V500', { stroke: E, strokeWidth: 5 }) + path('M-112 -462L-196 -300L-158 -262L-206 -232L-4 112L0 80Z', { fill: cl2, ...S }) + path('M112 -462L196 -300L158 -262L206 -232L4 112L0 80Z', { fill: cl2, ...S }) +
      flap(-1) + flap(1) + circle(0, 178, 12, { fill: '#24302b', stroke: E, strokeWidth: 4 }) + path('M150 -150L262 -164L264 -120L152 -106Z', { fill: cl2, ...S, strokeWidth: 4 }) +
      ins('REVENGE', 'REVENGE', -172, 256, 44, -2) + ins('JUSTICE', 'JUSTICE', 172, 256, 44, 2) + ins('LAPEL', LAPEL, -88, -152, 25, 74) +
      ins('CUFF', 'TO THE VICTOR', -354, 333, 17, -9) + ins('CUFF', 'GO THE SPOILS', 354, 333, 17, 9) + ins('HEART', 'L1O2', 208, -136, 26, -7);
  }

  // coffee pouch, origin = centre. a, b = how far the English / rune names are lit
  function bag(a = 1, b = 1, draw = null) {
    return path('M-250 -420L250 -420L262 -360L282 380Q284 430 240 432H-240Q-284 430 -282 380L-262 -360Z', { fill: '#1b2023', stroke: C.ink, strokeWidth: 9, strokeLinejoin: 'round' }) + path('M-250 -420H250L262 -350H-262Z', { fill: '#2b3338', stroke: C.ink, strokeWidth: 7 }) +
      path('M-262 -340L-268 200M262 -340L268 200', { stroke: '#39444a', strokeWidth: 8, fill: 'none', strokeLinecap: 'round' }) +
      path('M-60 -262Q-94 -230 -88 -170Q-82 -118 -20 -112Q60 -106 86 -160Q104 -206 70 -250Q20 -290 -60 -262Z', { fill: '#6b4428', stroke: C.ink, strokeWidth: 7 }) + path('M-66 -240Q-6 -220 -2 -186Q4 -150 66 -136', { stroke: '#3c2415', strokeWidth: 10, fill: 'none', strokeLinecap: 'round' }) +
      rect(-246, -40, 492, 380, { rx: 26, fill: '#6cc04a', stroke: C.ink, strokeWidth: 7 }) + line(-216, 24, 216, 24, { stroke: '#eaffdf', strokeWidth: 4 }) + txt(-212, 4, 32, 'COFFEE', { a: 'start', fill: '#123018' }) + txt(212, 4, 32, '01', { a: 'end', fill: '#123018' }) +
      txt(0, 102, 58, 'DOM LATVERIA', { fill: CF.mix('#4d9a33', '#ffffff', a) }) + (b > 0 ? runes('DOM LATVERIA', 0, 178, 60, { fill: '#ffffff', glow: false, at: draw }) : '') + line(-216, 246, 216, 246, { stroke: '#eaffdf', strokeWidth: 4 }) + txt(0, 300, 30, 'ล็อตเล็ก คั่วเพื่อครองโลก', { fill: '#123018', w: 500 });
  }

  // high-top sneaker pointing right, origin = centre; k = rune -> letter
  function shoe(k = null, lit = 1) {
    const S = { stroke: C.ink, strokeWidth: 8, strokeLinejoin: 'round' };
    return ellipse(20, 262, 430, 26, { fill: '#000', opacity: 0.35 }) + path('M-330 -250Q-250 -286 -120 -262L-96 -190Q-40 -60 90 -20Q290 20 350 110Q372 160 356 200H-340Q-366 0 -330 -250Z', { fill: '#2fae6b', ...S }) +
      path('M-330 -250Q-250 -286 -120 -262L-112 -226Q-230 -250 -334 -208Z', { fill: '#14492f', ...S }) + path('M190 24Q320 50 350 110Q372 160 356 200H170Q150 90 190 24Z', { fill: '#1d7a4b', ...S }) + path('M-338 40Q-280 60 -262 200H-341Q-346 110 -338 40Z', { fill: '#1d7a4b', ...S }) +
      [0, 1, 2, 3].map((i) => line(-44 + i * 58, -66 + i * 24, -100 + i * 58, 10 + i * 18, { stroke: C.cream, strokeWidth: 15, strokeLinecap: 'round' })).join('') +
      path('M-346 196H362Q386 200 380 232Q374 256 340 256H-330Q-360 256 -360 226Q-360 200 -346 196Z', { fill: C.cream, ...S }) + line(-350, 226, 376, 226, { stroke: '#b9b39c', strokeWidth: 5 }) +
      path('M-344 -190L-78 -168Q-52 -128 -34 -84L-350 -92Z', { fill: '#101418', ...S }) + runes('VALERIA', -200, -134, 58, { r: 2, fill: CF.mix('#20382c', C.green, lit), glow: lit > 0.5, turn: k });
  }

  // hooded figure from behind, origin = shoulders
  const cloak = () => path('M-350 420Q-350 -240 -150 -350Q0 -420 150 -350Q330 -240 350 420Z', { fill: 'url(#cloak)', stroke: C.ink, strokeWidth: 8 }) + path('M-190 420Q-180 -160 -90 -300M190 420Q185 -160 95 -300M-20 420Q-30 -120 -8 -270', { stroke: '#0f3a25', strokeWidth: 9, fill: 'none', strokeLinecap: 'round' }) +
    path('M-178 -300Q-190 -560 0 -640Q190 -560 178 -300Q90 -238 0 -236Q-90 -238 -178 -300Z', { fill: '#2f8f5b', stroke: C.ink, strokeWidth: 8, strokeLinejoin: 'round' }) + path('M0 -636Q-14 -440 0 -240M-120 -540Q-150 -420 -128 -290M120 -540Q150 -420 128 -290', { stroke: '#1b5f3c', strokeWidth: 8, fill: 'none', strokeLinecap: 'round' }) +
    circle(-150, -300, 30, { fill: C.gold, stroke: C.ink, strokeWidth: 6 }) + circle(150, -300, 30, { fill: C.gold, stroke: C.ink, strokeWidth: 6 }) + path('M-126 -292Q0 -226 126 -292', { stroke: C.gold, strokeWidth: 9, fill: 'none', strokeDasharray: '16 8' });

  // 9th-century scholar: the bust with a beard and a turban
  const scholar = (o) => person({ ...o, cloth: '#7a4a8a', skin: '#e2b088', hairCol: '#4a3527' }) +
    path('M-116 24Q-124 150 -52 196Q0 226 52 196Q124 150 116 24Q100 66 62 58Q0 34 -62 58Q-100 66 -116 24Z', { fill: '#4a3527', stroke: C.ink, strokeWidth: 7, strokeLinejoin: 'round' }) + ellipse(0, 88, 26, 5 + 15 * (o.talk || 0), { fill: '#7a2430', stroke: C.ink, strokeWidth: 5 }) +
    path('M-138 -34Q-172 -150 -60 -186Q0 -214 70 -184Q170 -146 138 -34Q0 -84 -138 -34Z', { fill: C.cream, stroke: C.ink, strokeWidth: 7, strokeLinejoin: 'round' }) + path('M-136 -52Q-20 -150 126 -110M-122 -112Q0 -186 96 -164M-60 -66Q60 -110 138 -62', { stroke: '#cfc7ae', strokeWidth: 8, fill: 'none', strokeLinecap: 'round' }) + circle(0, -132, 17, { fill: C.green, stroke: C.ink, strokeWidth: 5 });

  const key = (x, y, s, r, op) => at(x, y, s, g({}, circle(-70, 0, 54, { fill: 'none', stroke: C.ink, strokeWidth: 42 }), path('M-16 0H128M86 0V44M118 0V36', { stroke: C.ink, strokeWidth: 42, fill: 'none', strokeLinecap: 'square' }), circle(-70, 0, 54, { fill: 'none', stroke: C.gold, strokeWidth: 26 }), path('M-16 0H128M86 0V44M118 0V36', { stroke: C.gold, strokeWidth: 26, fill: 'none', strokeLinecap: 'square' })), { r, op });
  const panel = (x, y, w, h, st = C.green, o = {}) => rect(x - w / 2, y - h / 2, w, h, { rx: o.rx || 34, fill: o.bg || C.card, stroke: st, strokeWidth: o.sw || 6 });

  window.PROPS = { C, pop, fade, at, txt, defs, backdrop, credit, head, pill, arrow, person, check, cross, R, runes, runeW, stag, greek, jacket, LAPEL, bag, shoe, cloak, scholar, key, panel };
})();
