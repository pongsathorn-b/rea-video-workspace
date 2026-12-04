// The seven shots of "ร้านริมซอย". Each shot is a pure function of global time t -> SVG string (1920×1080).
// Timing comes from timeline.json (window.TL), the same file the soundtrack is built from.
(function () {
  const { g, path, circle, ellipse, rect, line, T, lerp, clamp, prog, key, ease, fmt, rng, mix, el } = CF;
  const P = PROPS;
  const { girl, auntie, cat } = CHAR;

  const cam = (x, y, z) => `translate(960 540) scale(${fmt(z)}) translate(${fmt(-x)} ${fmt(-y)})`;
  const rainAt = (t) => key(t, TL.rain, 'inOutSine');
  const shotStart = (id) => TL.shots.find((s) => s.id === id).start;
  const walkPhase = (t, w) => (2 * Math.PI * (t - w.start)) / w.period;
  // blink: eyes shut for ~0.12s around each blink time
  const blinking = (t, times) => times.some((b) => t > b && t < b + 0.12);

  function text(x, y, str, { size = 40, weight = 500, fill = '#ffffff', anchor = 'middle', opacity = 1, stroke = null, sw = 0, spacing = 0 } = {}) {
    return el('text', { x, y, fill, fontFamily: 'Kanit', fontWeight: weight, fontSize: size, textAnchor: anchor, opacity, stroke, strokeWidth: sw,
      paintOrder: stroke ? 'stroke' : null, strokeLinejoin: 'round', letterSpacing: spacing || null }, str);
  }
  function glowText(x, y, str, opts) {
    return g({ filter: 'url(#blur8)', opacity: (opts.opacity ?? 1) * 0.8 }, text(x, y, str, { ...opts, fill: '#ffb456', opacity: 1 })) + text(x, y, str, opts);
  }

  // ---------------------------------------------------------------- S1: the city in the rain
  function S1(t) {
    const lt = t - shotStart('S1');
    const pan = key(lt, [[0, 0], [7.5, 90]], 'inOutSine');
    const z = key(lt, [[0, 1.0], [7.5, 1.06]], 'inOutSine');
    const trainX = key(t, [[2.0, 2300], [7.4, -1200]], 'linear');
    const flash = Math.max(0, 1 - Math.abs(t - TL.cues.lightning) / 0.08) * 0.5 + Math.max(0, 1 - Math.abs(t - TL.cues.lightning - 0.22) / 0.12) * 0.35;
    const layer = (f, inner) => g({ transform: `translate(${fmt(-pan * f)} 0)` }, inner);
    const world = g({ transform: `translate(960 600) scale(${fmt(z)}) translate(-960 -600)` },
      rect(-200, -200, 2400, 1500, { fill: 'url(#skyRain)' }),
      layer(0.1, P.clouds(t, { y: 150, color: '#c6d0d6', opacity: 0.45, speed: 10 })),
      layer(0.15, P.skyline(t, { base: 640, hmin: 140, hmax: 380, color: '#7e91a2', lit: 0.1, seed: 3, antenna: 0.5 })),
      rect(-200, -200, 2400, 1500, { fill: '#a3b2bb', opacity: 0.28 }),
      layer(0.3, P.skyline(t, { base: 700, hmin: 90, hmax: 260, wmin: 90, wmax: 180, color: '#66798c', lit: 0.22, seed: 8, twinkle: 1 })),
      layer(0.45, P.railway(t, { y: 640, color: '#4c5d70', trainX })),
      rect(-200, -200, 2400, 1500, { fill: '#a3b2bb', opacity: 0.22 }),
      layer(0.7, P.skyline(t, { base: 1000, hmin: 140, hmax: 260, wmin: 140, wmax: 260, color: '#46586b', lit: 0.35, seed: 12, antenna: 0.2 })),
      layer(1.0, P.pole(1650, 1100, { h: 1000, t, wiresTo: [[-300, -60], [2400, 40]] })),
      rect(-200, -200, 2400, 1500, { fill: '#ffffff', opacity: flash }));
    const title = (() => {
      const a = key(lt, [[1.6, 0], [2.6, 1], [5.8, 1], [6.8, 0]], 'inOutSine');
      const rise = key(lt, [[1.6, 16], [2.8, 0]], 'outCubic');
      if (a <= 0) return '';
      return g({ opacity: a, transform: `translate(0 ${fmt(rise)})` },
        glowText(960, 400, TL.title, { size: 150, weight: 600, fill: '#fff4dd', spacing: 4 }),
        text(960, 470, 'หนังสั้นที่สร้างจากโค้ดล้วน · ไม่วาดสักเส้น', { size: 38, weight: 400, fill: '#f1ead8', opacity: 0.9 }));
    })();
    return world + CF.rain(t, { intensity: rainAt(t), n: 460, seed: 1 }) + title;
  }

  // ---------------------------------------------------------------- the street with the stall (S2 + S7)
  function street(t, { night = 0, sitting = false, rain = 1, dripOn = 1, catAwake = 0, auntieMode = 'stir' } = {}) {
    let out = '';
    // sky between and above the buildings
    out += rect(-400, -600, 2800, 1500, { fill: 'url(#skyRain)' });
    if (night > 0) out += rect(-400, -600, 2800, 1500, { fill: 'url(#skyNight)', opacity: night });
    out += P.stars(t, clamp((night - 0.5) * 2), { n: 90, h: 360, y0: -330, x0: -400, w: 2800 });
    out += P.moon(1480, -70, 46, clamp((night - 0.3) * 1.6));
    out += g({ transform: 'translate(-400 0)' }, P.clouds(t, { y: -300, color: '#c3ced5', opacity: 0.5 * (1 - night), speed: 8, seed: 6, w: 3200 }));
    out += P.skyline(t, { x0: -400, x1: 2400, base: 330, hmin: 80, hmax: 260, color: mix('#7a8d9e', '#34486a', night), lit: 0.15, seed: 4 });
    // shophouse row
    const houses = [[-380, 340, '#b2a998', 'shutter'], [-30, 330, '#9fb1ae', 'open'], [310, 360, '#c3ab9b', 'shutter'], [680, 330, '#aab4bd', 'shutter'],
      [1020, 360, '#b8ae9a', 'shutter'], [1390, 330, '#a3b5a8', 'open'], [1730, 360, '#bfa7a0', 'shutter'], [2100, 340, '#a9b0a0', 'shutter']];
    houses.forEach(([x, w, c, shop], i) => {
      const sign = i === 2 ? { bg: '#2f7a58', fg: '#ffffff', text: 'ร้านยา' } : i === 5 ? { bg: '#2f5f9e', fg: '#ffffff', text: 'ซักรีด' } : null;
      out += P.shophouse(x, 760, w, { floors: 3, seed: 10 + i, wall: mix(c, '#3a4a62', 0.25 + night * 0.2), shop, sign, lit: 0.35, t });
    });
    // pavement + road
    out += rect(-400, 760, 2800, 50, { fill: '#8e979e', stroke: '#2d2a33', strokeWidth: 2 }) + rect(-400, 806, 2800, 10, { fill: '#c9cdd0' });
    out += rect(-400, 816, 2800, 600, { fill: 'url(#road)' });
    out += P.pole(330, 790, { h: 860, t, wiresTo: [[-500, -80], [2400, -20]] });
    out += rect(-400, -600, 2800, 2000, { fill: '#1e3048', opacity: 0.22 + night * 0.12 });
    // puddles
    out += P.puddle(560, 965, 160, 22, { refl: 0.4, t }) + P.puddle(1320, 1010, 210, 26, { refl: 1, t }) + P.puddle(980, 935, 90, 13, { refl: 0.7, t });
    if (night > 0.3) out += ellipse(1320 + 80, 1010, 22, 8, { fill: '#f6f1d8', opacity: clamp((night - 0.3) * 1.5) * 0.8 });
    out += CF.ripples(t, [400, 950, 1100, 70], { intensity: rain, n: 18 });

    // stall
    const tarpCfg = { x0: 600, x1: 1460, ground: 900, front: 300, back: 230, sag: 40, dripOn, dripRate: 1 };
    const stirW = TL.cues.stir[0];
    const ph = (2 * Math.PI * (t - stirW.start)) / stirW.period;
    let aunt;
    if (auntieMode === 'stir') {
      aunt = auntie({ x: 10, y: -292, right: [110 + Math.cos(ph) * 22, -150 + Math.sin(ph) * 6], left: [-70, -14], toolAngle: Math.cos(ph) * 12,
        eyes: blinking(t, [9.3, 12.6]) ? 'closed' : 'open', look: 4, mouth: 'smile', t });
    } else {
      aunt = auntie({ x: 10, y: -292, right: [70, -20], left: [-70, -14], rightTool: 'none', eyes: blinking(t, [46.1, 49.4]) ? 'closed' : 'happy', look: -4, mouth: 'smile', t });
    }
    out += P.tarp(t, tarpCfg);
    out += P.bulb(t, 1010, 470, 320, { glow: 1 });
    // girl sitting at the table (S7)
    if (sitting) {
      const chew = Math.sin(t * 7) * (t % 3 < 1.6 ? 1 : 0);
      out += P.stool(820, 905, 0.85);
      out += girl({ x: 820, y: 893, s: 0.85, sit: true, sitFoot: 14, pose: 'eat', eyes: blinking(t, [44.0, 48.2]) ? 'closed' : 'happy', mouth: chew > 0.3 ? 'o' : 'smile', tilt: chew * 2, blush: 0.8, t });
    }
    out += P.stool(700, 905, 0.85) + (sitting ? '' : P.stool(940, 905, 0.85));
    out += P.table(820, 905, 0.85);
    if (sitting) out += P.bowl(t, 850, 745, 0.32, { steamOn: 0.8, sticks: 1 });
    out += cat({ x: 805, y: 905, s: 0.6, t, awake: catAwake });
    out += P.cart(t, { x: 1150, y: 900, s: 0.85, behind: aunt });
    out += P.glowPool(1010, 560, 600, 460, 1);
    return out;
  }

  // ---------------------------------------------------------------- S2: wide on the stall
  function S2(t) {
    const lt = t - shotStart('S2');
    const z = key(lt, [[0, 1.0], [7, 1.12]], 'inOutSine');
    const cx = key(lt, [[0, 960], [7, 1010]], 'inOutSine'), cy = key(lt, [[0, 540], [7, 580]], 'inOutSine');
    const world = g({ transform: cam(cx, cy, z) }, street(t, { rain: 1 }));
    return world + CF.rain(t, { intensity: rainAt(t), n: 420, seed: 2 }) +
      g({ mask: 'url(#warmMask)' }, CF.rain(t, { intensity: rainAt(t), n: 260, seed: 22, color: '#ffe2a8', opacity: 0.7 }));
  }

  // ---------------------------------------------------------------- S3: tracking the girl
  function S3(t) {
    const W = TL.cues.walk[0];
    const lt = t - W.start;
    const speed = 236;
    const gx = 300 + lt * speed;
    const camX = gx + 160;
    const ph = walkPhase(t, W);
    const layer = (f, inner) => g({ transform: `translate(${fmt(960 - camX * f)} 0)` }, inner);
    let out = rect(0, 0, 1920, 1080, { fill: 'url(#skyRain)' });
    out += layer(0.15, P.skyline(t, { x0: -200, x1: 3000, base: 330, hmin: 60, hmax: 220, color: '#7a8d9e', lit: 0.15, seed: 14 }));
    // shophouses (move with the street)
    let row = '';
    const cols = ['#b2a998', '#9fb1ae', '#c3ab9b', '#aab4bd', '#b8ae9a', '#a3b5a8', '#bfa7a0', '#b4b0a4'];
    for (let i = 0; i < 9; i++) {
      const sign = i === 3 ? { bg: '#c9463b', fg: '#fff', text: 'ข้าวมันไก่' } : i === 6 ? { bg: '#2f5f9e', fg: '#fff', text: 'ซักรีด' } : null;
      row += P.shophouse(-300 + i * 350, 790, 340, { floors: 3, seed: 40 + i, wall: mix(cols[i % 8], '#3a4a62', 0.28), shop: i === 4 ? 'open' : 'shutter', sign, lit: 0.4, t });
    }
    row += rect(-600, 790, 4200, 60, { fill: '#8e979e', stroke: '#2d2a33', strokeWidth: 2 }) + rect(-600, 846, 4200, 10, { fill: '#c9cdd0' }) + rect(-600, 856, 4200, 400, { fill: 'url(#road)' });
    // the puddle she steps into + more puddles
    const splashX = 300 + (TL.cues.splash - W.start) * speed + 18;
    row += P.puddle(splashX, 932, 120, 16) + P.puddle(splashX - 760, 930, 90, 12) + P.puddle(splashX + 640, 940, 140, 16);
    row += CF.ripples(t, [splashX - 900, 920, 1700, 30], { n: 22, seed: 9 });
    row += P.pole(700, 820, { h: 860, t, seed: 3 }) + P.pole(2100, 820, { h: 860, t, seed: 5 });
    // street sign
    row += line(1500, 830, 1500, 560, { stroke: '#7c838b', strokeWidth: 8 }) + rect(1430, 540, 140, 56, { rx: 6, fill: '#2f5f9e', stroke: '#2d2a33', strokeWidth: 3 }) +
      text(1500, 580, 'ซอย 7', { size: 34, weight: 600, fill: '#ffffff' });
    out += layer(1.0, row);
    // girl
    const look = key(t, [[18.6, 0], [19.0, 3], [20.3, 3], [20.6, 6]]);
    const eyesK = t > 20.5 ? 'wide' : blinking(t, [16.2, 18.1]) ? 'closed' : 'open';
    const fig = girl({ x: gx, y: 940, s: 1.0, pose: 'folder', walk: ph, eyes: eyesK, mouth: t > 20.5 ? 'o' : 'flat', look, blush: 0.5, t, wet: 0.6 });
    const sk = (t - TL.cues.splash) / 0.6;
    out += layer(1.0, fig + P.splash(splashX, 930, sk, { n: 16, size: 1.1 }));
    // foreground posts pass quickly (parallax 1.4)
    let fg = '';
    for (let i = 0; i < 4; i++) {
      const fx = 150 + i * 1250;
      fg += path(`M${fx} 1100 C ${fx - 40} 980 ${fx - 160} 900 ${fx - 260} 880 C ${fx - 150} 940 ${fx - 70} 1000 ${fx - 20} 1100 Z`, { fill: '#2f5a43' }) +
        path(`M${fx} 1100 C ${fx + 10} 960 ${fx + 90} 860 ${fx + 200} 830 C ${fx + 120} 900 ${fx + 60} 990 ${fx + 40} 1100 Z`, { fill: '#3b6d4f' }) +
        path(`M${fx + 10} 1100 C ${fx} 980 ${fx - 10} 900 ${fx + 20} 800 C ${fx + 40} 900 ${fx + 40} 1000 ${fx + 30} 1100 Z`, { fill: '#467d5a' }) +
        rect(fx - 70, 1000, 160, 120, { rx: 10, fill: '#8a5a3c' });
    }
    out += layer(1.45, g({ filter: 'url(#blur8)', transform: 'translate(0 -110)' }, fg));
    // warm light spilling in from the stall, right edge
    const warm = key(t, [[19.6, 0], [21.5, 1]], 'inOutSine');
    out += P.glowPool(2050, 600, 700, 600, warm);
    return out + CF.rain(t, { intensity: rainAt(t), n: 480, seed: 3, wind: 0.24 });
  }

  // ---------------------------------------------------------------- S4: arriving at the stall
  function S4(t) {
    const t0 = shotStart('S4');
    const lt = t - t0;
    const W = TL.cues.walk[1];
    let out = '';
    // background: blurred street + rain
    out += g({ filter: 'url(#blur3)' },
      rect(0, 0, 1920, 1080, { fill: 'url(#skyRain)' }),
      g({ transform: 'translate(-300 -80) scale(1.25)' },
        P.shophouse(-100, 860, 520, { floors: 2, seed: 61, wall: '#7f8c8f', shop: 'shutter', lit: 0.4, t }),
        P.shophouse(430, 860, 500, { floors: 2, seed: 62, wall: '#8a8f86', shop: 'open', lit: 0.5, t }),
        P.shophouse(940, 860, 520, { floors: 2, seed: 63, wall: '#7a8794', shop: 'shutter', lit: 0.3, t }),
        P.shophouse(1470, 860, 520, { floors: 2, seed: 64, wall: '#8c8780', shop: 'shutter', lit: 0.4, t })),
      CF.rain(t, { intensity: rainAt(t), n: 260, seed: 41, opacity: 0.4 }));
    out += rect(0, 860, 1920, 300, { fill: '#5d6974' });
    // tarp underside across the top
    out += P.tarp(t, { x0: -200, x1: 2100, ground: 1040, front: 190, back: 60, sag: 60, dripOn: 1 });
    out += P.bulb(t, 1010, 300, 120, { glow: 1, r: 20 });

    // auntie: stirs, then looks up and talks
    const stir = TL.cues.stir[1];
    const ph = (2 * Math.PI * (t - stir.start)) / stir.period;
    const lookUp = key(t, [[23.4, 0], [23.9, 1]], 'outCubic');
    const talking = t > 24.25 && t < 26.8 ? Math.abs(Math.sin((t - 24.25) * 9)) * (1 - 0.3 * Math.sin(t * 3)) : 0;
    const right = lookUp < 1 ? [lerp(110 + Math.cos(ph) * 22, 70, lookUp), lerp(-150 + Math.sin(ph) * 6, -20, lookUp)] : [70, -20];
    const aunt = auntie({ x: 10, y: -292, right, left: [-70, -14], rightTool: lookUp > 0.5 ? 'none' : 'ladle', toolAngle: Math.cos(ph) * 12,
      eyes: t > 24.0 ? (blinking(t, [26.0]) ? 'closed' : 'happy') : 'open', look: lerp(4, -8, lookUp), tilt: lerp(0, -4, lookUp), mouth: 'smile', talk: talking, t });
    out += P.cart(t, { x: 1420, y: 1150, s: 1.25, behind: aunt });

    // the girl walks in, lowers the folder, shakes the rain off, then wais
    const gx = key(t, [[21.5, -160], [22.8, 640]], 'outSine');
    const walking = t < W.end ? walkPhase(t, W) : null;
    const lower = key(t, [[22.8, 0], [23.4, 1]], 'inOutCubic');
    const wai = key(t, [[27.0, 0], [27.4, 1], [28.3, 1], [28.6, 0]], 'inOutCubic');
    const shake = t > TL.cues.shake && t < TL.cues.shake + 0.6 ? Math.sin((t - TL.cues.shake) * 40) * 9 * (1 - (t - TL.cues.shake) / 0.6) : 0;
    let pose = 'folder', pose2 = 'down', poseK = lower;
    if (wai > 0) { pose = 'down'; pose2 = 'wai'; poseK = wai; }
    const eyes = t < 23.4 ? 'open' : t < 24.1 ? 'closed' : wai > 0.5 ? 'happy' : blinking(t, [25.2, 26.4]) ? 'closed' : 'open';
    const mouth = t < 23.4 ? 'flat' : t < 24.1 ? 'flat' : wai > 0.3 ? 'grin' : 'smile';
    out += girl({ x: gx, y: 1000, s: 1.3, pose, pose2, poseK, walk: walking, tilt: shake, eyes, mouth, look: 3, blush: lerp(0.5, 0.85, wai),
      bow: wai * 12, wet: 1, t });
    // flung droplets during the head shake
    const sk = (t - TL.cues.shake) / 0.7;
    if (sk > 0 && sk < 1) out += P.splash(gx - 70, 450, sk, { n: 10, seed: 8, size: 0.9, ring: false }) + P.splash(gx + 70, 450, sk, { n: 10, seed: 13, size: 0.9, ring: false });
    out += P.glowPool(1010, 420, 760, 560, 1);
    return out;
  }

  // ---------------------------------------------------------------- S5: the bowl
  function bokeh(t, seed, n = 14) {
    const r = rng(seed);
    let out = '';
    for (let i = 0; i < n; i++) {
      const warm = r() > 0.35, x = r() * 1920, y = 120 + r() * 600, R = 40 + r() * 90;
      out += circle(x + Math.sin(t * 0.3 + i) * 8, y, R, { fill: `url(#${warm ? 'bokehW' : 'bokehC'})` });
    }
    return out;
  }
  function S5(t) {
    const lt = t - shotStart('S5');
    const z = key(lt, [[0, 1.0], [7, 1.07]], 'inOutSine');
    let out = rect(0, 0, 1920, 1080, { fill: '#33485d' }) + bokeh(t, 5, 16);
    out += g({ filter: 'url(#blur3)', opacity: 0.6 }, CF.rain(t, { intensity: rainAt(t), n: 220, seed: 51, opacity: 0.5, len: 70 }));
    // steel table top in perspective
    let scene = path('M -200 640 L 2120 640 L 2300 1300 L -380 1300 Z', { fill: '#b9c1c8', stroke: '#2d2a33', strokeWidth: 3 }) +
      path('M -200 640 L 2120 640 L 2130 676 L -210 676 Z', { fill: '#e3e7ea' }) +
      path('M 200 700 L 1100 700', { stroke: '#ffffff', strokeOpacity: 0.35, strokeWidth: 12, strokeLinecap: 'round' });
    scene += P.condiments(470, 760, 1.6);
    // bowl comes down in the auntie's hand
    const land = TL.cues.bowl;
    const by = key(t, [[28.75, -260], [land, 700]], 'outCubic') + (t > land ? Math.sin((t - land) * 30) * 6 * Math.exp(-(t - land) * 9) : 0);
    const sticks = key(t, [[TL.cues.chopsticks - 0.35, 0], [TL.cues.chopsticks, 1]], 'outCubic');
    const stx = lerp(400, 0, sticks);
    scene += g({ transform: `translate(${fmt(stx)} 0)` }, '');
    scene += P.bowl(t, 1080, by, 1.9, { steamOn: clamp((t - land) * 1.5), spoon: 1, sticks: 0 });
    if (sticks > 0) scene += g({ transform: `translate(${fmt(1080 + stx * 2)} ${fmt(700)}) scale(1.9)`, opacity: sticks },
      line(60, 70, 260, 120, { stroke: '#c58b4c', strokeWidth: 8, strokeLinecap: 'round' }), line(70, 90, 270, 136, { stroke: '#b27a3f', strokeWidth: 8, strokeLinecap: 'round' }));
    // auntie's arm + hand holding the bowl, retracts after landing
    const armK = key(t, [[28.75, 0], [land, 1], [land + 0.35, 1], [land + 0.9, 0]], 'inOutCubic');
    if (armK > 0.01) {
      const lift = t > land ? clamp((t - land - 0.35) / 0.55) : 0;
      const hx = 1400 + lift * 120, hy = lerp(-300, by - 6, armK) - lift * 380;
      const sx = hx + 150, sy = hy - 620;
      scene += CHAR.limb([[sx, sy], [hx + 40, hy - 70]], '#8a6fb0', 96) +
        CHAR.limb([[hx + 70, hy - 110], [hx + 40, hy - 70]], '#a48bc6', 104) +
        path(`M ${hx - 40} ${hy - 10} C ${hx - 52} ${hy - 60} ${hx + 10} ${hy - 96} ${hx + 60} ${hy - 70} C ${hx + 80} ${hy - 40} ${hx + 50} ${hy + 6} ${hx + 6} ${hy + 18} C ${hx - 18} ${hy + 22} ${hx - 34} ${hy + 10} ${hx - 40} ${hy - 10} Z`,
          { fill: '#f6d7bf', stroke: '#2d2a33', strokeWidth: 3 }) +
        path(`M ${hx - 30} ${hy - 4} C ${hx - 56} ${hy + 6} ${hx - 60} ${hy + 26} ${hx - 36} ${hy + 30}`, { fill: '#f6d7bf', stroke: '#2d2a33', strokeWidth: 3, strokeLinecap: 'round' });
    }
    out += g({ transform: `translate(960 700) scale(${fmt(z)}) translate(-960 -700)` }, scene);
    out += P.glowPool(1080, 620, 700, 420, 0.9);
    // tarp lip, blurred, in the foreground with drips
    out += g({ filter: 'url(#blur3)' }, P.tarp(t, { x0: -300, x1: 2200, ground: 1300, front: 110, back: -200, sag: 30, dripOn: 1 }));
    return out;
  }

  // ---------------------------------------------------------------- S6: the smile
  function S6(t) {
    const lt = t - shotStart('S6');
    const z = key(lt, [[0, 1.0], [7, 1.05]], 'inOutSine');
    let out = rect(0, 0, 1920, 1080, { fill: '#2f4458' }) + bokeh(t, 9, 18);
    out += g({ filter: 'url(#blur3)', opacity: 0.6 }, CF.rain(t, { intensity: rainAt(t), n: 200, seed: 61, opacity: 0.5, len: 70 }));
    out += P.glowPool(560, 420, 520, 420, 0.8);
    const smile = TL.cues.smile;
    const happy = t >= smile;
    const eyes = happy ? 'happy' : blinking(t, [smile - 0.5]) ? 'closed' : 'wide';
    const talking = t > 37.6 && t < 38.5 ? Math.abs(Math.sin((t - 37.6) * 10)) : 0;
    const mouth = happy ? (t > 38.5 || t < 37.6 ? 'grin' : 'smile') : 'o';
    const blush = key(lt, [[0, 0.45], [smile - shotStart('S6'), 0.5], [smile - shotStart('S6') + 0.8, 1.0]], 'outCubic');
    const tilt = key(t, [[shotStart('S6'), 2], [smile, 0], [smile + 0.6, -6], [shotStart('S7'), -4]], 'inOutSine');
    const fig = girl({ x: 960, y: 1385, s: 2.6, pose: 'down', eyes, mouth, talk: talking, blush, tilt, wet: 1, t, look: happy ? 0 : 2 });
    out += g({ transform: `translate(960 600) scale(${fmt(z)}) translate(-960 -600)` }, fig);
    // a few sparkles when she smiles
    const sp = prog(t, smile, smile + 1.4);
    if (sp > 0 && sp < 1) {
      for (let i = 0; i < 5; i++) {
        const a = -0.6 + i * 0.35, R = 330 + sp * 60;
        const x = 960 + Math.cos(a - Math.PI / 2) * R * 1.1, y = 480 + Math.sin(a - Math.PI / 2) * R * 0.7;
        const s = Math.sin(Math.PI * sp) * (10 + i * 2);
        out += path(`M${fmt(x)} ${fmt(y - s)} L ${fmt(x + s * 0.3)} ${fmt(y - s * 0.3)} L ${fmt(x + s)} ${fmt(y)} L ${fmt(x + s * 0.3)} ${fmt(y + s * 0.3)} L ${fmt(x)} ${fmt(y + s)} L ${fmt(x - s * 0.3)} ${fmt(y + s * 0.3)} L ${fmt(x - s)} ${fmt(y)} L ${fmt(x - s * 0.3)} ${fmt(y - s * 0.3)} Z`, { fill: '#fff1c4', opacity: 0.9 });
      }
    }
    // steam from the bowl rising across the bottom of the frame
    out += CF.steam(t, 960, 1000, { n: 6, h: 520, spread: 700, opacity: 0.35, width: 40, seed: 5 });
    out += P.glowPool(960, 1040, 900, 300, 0.7, 'glowSoft');
    return out;
  }

  // ---------------------------------------------------------------- S7: the rain stops
  function S7(t) {
    const lt = t - shotStart('S7');
    const night = key(t, [[43, 0], [48.5, 1]], 'inOutSine');
    const z = key(lt, [[0, 1.1], [9.5, 0.76]], 'inOutSine');
    const cy = key(lt, [[0, 600], [9.5, 380]], 'inOutSine');
    const cx = key(lt, [[0, 960], [9.5, 1000]], 'inOutSine');
    const dripOn = key(t, [[45, 1], [50.5, 0.15]]);
    const world = g({ transform: cam(cx, cy, z) }, street(t, { night, sitting: true, rain: rainAt(t), dripOn, catAwake: t > 48.3 ? 1 : 0, auntieMode: 'rest' }));
    let out = world + CF.rain(t, { intensity: rainAt(t), n: 420, seed: 7 });
    // end card
    const a = key(t, [[TL.cues.chime, 0], [TL.cues.chime + 1, 1], [50.6, 1], [51.4, 0]], 'inOutSine');
    if (a > 0) {
      out += g({ opacity: a },
        glowText(960, 300, TL.title, { size: 110, weight: 600, fill: '#fff4dd', spacing: 3 }),
        text(960, 360, 'ทำด้วย Claude · โค้ดล้วน 100% · ไม่ใช้ AI สร้างภาพ', { size: 32, weight: 400, fill: '#f1ead8', opacity: 0.9 }));
    }
    return out;
  }

  window.SHOTS = { S1, S2, S3, S4, S5, S6, S7 };
})();
