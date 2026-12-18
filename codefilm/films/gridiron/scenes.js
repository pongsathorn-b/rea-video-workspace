// Gridiron Oddities scene library. A scene draws one narration line: SCENES[type](t, S) -> SVG string,
// S = { u: seconds into the line, d: line duration, spec: the line's scene object from script.json, t0: line start }.
// Keep every key element inside GX.SAFE (x 60-900, y 170-1420); captions sit at y ~990, so big text goes above 820 or below 1120.
(function () {
  const { g, rect, el, key, clamp, prog, lerp, rng, mix, ease, circle, ellipse, line, path, poly, T } = CF;
  const { W, H, SAFE, txt, esc, wrap, countUp, pulse } = GX;
  const CX = SAFE.cx;
  const teamCol = (c, d) => c || d;
  const pill = (x, y, label, col = '#ffd400', fg = '#111') => { const fs = Math.min(58, 1300 / Math.max(8, label.length)), w = Math.min(820, label.length * fs * 0.66 + 90);
    return g({ transform: T(x, y) }, rect(-w / 2, -fs * 1.07, w, fs * 1.8, { rx: fs * 0.9, fill: col }), txt(0, fs * 0.28, esc(label), { fill: fg, fontSize: fs, letterSpacing: 3 })); };

  // ---------- icons (centred on 0,0, about 400 px wide) ----------
  const ICON = {
    cleat: (c = '#e8e8e8') => g({}, path('M-200 40 Q-210 -40 -150 -60 L-40 -80 Q0 -150 60 -150 L120 -150 Q150 -60 210 -20 Q240 10 220 60 L-190 70 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      rect(-200, 60, 430, 34, { rx: 14, fill: '#111' }), ...[-150, -70, 10, 90, 170].map((x) => rect(x, 92, 26, 34, { rx: 6, fill: '#888' })),
      path('M-20 -100 L80 -60 M0 -125 L95 -85 M-40 -75 L60 -35', { stroke: '#111', strokeWidth: 9 })),
    helmet: (c = '#1f6b45') => g({}, path('M-190 60 Q-210 -170 20 -180 Q200 -175 200 -20 L200 60 L40 60 L20 110 L-160 110 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      path('M110 0 L260 0 M110 50 L260 50 M190 0 L190 100 M240 0 L240 90', { stroke: '#ccc', strokeWidth: 14, strokeLinecap: 'round' }), circle(-40, -10, 28, { fill: '#111', opacity: 0.4 })),
    jersey: (c = '#1f6b45', n = '00') => g({}, path('M-200 -140 L-90 -190 Q0 -150 90 -190 L200 -140 L250 -20 L170 10 L170 210 L-170 210 L-170 10 L-250 -20 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      txt(0, 120, esc(n), { fill: '#fff', fontSize: 210, stroke: '#111', strokeWidth: 8, paintOrder: 'stroke' })),
    trophy: () => g({}, path('M-130 -200 L130 -200 Q130 20 0 60 Q-130 20 -130 -200 Z', { fill: 'url(#gold)', stroke: '#5a3d08', strokeWidth: 10 }),
      path('M-130 -160 Q-230 -150 -200 -60 Q-180 -10 -110 0 M130 -160 Q230 -150 200 -60 Q180 -10 110 0', { stroke: '#c8931c', strokeWidth: 22, fill: 'none' }),
      rect(-30, 55, 60, 110, { fill: '#c8931c' }), rect(-130, 160, 260, 60, { rx: 10, fill: '#3a2a14' })),
    ball: () => g({ transform: 'rotate(-25)' }, ellipse(0, 0, 230, 140, { fill: '#8a4a22', stroke: '#2a1408', strokeWidth: 14 }),
      path('M-170 -95 Q-190 0 -170 95 M170 -95 Q190 0 170 95', { stroke: '#fff', strokeWidth: 16, fill: 'none' }), rect(-90, -12, 180, 24, { rx: 12, fill: '#fff' }),
      ...[-60, -30, 0, 30, 60].map((x) => rect(x - 6, -38, 12, 76, { rx: 6, fill: '#fff' }))),
    flag: () => g({ transform: 'rotate(-15)' }, path('M-60 -200 Q60 -150 170 -190 L190 60 Q80 100 -40 50 Z', { fill: '#ffd400', stroke: '#111', strokeWidth: 10 }),
      ellipse(-40, 120, 90, 60, { fill: '#ffd400', stroke: '#111', strokeWidth: 10 })),
    whistle: () => g({}, path('M-200 -60 L60 -60 Q200 -60 200 70 Q200 190 60 190 Q-70 190 -70 70 L-200 70 Z', { fill: '#d8dde3', stroke: '#111', strokeWidth: 10 }),
      circle(60, 70, 55, { fill: '#111', opacity: 0.25 }), path('M-150 -60 Q-200 -200 -60 -230', { stroke: '#111', strokeWidth: 10, fill: 'none' })),
    flipphone: (c = '#9aa3ad') => g({}, rect(-110, -330, 220, 300, { rx: 34, fill: c, stroke: '#111', strokeWidth: 10 }),
      rect(-80, -300, 160, 220, { rx: 12, fill: '#7fd3ff', stroke: '#111', strokeWidth: 6 }), rect(-120, -40, 240, 30, { rx: 12, fill: '#555', stroke: '#111', strokeWidth: 8 }),
      rect(-110, -10, 220, 300, { rx: 34, fill: c, stroke: '#111', strokeWidth: 10 }),
      ...[0, 1, 2, 3].flatMap((r) => [-60, 0, 60].map((x) => rect(x - 22, 40 + r * 55, 44, 34, { rx: 8, fill: '#e8e8e8', stroke: '#111', strokeWidth: 4 }))),
      line(70, -330, 70, -420, { stroke: '#111', strokeWidth: 16, strokeLinecap: 'round' })),
    phone: () => g({}, path('M-230 90 Q-210 -40 0 -50 Q210 -40 230 90 Z', { fill: '#141414' }), circle(0, 30, 90, { fill: '#e8e2d3' }), circle(0, 30, 34, { fill: '#141414' }),
      path('M-220 -90 Q0 -150 220 -90 L200 -40 Q0 -80 -200 -40 Z', { fill: '#141414' })),
    money: () => g({}, ...[0, 1, 2, 3].map((i) => g({ transform: `translate(${i * 14 - 20} ${-i * 34}) rotate(${i * 4 - 6})` },
      rect(-220, -90, 440, 180, { rx: 14, fill: '#3b9a4a', stroke: '#1d5a27', strokeWidth: 8 }), circle(0, 0, 60, { fill: '#2c7a39' }), txt(0, 28, '$', { fill: '#dff5d0', fontSize: 90 })))),
    clock: () => g({}, circle(0, 0, 200, { fill: '#f4f1ea', stroke: '#111', strokeWidth: 14 }), line(0, 0, 0, -140, { stroke: '#111', strokeWidth: 16, strokeLinecap: 'round' }),
      line(0, 0, 100, 40, { stroke: '#e02b20', strokeWidth: 10, strokeLinecap: 'round' }), circle(0, 0, 16, { fill: '#111' })),
    camera: () => g({}, rect(-220, -120, 380, 240, { rx: 26, fill: '#2b2b2b', stroke: '#111', strokeWidth: 10 }), poly([[160, -60], [260, -120], [260, 120], [160, 60]], { fill: '#2b2b2b', stroke: '#111', strokeWidth: 10 }),
      circle(-130, -170, 60, { fill: '#2b2b2b', stroke: '#111', strokeWidth: 10 }), circle(10, -170, 60, { fill: '#2b2b2b', stroke: '#111', strokeWidth: 10 }), circle(-160, -60, 18, { fill: '#e02b20' })),
    house: () => g({}, poly([[-220, -20], [0, -220], [220, -20]], { fill: '#b5482f', stroke: '#111', strokeWidth: 10 }), rect(-180, -20, 360, 220, { fill: '#e9d8b4', stroke: '#111', strokeWidth: 10 }),
      rect(-40, 70, 80, 130, { fill: '#6b3a17' }), rect(-150, 30, 70, 60, { fill: '#9fd0ff' }), rect(80, 30, 70, 60, { fill: '#9fd0ff' })),
    car: (c = '#e02b20') => g({}, path('M-250 60 L-230 -10 Q-200 -40 -140 -50 L-80 -120 L100 -120 L170 -50 Q240 -40 250 20 L250 60 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      circle(-140, 70, 55, { fill: '#111' }), circle(150, 70, 55, { fill: '#111' }), path('M-60 -105 L-110 -50 L0 -50 L0 -105 Z M20 -105 L20 -50 L140 -50 L95 -105 Z', { fill: '#9fd0ff' })),
    hospital: () => g({}, rect(-200, -200, 400, 400, { rx: 40, fill: '#fff', stroke: '#111', strokeWidth: 10 }), rect(-50, -140, 100, 280, { fill: '#e02b20' }), rect(-140, -50, 280, 100, { fill: '#e02b20' })),
    gavel: () => g({ transform: 'rotate(-30)' }, rect(-60, -200, 120, 180, { rx: 16, fill: '#7a4a25', stroke: '#111', strokeWidth: 10 }), rect(-20, -40, 40, 260, { rx: 14, fill: '#a66b3a', stroke: '#111', strokeWidth: 8 }),
      rect(-150, 230, 300, 50, { rx: 12, fill: '#4a2a12' })),
    mic: () => g({}, rect(-80, -220, 160, 260, { rx: 80, fill: '#333', stroke: '#111', strokeWidth: 10 }), path('M-130 -10 Q-130 120 0 120 Q130 120 130 -10', { stroke: '#111', strokeWidth: 14, fill: 'none' }),
      line(0, 120, 0, 210, { stroke: '#111', strokeWidth: 14 }), rect(-90, 200, 180, 24, { rx: 12, fill: '#111' })),
    jar: (c = '#c98a1a') => g({}, rect(-150, -150, 300, 330, { rx: 40, fill: c, stroke: '#111', strokeWidth: 10 }), rect(-170, -210, 340, 80, { rx: 18, fill: '#2b2b2b', stroke: '#111', strokeWidth: 10 }),
      rect(-120, -60, 240, 140, { rx: 12, fill: '#f6efdc' }), path('M-150 -130 Q-120 -60 -150 0 M150 -130 Q170 -40 150 40', { stroke: '#7a4a08', strokeWidth: 14, fill: 'none', strokeLinecap: 'round' }),
      path('M-60 -140 Q-50 -80 -70 -40 Q-60 -20 -50 -40', { stroke: '#e0a826', strokeWidth: 18, fill: 'none', strokeLinecap: 'round' })),
    tractor: (c = '#2f7d32') => g({}, rect(-250, 60, 120, 90, { rx: 10, fill: '#e8e8e8', stroke: '#111', strokeWidth: 8 }),
      ...[-235, -205, -175, -145].map((x) => line(x, 70, x, 140, { stroke: '#888', strokeWidth: 6 })),
      rect(-130, -20, 260, 110, { rx: 16, fill: c, stroke: '#111', strokeWidth: 10 }), rect(40, -170, 150, 160, { rx: 12, fill: c, stroke: '#111', strokeWidth: 10 }),
      rect(62, -150, 106, 80, { rx: 8, fill: '#9fd0ff' }), rect(-110, -60, 26, 50, { fill: '#333' }),
      circle(130, 110, 90, { fill: '#1a1a1a' }), circle(130, 110, 38, { fill: '#ffd400' }), circle(-70, 130, 60, { fill: '#1a1a1a' }), circle(-70, 130, 24, { fill: '#ffd400' })),
    cap: (c = '#e8e8e8') => g({}, path('M-170 40 Q-180 -170 0 -180 Q170 -170 170 40 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      path('M-170 40 L170 40 Q300 50 320 100 Q200 120 -170 80 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      path('M0 -180 L0 40 M-90 -160 Q-110 -60 -100 40 M90 -160 Q110 -60 100 40', { stroke: '#111', strokeWidth: 6, opacity: 0.35, fill: 'none' }),
      circle(0, -182, 16, { fill: c, stroke: '#111', strokeWidth: 6 })),
    juicebox: (c = '#f2a33a') => g({}, rect(-130, -170, 260, 390, { rx: 18, fill: c, stroke: '#111', strokeWidth: 10 }),
      path('M-130 -170 L-90 -220 L170 -220 L130 -170 Z', { fill: '#ffd27a', stroke: '#111', strokeWidth: 10 }),
      path('M60 -205 L60 -330 L150 -370', { stroke: '#e8e8e8', strokeWidth: 22, fill: 'none', strokeLinecap: 'round' }),
      circle(0, 40, 85, { fill: '#ff7a1a', stroke: '#111', strokeWidth: 8 }), path('M0 -45 Q30 -75 50 -60', { stroke: '#2f7d32', strokeWidth: 16, fill: 'none', strokeLinecap: 'round' })),
    bottle: (c = '#f08a1c') => g({}, rect(-40, -230, 80, 50, { rx: 10, fill: '#ddd', stroke: '#111', strokeWidth: 8 }),
      path('M-50 -180 L50 -180 Q110 -150 110 -60 L110 190 Q110 220 80 220 L-80 220 Q-110 220 -110 190 L-110 -60 Q-110 -150 -50 -180 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      rect(-110, -20, 220, 120, { fill: '#fff', opacity: 0.85 }), path('M-80 10 L80 10 M-80 50 L40 50', { stroke: '#111', strokeWidth: 10, opacity: 0.5 })),
    kettle: (c = '#d71f26') => g({},
      path('M-150 120 L-210 330 M150 120 L210 330 M0 140 L0 330', { stroke: '#2a2a2a', strokeWidth: 16, fill: 'none', strokeLinecap: 'round' }),
      path('M-200 -90 Q-215 130 -120 160 L120 160 Q215 130 200 -90 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      rect(-220, -120, 440, 50, { rx: 18, fill: c, stroke: '#111', strokeWidth: 10 }),
      rect(-70, -118, 140, 14, { rx: 7, fill: '#111' }),
      path('M-160 -60 Q-170 80 -110 130', { stroke: '#fff', strokeWidth: 14, opacity: 0.35, fill: 'none', strokeLinecap: 'round' }),
      path('M-200 -110 Q0 -330 200 -110', { stroke: '#2a2a2a', strokeWidth: 12, fill: 'none' }),
      g({ transform: 'translate(250 -150) rotate(18)' }, path('M-45 50 Q-45 -40 0 -45 Q45 -40 45 50 Z', { fill: '#e0a826', stroke: '#111', strokeWidth: 8 }),
        rect(-10, -80, 20, 40, { rx: 6, fill: '#5a3a1a', stroke: '#111', strokeWidth: 6 }), circle(0, 58, 12, { fill: '#e0a826', stroke: '#111', strokeWidth: 6 }))),
    nosewipe: (c = '#c98b5e') => g({},
      path('M-60 -260 Q120 -270 140 -90 L200 -20 Q215 5 185 15 L150 20 Q150 120 60 170 L-60 200 Q-200 170 -210 -20 Q-210 -230 -60 -260 Z', { fill: c, stroke: '#111', strokeWidth: 10 }),
      path('M-200 -60 Q-200 -260 0 -262 Q120 -255 140 -150 Q40 -190 -60 -160 Q-140 -130 -200 -60 Z', { fill: '#2a1a10' }),
      circle(70, -80, 16, { fill: '#111' }), path('M110 110 Q80 125 50 118', { stroke: '#111', strokeWidth: 8, fill: 'none', strokeLinecap: 'round' }),
      path('M-10 150 Q-30 60 40 40 L250 40 Q275 62 250 84 L120 84 Q140 150 110 230 L0 230 Z', { fill: c, stroke: '#111', strokeWidth: 9 }),
      path('M290 30 L370 30 M290 62 L390 62 M-250 40 L-310 40', { stroke: '#ffd400', strokeWidth: 12, strokeLinecap: 'round' })),
    tv:() => g({}, rect(-230, -170, 460, 340, { rx: 30, fill: 'url(#wood)', stroke: '#24140a', strokeWidth: 8 }), rect(-200, -140, 320, 280, { rx: 30, fill: '#9fc4ff' }),
      circle(165, -80, 22, { fill: '#c9b48a' }), circle(165, 0, 22, { fill: '#c9b48a' })),
  };

  // ---------- retro TV pieces (from heidi-minute) ----------
  function screenGame(t, bug = {}) {
    const r = rng(5); let crowd = '';
    for (let i = 0; i < 260; i++) { const x = r() * 600, y = r() * 92 + 4, c = ['#c9c2b0', '#7d7466', '#e7dfcc', '#a33', '#3a6'][Math.floor(r() * 5)];
      crowd += rect(x, y + Math.sin(t * 6 + i) * 1.2, 4, 5, { fill: c, opacity: 0.85 }); }
    let field = rect(0, 100, 600, 350, { fill: '#3f8a3c' });
    for (let i = -6; i <= 6; i++) { const xb = 300 + i * 110 + (t * 18) % 110, xt = 300 + i * 52 + (t * 8.5) % 52; field += line(xt, 100, xb, 450, { stroke: '#e8f3e0', strokeWidth: 3, opacity: 0.7 }); }
    let players = ''; const rr = rng(9);
    for (let i = 0; i < 22; i++) { const team = i < 11, bx = 120 + rr() * 360, by = 200 + rr() * 180, ph = rr() * 6;
      const x = bx + Math.sin(t * 1.3 + ph) * 22, y = by + Math.cos(t * 1.1 + ph) * 8;
      players += g({ transform: T(x, y) }, ellipse(0, 0, 9, 13, { fill: team ? (bug.home?.color || '#1f6b45') : '#c9ccd2', stroke: '#111', strokeWidth: 1.5 }), circle(0, -14, 6, { fill: team ? (bug.home?.color || '#1f6b45') : '#d9dbe0' })); }
    const h = bug.home || {}, a = bug.away || {};
    const b = bug.home ? g({ transform: T(300, 410) }, rect(-250, -26, 500, 52, { rx: 6, fill: '#0d1626', opacity: 0.92 }),
      rect(-250, -26, 120, 52, { rx: 6, fill: h.color || '#1f6b45' }), txt(-190, 12, `${h.abbr} ${h.score}`, { fill: '#fff', fontSize: 28 }),
      rect(-125, -26, 120, 52, { fill: a.color || '#555b66' }), txt(-65, 12, `${a.abbr} ${a.score}`, { fill: '#fff', fontSize: 28 }),
      txt(55, 12, bug.period || '', { fill: '#ffd400', fontSize: 28 }), txt(175, 12, bug.clock || '', { fill: '#fff', fontSize: 30 })) : '';
    return rect(0, 0, 600, 100, { fill: '#2a2f3a' }) + crowd + field + players + b;
  }
  function screenMovie(t) {
    const r = rng(3); let meadow = rect(0, 330, 600, 120, { fill: '#7fbf5a' });
    for (let i = 0; i < 50; i++) meadow += circle(r() * 600, 340 + r() * 110, 3, { fill: ['#fff', '#ffd84a', '#f48ab0'][i % 3] });
    return rect(0, 0, 600, 450, { fill: 'url(#sky)' }) + circle(470, 90, 40, { fill: '#fff3c4' }) +
      poly([[-20, 300], [120, 120], [200, 210], [320, 70], [470, 250], [620, 160], [640, 300]], { fill: '#8aa1c4' }) +
      poly([[-20, 330], [90, 240], [230, 330], [380, 230], [520, 320], [640, 260], [640, 360], [-20, 360]], { fill: '#5d8a58' }) + meadow;
  }
  function screenText(t, s) { return rect(0, 0, 600, 450, { fill: '#10213a' }) + wrap(s, 14).map((l, i, a) => txt(300, 235 - (a.length - 1) * 34 + i * 68, esc(l), { fill: '#fff', fontSize: 58 })).join(''); }
  function crt(content, roll = 0) {
    return g({}, el('clipPath', { id: 'scr' }, rect(0, 0, 600, 450, { rx: 46 })),
      g({ clipPath: 'url(#scr)' }, rect(0, 0, 600, 450, { fill: '#000' }), g({ transform: T(0, roll % 450) }, content), roll ? g({ transform: T(0, (roll % 450) - 450) }, content) : '',
        rect(0, 0, 600, 450, { fill: 'url(#scan)' }), rect(0, 0, 600, 450, { fill: 'url(#crtVig)' }), ellipse(170, 90, 190, 70, { fill: '#fff', opacity: 0.07, transform: 'rotate(-12 170 90)' })),
      rect(0, 0, 600, 450, { rx: 46, fill: 'none', stroke: '#111', strokeWidth: 10 }));
  }
  function tvSet(screen) {
    const knobs = [0, 1].map((i) => g({ transform: T(760, 120 + i * 120) }, circle(0, 0, 34, { fill: '#2b1a0c' }), circle(0, 0, 26, { fill: '#c9b48a' }))).join('');
    let grille = ''; for (let i = 0; i < 9; i++) grille += rect(712, 330 + i * 22, 96, 8, { rx: 4, fill: '#2b1a0c' });
    return g({}, line(330, -10, 220, -230, { stroke: '#bbb', strokeWidth: 6 }), line(430, -10, 560, -220, { stroke: '#bbb', strokeWidth: 6 }), ellipse(380, -6, 70, 22, { fill: '#2a2a2a' }),
      rect(0, 0, 860, 620, { rx: 34, fill: 'url(#wood)', stroke: '#24140a', strokeWidth: 6 }), rect(30, 30, 660, 560, { rx: 40, fill: '#1c1009' }),
      g({ transform: T(60, 85) }, screen), knobs, grille, rect(110, 620, 30, 120, { fill: '#2b1a0c' }), rect(720, 620, 30, 120, { fill: '#2b1a0c' }));
  }
  function room(glow = 'url(#glow)', a = 0.7) {
    let stripes = ''; for (let i = 0; i < 14; i++) stripes += rect(i * 80, 0, 36, 1500, { fill: '#000', opacity: 0.08 });
    return rect(0, 0, W, H, { fill: '#2a1d16' }) + stripes + rect(0, 1500, W, 420, { fill: '#3b2618' }) + ellipse(540, 560, 760, 680, { fill: glow, opacity: a });
  }
  function viewer(armsUp = 0) {
    const a = lerp(10, -150, armsUp);
    const arm = (sx) => path(`M${540 + sx * 120} 1640 Q${540 + sx * 200} ${1560 + a * 0.4} ${540 + sx * 170} ${1520 + a}`, { stroke: '#0c0806', strokeWidth: 46, fill: 'none', strokeLinecap: 'round' });
    return g({}, armsUp > 0.02 ? arm(-1) + arm(1) : '', ellipse(540, 1560, 120, 140, { fill: '#0c0806' }), rect(250, 1640, 580, 330, { rx: 90, fill: '#140d09' }));
  }

  const snowFx = (t, n = 70) => { const r = rng(42); let o = '';
    for (let i = 0; i < n; i++) { const x0 = r() * W, sp = 80 + r() * 140, rad = 4 + r() * 9, ph = r() * 2000;
      const y = ((ph + t * sp) % (H + 40)) - 20, x = (x0 + Math.sin(t * 1.5 + i) * 30 + W) % W; o += circle(x, y, rad, { fill: '#fff', opacity: 0.75 }); }
    return o; };
  const SCENES = {
    // {screen: game|static|movie|text, text, bug, arms_at (s into line), zoom}
    tv(t, S) {
      const sp = S.spec, sc = 1 + 0.05 * prog(S.u, 0, S.d);
      const scr = sp.screen === 'static' ? g({}, rect(0, 0, 600, 450, { fill: '#888' }), rect(0, 0, 600, 450, { filter: 'url(#static)' }))
        : sp.screen === 'movie' ? screenMovie(t) : sp.screen === 'text' ? screenText(t, sp.text || '') : screenGame(t, sp.bug || {});
      const arms = sp.arms_at != null ? key(S.u, [[sp.arms_at, 0], [sp.arms_at + 0.25, 1, 'outBack']]) : 0;
      return g({ transform: `translate(540 525) scale(${sc}) translate(-540 -525)` }, room(sp.screen === 'movie' ? 'url(#warmGlow)' : 'url(#glow)'),
        g({ transform: T(110, 215) }, tvSet(crt(scr, sp.screen === 'static' ? S.u * 1400 : 0))), viewer(arms));
    },
    // {date, teams:[{abbr,name,score,color},{...}], flip_at, clock, period}
    scoreboard(t, S) {
      const sp = S.spec, inK = key(S.u, [[0, 0], [0.45, 1, 'outBack']]), fa = sp.flip_at ?? 0.4;
      const flip = (v) => { const k = prog(S.u, fa, fa + 0.35); return k <= 0 ? (sp.from_zero === false ? String(v) : '0') : String(Math.round(+v * ease.outCubic(k))); };
      const row = (y, tm, i) => g({ transform: T(0, y) }, rect(90, 0, 800, 190, { rx: 24, fill: '#0d1626', stroke: '#fff', strokeWidth: 4 }),
        rect(90, 0, 230, 190, { rx: 24, fill: tm.color || (i ? '#555b66' : '#1f6b45') }), rect(290, 0, 30, 190, { fill: tm.color || (i ? '#555b66' : '#1f6b45') }),
        txt(205, 125, esc(tm.abbr || ''), { fill: '#fff', fontSize: 80 }), txt(510, 122, esc(tm.name || ''), { fill: '#fff', fontSize: 64, fontWeight: 500 }),
        txt(780, 140, isNaN(+tm.score) ? esc(tm.score) : flip(tm.score), { fill: '#ffd400', fontSize: 130 }));
      const teams = sp.teams || [];
      const clock = sp.clock ? g({ transform: T(CX, 1180) }, rect(-250, -40, 500, 190, { rx: 26, fill: '#120d0d', stroke: '#ff3b30', strokeWidth: 6 }),
        txt(0, 30, esc(sp.period || ''), { fill: '#ccc', fontSize: 44, fontWeight: 500 }), txt(0, 125, esc(sp.clock), { fill: mix('#ffffff', '#ff3b30', 0.5 + 0.5 * Math.sin(t * 9)), fontSize: 110 })) : '';
      return g({}, GX.fieldBg(t), sp.date ? g({ transform: T(CX, 300, inK) }, rect(-230, -60, 460, 100, { rx: 50, fill: '#ffd400' }), txt(0, 14, esc(sp.date), { fill: '#111', fontSize: 52 })) : '',
        g({ transform: T(0, lerp(500, 0, inK)), opacity: inK }, ...teams.map((tm, i) => row(420 + i * 220, tm, i))), clock, sp.snow ? snowFx(t) : '');
    },
    // {value:"$500,000", label:"FINE", sub:"for wearing the wrong socks", color, icon}
    bignum(t, S) {
      const sp = S.spec, k = prog(S.u, 0.15, Math.min(S.d * 0.6, 1.3)), col = sp.color || '#ffd400';
      const v = esc(countUp(sp.value, k)), fs = Math.min(330, 1500 / (0.6 * String(sp.value).length + 1));
      return g({}, GX.studioBg(t), GX.rays(t, CX, 560, col, 0.1),
        sp.icon && ICON[sp.icon] ? g({ transform: T(CX, 1220, 0.55) }, ICON[sp.icon](sp.icon_color)) : '',
        sp.label ? pill(CX, 330, sp.label, col) : '',
        g({ transform: T(CX, 640, 1 + 0.06 * pulse(S.u, Math.min(S.d * 0.6, 1.3), 0.3)) }, txt(0, 0, v, { fill: '#fff', fontSize: fs, stroke: '#000', strokeWidth: 16, paintOrder: 'stroke' })),
        sp.sub ? wrap(sp.sub, 26).map((l, i) => txt(CX, 790 + i * 62, esc(l), { fill: '#cfe3d6', fontSize: 50, fontWeight: 500 })).join('') : '');
    },
    // {title:"RULE 5-4-3", text:"...", stamp:"BANNED", stamp_at}
    rule(t, S) {
      const sp = S.spec, n = Math.floor(prog(S.u, 0.2, Math.max(0.6, S.d * 0.55)) * (sp.text || '').length);
      const lines = wrap((sp.text || '').slice(0, n), 26);
      const sa = sp.stamp_at ?? S.d * 0.6, sk = S.u - sa;
      const stamp = sp.stamp && sk > 0 ? g({ transform: `translate(${CX} 1200) rotate(-8) scale(${lerp(2.2, 1, ease.outCubic(clamp(sk / 0.15)))})`, opacity: clamp(sk / 0.08) },
        rect(-330, -95, 660, 170, { rx: 20, fill: 'none', stroke: '#e02b20', strokeWidth: 16 }), txt(0, 45, esc(sp.stamp), { fill: '#e02b20', fontSize: 130, letterSpacing: 8 })) : '';
      return g({}, rect(0, 0, W, H, { fill: '#2a2320' }),
        g({ transform: `translate(${CX} 700) rotate(${-2 + 0.6 * Math.sin(t)}) translate(-400 -500)` },
          rect(10, 14, 800, 1000, { fill: '#000', opacity: 0.35 }), rect(0, 0, 800, 1000, { fill: 'url(#paper)' }),
          txt(400, 110, esc(sp.title || 'OFFICIAL RULE'), { fill: '#7a1d14', fontSize: Math.min(64, 1100 / (sp.title || 'OFFICIAL RULE').length), letterSpacing: 2 }), line(80, 150, 720, 150, { stroke: '#7a1d14', strokeWidth: 4 }),
          ...lines.map((l, i) => el('text', { x: 70, y: 240 + i * 66, fontFamily: 'Courier New, monospace', fontWeight: 700, fontSize: 46, fill: '#2a2320' }, esc(l)))),
        stamp);
    },
    // {icon, label, number (jersey), color, sub}
    object(t, S) {
      const sp = S.spec, ic = ICON[sp.icon] || ICON.ball, inK = ease.outBack(clamp(S.u / 0.45));
      const bob = Math.sin(t * 2) * 10, rot = Math.sin(t * 1.3) * 4;
      return g({}, GX.studioBg(t), GX.rays(t, CX, 640, sp.ray || '#ffd400', 0.12), ellipse(CX, 900, 300, 40, { fill: '#000', opacity: 0.4 }),
        g({ transform: `translate(${CX} ${640 + bob}) rotate(${rot}) scale(${1.25 * inK})` }, ic(sp.color, sp.number)),
        sp.label ? pill(CX, 300, sp.label) : '',
        sp.sub ? wrap(sp.sub, 24).map((l, i) => txt(CX, 1180 + i * 60, esc(l), { fill: '#fff', fontSize: 50, fontWeight: 500 })).join('') : '',
        sp.snow ? snowFx(t) : '');
    },
    // telestrator play {kind: pass|run|kick, td: true, offense:'#c9ccd2', defense:'#0f3d26', score:{home,away}}
    play(t, S) {
      const sp = S.spec, Y = 30, u = S.u, d = S.d, kind = sp.kind || 'pass';
      const tdAt = sp.td_at ?? Math.min(d - 0.3, 1.6);
      const p = prog(u, 0.2, tdAt);
      let f = rect(-200, -400, 1480, 2800, { fill: '#2a2f3a' }) + rect(0, 0, W, 60 * Y, { fill: '#3c8a3a' });
      for (let yd = 10; yd <= 60; yd += 5) f += rect(0, yd * Y, W, 5 * Y, { fill: (yd / 5) % 2 ? '#418f3e' : '#3c8a3a' }) + line(0, yd * Y, W, yd * Y, { stroke: '#f2f7ee', strokeWidth: yd % 10 ? 3 : 7 });
      for (let yd = 20; yd <= 60; yd += 10) f += txt(110, yd * Y + 24, String(yd - 10), { fill: '#f2f7ee', fontSize: 64, opacity: 0.85 }) + txt(870, yd * Y + 24, String(yd - 10), { fill: '#f2f7ee', fontSize: 64, opacity: 0.85 });
      f += rect(0, 0, W, 10 * Y, { fill: sp.endzone || '#555b66' }) + txt(CX, 6 * Y + 20, 'END ZONE', { fill: '#fff', fontSize: 110, letterSpacing: 14, opacity: 0.9 });
      const O = (x, y, hot) => circle(x, y, 34, { fill: 'none', stroke: hot ? '#ffd400' : (sp.offense || '#e6e9ef'), strokeWidth: 11 });
      const X = (x, y) => path(`M${x - 28} ${y - 28}L${x + 28} ${y + 28}M${x + 28} ${y - 28}L${x - 28} ${y + 28}`, { stroke: sp.defense || '#0f3d26', strokeWidth: 12, strokeLinecap: 'round' });
      let pl = '';
      const sx = 490, sy = 36 * Y;
      if (kind === 'run') { const rx = lerp(sx, 620, p), ry = lerp(sy, 7 * Y, ease.inOutSine(p)); pl += path(`M${sx} ${sy} C${sx + 200} ${sy - 300} ${520} ${16 * Y} 620 ${7 * Y}`, { stroke: '#ffd400', strokeWidth: 9, fill: 'none', strokeDasharray: '26 18', opacity: 0.8 }) + O(rx, ry, true) + X(lerp(300, 560, p), lerp(25 * Y, 10 * Y, p)) + X(700, 20 * Y);
      } else if (kind === 'kick') { const bx = lerp(sx, CX, p), by = lerp(sy, 3 * Y, p) - Math.sin(Math.PI * p) * 260; pl += O(sx - 60, sy + 60, false) + path(`M${sx} ${sy} Q${CX} ${14 * Y} ${CX} ${3 * Y}`, { stroke: '#ffd400', strokeWidth: 9, fill: 'none', strokeDasharray: '26 18' }) + ellipse(bx, by, 16, 26, { fill: '#7a3e17', stroke: '#fff', strokeWidth: 3 }) + rect(CX - 120, 0, 12, 3 * Y, { fill: '#ffd400' }) + rect(CX + 108, 0, 12, 3 * Y, { fill: '#ffd400' });
      } else { const rx = lerp(780, 740, p), ry = lerp(30 * Y, 7 * Y, ease.inOutSine(p)), bk = prog(u, 0.6, tdAt - 0.3);
        pl += O(sx, sy, false) + O(rx, ry, true) + X(lerp(680, 770, p), lerp(24 * Y, 9 * Y, p)) + X(380, 26 * Y) + X(560, 22 * Y);
        if (bk > 0) { pl += path(`M${sx} ${sy} Q${(sx + 760) / 2} ${18 * Y} 760 ${10 * Y}`, { stroke: '#ffd400', strokeWidth: 9, fill: 'none', strokeDasharray: '26 18', opacity: 0.9 });
          if (bk < 1) { const bx = lerp(sx, 760, bk), by = lerp(sy, 10 * Y, bk) - Math.sin(Math.PI * bk) * 140; pl += ellipse(bx, by, 16, 26, { fill: '#7a3e17', stroke: '#fff', strokeWidth: 3 }); } } }
      const camY = key(u, [[0, 30 * Y], [tdAt, 16 * Y, 'inOutCubic']]);
      const sc = sp.score ? GX.bug({ home: sp.score.home, away: sp.score.away, period: sp.score.period, clock: sp.score.clock }, 260) : '';
      return g({}, g({ transform: T(0, 760 - camY) }, f, pl), sc, sp.snow ? snowFx(t) : '');
    },
    // {asset, in, speed, zoom:[a,b], focus, bug}
    footage(t, S) {
      const sp = S.spec, z = sp.zoom || [1, 1.06];
      if (!GX.has(sp.asset)) return SCENES[sp.fallback?.type || 'object'](t, { ...S, spec: sp.fallback || { icon: 'ball', label: sp.label || '' } });
      return g({}, GX.footage(sp.asset, (sp.in || 0) + S.u * (sp.speed || 1), { zoom: lerp(z[0], z[1], prog(S.u, 0, S.d)), focus: sp.focus, focusY: sp.focus_y, ...(sp.full ? { y0: 0, boxH: 1920 } : {}) }), GX.bug(sp.bug));
    },
    // {asset, zoom:[a,b], focus, focus_y (0 top..1 bottom, matters when zoomed), full (fill the whole 1080x1920 frame), label}
    photo(t, S) {
      const sp = S.spec, z = sp.zoom || [1.0, 1.12];
      if (!GX.has(sp.asset)) return SCENES[sp.fallback?.type || 'object'](t, { ...S, spec: sp.fallback || { icon: 'camera', label: sp.label || '' } });
      return g({}, GX.footage(sp.asset, 0, { zoom: lerp(z[0], z[1], ease.inOutSine(prog(S.u, 0, S.d))), focus: sp.focus, focusY: sp.focus_y, ...(sp.full ? { y0: 0, boxH: 1920 } : {}) }),
        sp.label ? g({ transform: T(CX, 1330) }, rect(-300, -34, 600, 56, { rx: 28, fill: '#000', opacity: 0.65 }), txt(0, 6, esc(sp.label), { fill: '#fff', fontSize: 32, fontWeight: 500 })) : '');
    },
    // {items:[{year, label}], active (index lit last)}
    timeline(t, S) {
      const it = S.spec.items || [], n = it.length;
      let s = GX.studioBg(t);
      const x0 = 130, x1 = 850; s += line(x0, 620, x1, 620, { stroke: '#cfe3d6', strokeWidth: 8, strokeLinecap: 'round' });
      it.forEach((o, i) => { const x = n > 1 ? lerp(x0, x1, i / (n - 1)) : CX, at = 0.15 + i * Math.min(0.5, (S.d - 0.4) / Math.max(1, n)), k = ease.outBack(clamp((S.u - at) / 0.3));
        const hot = i === n - 1;
        s += g({ transform: T(x, 620, k) }, circle(0, 0, 30, { fill: hot ? '#ffd400' : '#fff', stroke: '#111', strokeWidth: 6 }),
          txt(0, -70, esc(o.year), { fill: hot ? '#ffd400' : '#fff', fontSize: 74 }),
          ...wrap(o.label || '', 12).map((l, j) => txt(0, 110 + j * 52, esc(l), { fill: '#cfe3d6', fontSize: 44, fontWeight: 500 }))); });
      return s;
    },
    // {text, who}
    quote(t, S) {
      const sp = S.spec, k = clamp(S.u / 0.3), lines = wrap(sp.text || '', 20);
      return g({}, GX.studioBg(t, '#1d1630'), txt(150, 420, '“', { fill: '#ffd400', fontSize: 340, textAnchor: 'start', opacity: k }),
        ...lines.map((l, i) => txt(CX, 560 + i * 82 - (lines.length - 1) * 20, esc(l), { fill: '#fff', fontSize: 68, opacity: clamp((S.u - 0.1 - i * 0.12) / 0.25) })),
        sp.who ? txt(CX, 600 + lines.length * 82, '— ' + esc(sp.who), { fill: '#ffd400', fontSize: 48, fontWeight: 500, opacity: k }) : '');
    },
    // {left:{label, value, color}, right:{...}, winner:'left'|'right', winner_at}
    versus(t, S) {
      const sp = S.spec, L = sp.left || {}, R = sp.right || {}, k = ease.outBack(clamp(S.u / 0.4)), wa = sp.winner_at ?? S.d * 0.65, wk = clamp((S.u - wa) / 0.25);
      const card = (x, o, win) => g({ transform: T(x, 640, k * (1 + 0.08 * (win ? wk : 0))), opacity: win === false ? 1 - 0.55 * wk : 1 },
        rect(-185, -260, 370, 520, { rx: 30, fill: o.color || '#1f6b45', stroke: win ? '#ffd400' : '#fff', strokeWidth: win ? 12 * wk + 4 : 4 }),
        ...wrap(o.label || '', 10).map((l, i) => txt(0, -150 + i * 60, esc(l), { fill: '#fff', fontSize: 52 })),
        o.icon && ICON[o.icon] ? g({ transform: T(0, 70, 0.62) }, ICON[o.icon](o.icon_color)) : '',
        txt(0, 120, esc(o.value || ''), { fill: '#ffd400', fontSize: Math.min(110, 600 / Math.max(1, String(o.value || '').length)) }));
      const w = sp.winner;
      return g({}, GX.studioBg(t), card(285, L, w ? w === 'left' : undefined), card(695, R, w ? w === 'right' : undefined),
        g({ transform: T(CX, 640, k) }, circle(0, 0, 70, { fill: '#e02b20', stroke: '#fff', strokeWidth: 8 }), txt(0, 22, 'VS', { fill: '#fff', fontSize: 64 })));
    },
    // night neighbourhood full of TVs (for "millions watched / missed")
    city(t, S) {
      const r = rng(21), k = ease.outCubic(prog(S.u, 0, S.d)); let c = rect(0, 0, W, H, { fill: 'url(#night)' });
      for (let i = 0; i < 90; i++) c += circle(r() * W, r() * 700, r() * 2 + 0.6, { fill: '#fff', opacity: 0.6 });
      for (let row = 0; row < 7; row++) for (let col = 0; col < 4; col++) { const bx = 50 + col * 215, by = 300 + row * 160, rr = rng(row * 10 + col);
        c += rect(bx, by, 195, 145, { fill: mix('#1d2238', '#2b2f45', rr()) });
        for (let wy = 0; wy < 2; wy++) for (let wx = 0; wx < 3; wx++) { const on = rr() < 0.86, fl = 0.75 + 0.25 * Math.sin(t * (5 + rr() * 6) + rr() * 9);
          c += rect(bx + 12 + wx * 62, by + 18 + wy * 64, 54, 50, { fill: on ? mix('#ffd98a', '#9fd0ff', rr() * 0.7) : '#0e1222', opacity: on ? fl : 1 }); } }
      return g({ transform: `translate(540 720) scale(${lerp(2.2, 1, k)}) translate(-540 -720)` }, c);
    },
    // ringing switchboard; {crash_at} sparks + blackout
    switchboard(t, S) {
      const sp = S.spec, ca = sp.crash_at ?? 1e9, dead = S.u >= ca, lit = prog(S.u, 0, Math.min(ca, S.d)), r = rng(17);
      let p = rect(60, 170, 960, 1080, { rx: 26, fill: '#4a2c16', stroke: '#24140a', strokeWidth: 8 }) + rect(90, 200, 900, 1020, { rx: 14, fill: '#1e1510' });
      for (let row = 0; row < 9; row++) for (let col = 0; col < 7; col++) { const x = 165 + col * 125, y = 260 + row * 108, th = r(), on = !dead && th < lit * 1.15 && Math.sin(t * (7 + th * 9) + th * 20) > -0.3;
        p += circle(x, y, 22, { fill: on ? '#ff3b30' : '#3a1a14' }) + (on ? circle(x, y, 44, { fill: '#ff3b30', opacity: 0.18 }) : '') + circle(x, y + 46, 11, { fill: '#0a0705', stroke: '#8c7a62', strokeWidth: 4 }); }
      let fx = '';
      if (dead) { const kk = S.u - ca, rs = rng(8);
        for (let i = 0; i < 60; i++) { const a = rs() * Math.PI * 2, v = 500 + rs() * 1100, x = CX + Math.cos(a) * v * kk, y = 740 + Math.sin(a) * v * kk + 900 * kk * kk, life = clamp(1 - kk / (0.4 + rs() * 0.5));
          if (life > 0) fx += line(x, y, x - Math.cos(a) * 30, y - Math.sin(a) * 30, { stroke: rs() < 0.5 ? '#ffe28a' : '#fff', strokeWidth: 6, strokeLinecap: 'round', opacity: life }); } }
      const ring = !dead ? Math.sin(t * 70) * 7 * (0.5 + 0.5 * Math.sign(Math.sin(t * 6))) : 0;
      return g({}, rect(0, 0, W, H, { fill: dead ? '#0d0a08' : '#1a120d' }), g({ transform: 'translate(46 170) scale(0.82)' }, p),
        g({ transform: `translate(${CX} 1290) rotate(${ring}) scale(0.6)` }, ICON.phone()), sp.label ? txt(CX, 225, esc(sp.label), { fill: '#e9dcc4', fontSize: 54, letterSpacing: 6 }) : '', fx,
        dead ? rect(0, 0, W, H, { fill: '#000', opacity: 0.35 * prog(S.u, ca + 0.2, ca + 0.6) }) : '');
    },
  };
  SCENES.ICON = ICON;
  window.SCENES = SCENES;
})();
