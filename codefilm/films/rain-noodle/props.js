// Props and scenery for "ร้านริมซอย": shophouses, power poles, the noodle cart, tarp, stools, table, bowl, skyline.
// All drawn from code. Each function returns an SVG string.
(function () {
  const { g, path, circle, ellipse, rect, line, poly, T, lerp, clamp, fmt, rng, mix } = CF;
  const INK = '#2d2a33';

  // Shared <defs>: gradients, patterns and filters used across the film.
  function defs() {
    return `<defs>
      <pattern id="phakhaoma" width="16" height="16" patternUnits="userSpaceOnUse">
        <rect width="16" height="16" fill="#d8443c"/><rect width="8" height="16" fill="#efe6d2" opacity=".55"/>
        <rect width="16" height="8" fill="#2f5aa0" opacity=".45"/></pattern>
      <pattern id="shutter" width="12" height="12" patternUnits="userSpaceOnUse">
        <rect width="12" height="12" fill="#8e9aa3"/><rect y="9" width="12" height="3" fill="#77838d"/></pattern>
      <pattern id="grille" width="18" height="18" patternUnits="userSpaceOnUse">
        <rect width="18" height="18" fill="none"/><rect x="7" width="4" height="18" fill="#5f6870"/></pattern>
      <radialGradient id="glow" cx="50%" cy="50%" r="50%">
        <stop offset="0" stop-color="#ffe1a0" stop-opacity=".85"/><stop offset=".35" stop-color="#ffc870" stop-opacity=".35"/>
        <stop offset="1" stop-color="#ffb050" stop-opacity="0"/></radialGradient>
      <radialGradient id="glowSoft" cx="50%" cy="50%" r="50%">
        <stop offset="0" stop-color="#ffd890" stop-opacity=".5"/><stop offset="1" stop-color="#ffb050" stop-opacity="0"/></radialGradient>
      <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">
        <stop offset="0" stop-color="#f4f1dc" stop-opacity=".55"/><stop offset="1" stop-color="#c9d8e8" stop-opacity="0"/></radialGradient>
      <radialGradient id="bokehW" cx="50%" cy="50%" r="50%">
        <stop offset="0" stop-color="#ffd27a" stop-opacity=".75"/><stop offset=".7" stop-color="#ffc060" stop-opacity=".35"/><stop offset="1" stop-color="#ffc060" stop-opacity="0"/></radialGradient>
      <radialGradient id="bokehC" cx="50%" cy="50%" r="50%">
        <stop offset="0" stop-color="#9fd0e8" stop-opacity=".5"/><stop offset=".7" stop-color="#7fb4d0" stop-opacity=".2"/><stop offset="1" stop-color="#7fb4d0" stop-opacity="0"/></radialGradient>
      <radialGradient id="vignette" cx="50%" cy="50%" r="75%">
        <stop offset=".55" stop-color="#0b1420" stop-opacity="0"/><stop offset="1" stop-color="#0b1420" stop-opacity=".55"/></radialGradient>
      <linearGradient id="skyRain" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#4f6478"/><stop offset=".7" stop-color="#8fa2b0"/><stop offset="1" stop-color="#a9b6bd"/></linearGradient>
      <linearGradient id="skyNight" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#1c2b46"/><stop offset=".7" stop-color="#3b5577"/><stop offset="1" stop-color="#5e7690"/></linearGradient>
      <linearGradient id="road" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#4a5866"/><stop offset="1" stop-color="#36424e"/></linearGradient>
      <linearGradient id="steel" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stop-color="#aab2bb"/><stop offset=".45" stop-color="#e6eaee"/><stop offset=".6" stop-color="#c3cad1"/><stop offset="1" stop-color="#8f98a2"/></linearGradient>
      <linearGradient id="soupG" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#e0a35a"/><stop offset="1" stop-color="#b9772f"/></linearGradient>
      <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>
      <filter id="steamBlur" filterUnits="userSpaceOnUse" x="-3000" y="-3000" width="8000" height="8000"><feGaussianBlur stdDeviation="9"/></filter>
      <filter id="blur8" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter>
      <filter id="blur3" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>
    </defs>`;
  }

  // ------------------------------------------------------------------ sky, clouds, skyline, train
  function clouds(t, { y = 120, color = '#c3ced5', opacity = 0.5, speed = 6, seed = 5, w = 2600 } = {}) {
    const r = rng(seed);
    let out = '';
    for (let i = 0; i < 7; i++) {
      const cx = ((r() * w + t * speed * (0.6 + r())) % w) - 300, cy = y + r() * 160, len = 280 + r() * 420, th = 16 + r() * 22;
      out += path(`M${fmt(cx)} ${fmt(cy)} q ${fmt(len * 0.25)} ${fmt(-th * 1.6)} ${fmt(len * 0.5)} 0 q ${fmt(len * 0.2)} ${fmt(-th)} ${fmt(len * 0.5)} 0 z`,
        { fill: color, opacity: opacity * (0.6 + r() * 0.4) });
    }
    return out;
  }

  // A row of buildings. lit: 0..1 how many windows glow.
  function skyline(t, { x0 = -200, x1 = 2200, base = 700, hmin = 120, hmax = 360, wmin = 70, wmax = 160, color = '#64788b', seed = 1, lit = 0.25,
    win = '#ffd98a', winOff = null, antenna = 0.3, twinkle = 0 } = {}) {
    const r = rng(seed);
    let out = '', x = x0;
    while (x < x1) {
      const w = wmin + r() * (wmax - wmin), h = hmin + r() * (hmax - hmin);
      out += rect(x, base - h, w + 1, h + 400, { fill: color });
      if (r() < antenna) out += line(x + w * 0.5, base - h, x + w * 0.5, base - h - 30 - r() * 40, { stroke: color, strokeWidth: 3 });
      if (r() < 0.35) out += rect(x + w * 0.2, base - h - 14, w * 0.25, 14, { fill: color }); // water tank / roof box
      const cols = Math.max(2, Math.floor(w / 22)), rows = Math.floor(h / 30);
      for (let cy = 0; cy < rows; cy++) for (let cx = 0; cx < cols; cx++) {
        const on = r() < lit, phase = r();
        const flick = twinkle && phase > 0.97 ? (Math.sin(t * 3 + phase * 40) > 0 ? 1 : 0) : 1;
        if (on && flick) out += rect(x + 6 + cx * ((w - 12) / cols), base - h + 12 + cy * 30, (w - 12) / cols - 6, 12, { fill: win, opacity: 0.55 + r() * 0.4 });
        else if (winOff) out += rect(x + 6 + cx * ((w - 12) / cols), base - h + 12 + cy * 30, (w - 12) / cols - 6, 12, { fill: winOff, opacity: 0.5 });
      }
      x += w + 2 + r() * 10;
    }
    return out;
  }

  function railway(t, { y = 600, color = '#3f5064', trainX = null } = {}) {
    let out = '';
    for (let x = -100; x < 2200; x += 260) out += rect(x, y + 20, 26, 600, { fill: color });
    out += rect(-200, y, 2400, 26, { fill: color }) + rect(-200, y + 26, 2400, 6, { fill: mix(color, '#000000', 0.25) });
    if (trainX !== null) {
      for (let c = 0; c < 4; c++) {
        const cx = trainX + c * 236;
        out += rect(cx, y - 64, 228, 62, { rx: c === 0 ? 26 : 6, fill: '#d6dde3' }) + rect(cx, y - 20, 228, 10, { fill: '#4b8f5f' });
        for (let wdx = 0; wdx < 6; wdx++) out += rect(cx + 18 + wdx * 34, y - 54, 24, 22, { rx: 3, fill: '#ffe2a2' });
      }
    }
    return out;
  }

  function moon(x, y, r, a = 1) {
    return g({ opacity: a }, circle(x, y, r * 4, { fill: 'url(#moonGlow)' }), circle(x, y, r, { fill: '#f6f1d8' }),
      circle(x - r * 0.3, y - r * 0.2, r * 0.18, { fill: '#e4dcbc' }), circle(x + r * 0.25, y + r * 0.3, r * 0.12, { fill: '#e4dcbc' }));
  }
  function stars(t, a = 1, { seed = 21, n = 70, h = 520, y0 = 140, w = 1920, x0 = 0 } = {}) {
    const r = rng(seed);
    let out = '';
    for (let i = 0; i < n; i++) {
      const x = x0 + r() * w, y = y0 + r() * h, s = 1 + r() * 1.8, ph = r() * 6;
      out += circle(x, y, s, { fill: '#fdf6dc', opacity: a * (0.5 + 0.5 * Math.sin(t * 2 + ph)) });
    }
    return out;
  }

  // ------------------------------------------------------------------ street pieces
  // Shophouse (ตึกแถว) facade. x = left, ground = y of the pavement.
  function shophouse(x, ground, w, { floors = 3, seed = 1, wall = '#b7ae9d', shop = 'shutter', sign = null, lit = 0.4, t = 0 } = {}) {
    const r = rng(seed);
    const gfH = 200, fH = 150, top = ground - gfH - floors * fH;
    let out = rect(x, top, w, ground - top, { fill: wall, stroke: INK, strokeWidth: 2 });
    out += rect(x - 6, top - 16, w + 12, 18, { fill: mix(wall, '#000000', 0.15), stroke: INK, strokeWidth: 2 });
    // ground floor
    if (shop === 'shutter') {
      out += rect(x + 14, ground - gfH + 24, w - 28, gfH - 24, { fill: 'url(#shutter)', stroke: INK, strokeWidth: 2 });
      out += rect(x + 14, ground - gfH + 14, w - 28, 14, { fill: '#6d7880', stroke: INK, strokeWidth: 2 });
    } else {
      out += rect(x + 14, ground - gfH + 24, w - 28, gfH - 24, { fill: '#f2c983', stroke: INK, strokeWidth: 2 });
      out += rect(x + 14, ground - gfH + 24, w - 28, 50, { fill: '#e6a95a', opacity: 0.7 });
      for (let i = 0; i < 4; i++) out += rect(x + 30 + i * ((w - 60) / 4), ground - 110, (w - 60) / 4 - 14, 80, { fill: '#c98a4a', opacity: 0.55 });
    }
    // awning
    out += path(`M${x + 6} ${ground - gfH + 12} L ${x + w - 6} ${ground - gfH + 12} L ${x + w + 10} ${ground - gfH + 44} L ${x - 10} ${ground - gfH + 44} Z`,
      { fill: mix(wall, '#000000', 0.28), stroke: INK, strokeWidth: 2 });
    // upper floors
    for (let f = 0; f < floors; f++) {
      const fy = ground - gfH - (f + 1) * fH;
      const nWin = Math.max(1, Math.round(w / 120));
      for (let i = 0; i < nWin; i++) {
        const ww = (w - 40) / nWin - 22, wx = x + 20 + i * ((w - 40) / nWin) + 11;
        const on = r() < lit;
        out += rect(wx, fy + 26, ww, 90, { fill: on ? '#ffd68a' : '#5d6f80', stroke: INK, strokeWidth: 2 });
        if (on) out += rect(wx, fy + 26, ww, 34, { fill: '#ffeab8', opacity: 0.6 });
        out += rect(wx, fy + 26, ww, 90, { fill: 'url(#grille)', opacity: 0.8 });
        if (r() < 0.35) out += rect(wx + ww - 46, fy + 120, 50, 28, { fill: '#d5d9dc', stroke: INK, strokeWidth: 2 }) + circle(wx + ww - 21, fy + 134, 9, { fill: 'none', stroke: '#8a9299', strokeWidth: 2 });
        if (r() < 0.3) out += rect(wx - 4, fy + 116, ww + 8, 8, { fill: mix(wall, '#000000', 0.2) }) + circle(wx + 14, fy + 108, 14, { fill: '#5e8f5a' }) + circle(wx + 30, fy + 104, 11, { fill: '#6fa36a' });
      }
    }
    if (sign) {
      const sw = 150, sx = x + (w - sw) / 2, sy = ground - gfH - 34;
      out += rect(sx, sy - 24, sw, 50, { rx: 6, fill: sign.bg, stroke: INK, strokeWidth: 2 });
      out += CF.el('text', { x: sx + sw / 2, y: sy + 12, fill: sign.fg, fontFamily: 'Kanit', fontWeight: 600, fontSize: 30, textAnchor: 'middle' }, sign.text);
    }
    return out;
  }

  // Concrete power pole with a transformer and a tangle of wires (very Bangkok).
  function pole(x, ground, { h = 760, t = 0, wiresTo = [[-400, -40], [2400, 30]], seed = 9, color = '#8b9096' } = {}) {
    const r = rng(seed);
    const top = ground - h;
    let out = path(`M${x - 14} ${ground} L ${x - 9} ${top} L ${x + 9} ${top} L ${x + 14} ${ground} Z`, { fill: color, stroke: INK, strokeWidth: 2 });
    out += rect(x - 70, top + 40, 140, 10, { fill: color, stroke: INK, strokeWidth: 2 });
    out += rect(x - 60, top + 120, 120, 8, { fill: color, stroke: INK, strokeWidth: 2 });
    out += rect(x + 14, top + 170, 46, 70, { rx: 6, fill: '#9aa3ab', stroke: INK, strokeWidth: 2 });
    let wires = '';
    for (const [tx, ty] of wiresTo) {
      for (let i = 0; i < 6; i++) {
        const y0 = top + 40 + (i % 3) * 40 + r() * 20, x0 = x + (r() - 0.5) * 100, y1 = ground - h + ty + r() * 120;
        const sag = 60 + r() * 120 + Math.sin(t * 0.8 + i) * 3;
        wires += `M${fmt(x0)} ${fmt(y0)} Q ${fmt((x0 + tx) / 2)} ${fmt(Math.max(y0, y1) + sag)} ${fmt(tx)} ${fmt(y1)} `;
      }
    }
    // a coil of spare cable hanging on the pole
    out += ellipse(x - 2, top + 300, 28, 18, { fill: 'none', stroke: '#2a2a30', strokeWidth: 4 }) + ellipse(x + 2, top + 304, 22, 14, { fill: 'none', stroke: '#2a2a30', strokeWidth: 3 });
    return path(wires, { stroke: '#2a2a30', strokeWidth: 2.4, fill: 'none', strokeOpacity: 0.85 }) + out;
  }

  // ------------------------------------------------------------------ the noodle stall
  function wheel(x, y, rad, rot) {
    let spokes = '';
    for (let i = 0; i < 6; i++) {
      const a = rot + (i * Math.PI) / 3;
      spokes += `M${fmt(x)} ${fmt(y)} L ${fmt(x + Math.cos(a) * rad * 0.8)} ${fmt(y + Math.sin(a) * rad * 0.8)} `;
    }
    return circle(x, y, rad, { fill: '#3b3940', stroke: INK, strokeWidth: 3 }) + circle(x, y, rad * 0.72, { fill: '#9aa1a8', stroke: INK, strokeWidth: 2 }) +
      path(spokes, { stroke: INK, strokeWidth: 2.4 }) + circle(x, y, 6, { fill: INK });
  }

  // The cart. origin = ground, centre. potX = pot centre (relative); behind = svg drawn behind the counter (the auntie).
  function cart(t, { x = 0, y = 0, s = 1, behind = '', steamOn = 1 } = {}) {
    const potX = 120, top = -300;
    let out = '';
    // glass case (behind the auntie's hands, in front of her body)
    const glass = g({},
      rect(-250, top - 150, 250, 150, { fill: '#d9ecf2', fillOpacity: 0.35, stroke: INK, strokeWidth: 3 }),
      rect(-250, top - 160, 250, 14, { fill: '#c9463b', stroke: INK, strokeWidth: 3 }),
      // noodle bundles + fish balls on skewers
      ...[0, 1, 2, 3].map((i) => ellipse(-215 + i * 54, top - 26, 24, 18, { fill: i % 2 ? '#f4efe1' : '#f0c75e', stroke: INK, strokeWidth: 2 }) +
        path(`M${-232 + i * 54} ${top - 30} q 17 -8 34 0 M${-232 + i * 54} ${top - 22} q 17 -8 34 0`, { stroke: i % 2 ? '#d9d2bd' : '#d49d2c', strokeWidth: 2, fill: 'none' })),
      line(-250, top - 70, 0, top - 70, { stroke: INK, strokeWidth: 2.4 }),
      ...[0, 1, 2, 3, 4].map((i) => circle(-220 + i * 44, top - 94, 11, { fill: '#f7f3ea', stroke: INK, strokeWidth: 2 }) + circle(-220 + i * 44, top - 114, 11, { fill: '#f7f3ea', stroke: INK, strokeWidth: 2 })),
      path('M -238 -440 L -200 -330', { stroke: '#ffffff', strokeWidth: 6, strokeOpacity: 0.35 }));
    // pot
    const pot = g({},
      rect(potX - 100, top - 70, 200, 76, { fill: 'url(#steel)', stroke: INK, strokeWidth: 3 }),
      ellipse(potX, top - 70, 100, 20, { fill: '#a7aeb6', stroke: INK, strokeWidth: 3 }),
      ellipse(potX, top - 68, 88, 15, { fill: '#8c5a2b' }),
      ellipse(potX - 20, top - 70, 40, 6, { fill: '#c08a4a', opacity: 0.8 }),
      path(`M${potX - 100} ${top - 40} h 200`, { stroke: INK, strokeWidth: 1.5, strokeOpacity: 0.4 }));
    const body = g({},
      rect(-270, top, 540, 14, { fill: 'url(#steel)', stroke: INK, strokeWidth: 3 }),
      rect(-256, top + 14, 512, 200, { fill: '#efe5cf', stroke: INK, strokeWidth: 3 }),
      rect(-256, top + 14, 512, 18, { fill: '#c9463b', stroke: INK, strokeWidth: 2 }),
      rect(-256, top + 196, 512, 18, { fill: '#c9463b', stroke: INK, strokeWidth: 2 }),
      CF.el('text', { x: 0, y: top + 140, fill: '#c9463b', fontFamily: 'Kanit', fontWeight: 600, fontSize: 84, textAnchor: 'middle' }, 'ก๋วยเตี๋ยว'),
      CF.el('text', { x: 0, y: top + 182, fill: '#4a6c8c', fontFamily: 'Kanit', fontWeight: 500, fontSize: 28, textAnchor: 'middle' }, 'เส้นเล็ก · เส้นใหญ่ · บะหมี่'),
      rect(-236, top + 214, 472, 30, { fill: '#7c8790', stroke: INK, strokeWidth: 2 }),
      wheel(-170, -44, 44, t * 0), wheel(170, -44, 44, 0),
      rect(250, top + 40, 40, 10, { fill: '#7c8790', stroke: INK, strokeWidth: 2 }));
    out += behind + glass + pot + body;
    if (steamOn > 0) out += CF.steam(t, potX, top - 90, { n: 6, h: 230, spread: 120, opacity: 0.55 * steamOn, width: 18 });
    return g({ transform: T(x, y, s) }, out);
  }

  // Blue tarp on two poles. Points in world coords: left/right x, ground y, height of front edge.
  function tarp(t, { x0 = 0, x1 = 900, ground = 900, front = 560, back = 470, sag = 40, color = '#3d78ad', dripRate = 1, dripOn = 1 } = {}) {
    let out = '';
    out += line(x0 + 10, ground, x0 + 10, front - 10, { stroke: '#7c838b', strokeWidth: 9 }) + line(x1 - 10, ground, x1 - 10, front - 10, { stroke: '#7c838b', strokeWidth: 9 });
    const mid = (x0 + x1) / 2;
    // underside + front lip
    out += path(`M${x0 - 30} ${front} Q ${mid} ${front + sag} ${x1 + 30} ${front} L ${x1 + 10} ${back} L ${x0 - 10} ${back} Z`, { fill: mix(color, '#000000', 0.25), stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' });
    out += path(`M${x0 - 30} ${front} Q ${mid} ${front + sag} ${x1 + 30} ${front} L ${x1 + 30} ${front - 34} Q ${mid} ${front + sag - 30} ${x0 - 30} ${front - 34} Z`, { fill: color, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' });
    out += path(`M${x0 - 10} ${front - 30} Q ${mid} ${front + sag - 30} ${x1 + 10} ${front - 30}`, { stroke: '#ffffff', strokeOpacity: 0.25, strokeWidth: 4, fill: 'none' });
    // drips falling from the lip
    if (dripOn > 0) {
      const r = rng(77);
      for (let i = 0; i < 16; i++) {
        const u = 0.03 + r() * 0.94, px = lerp(x0 - 30, x1 + 30, u);
        const py = front + sag * 4 * u * (1 - u) + 2;
        const per = 0.5 + r() * 0.7, off = r() * per;
        const k = (((t * dripRate) + off) % per) / per;
        const fall = Math.pow(k, 1.6) * (ground - py);
        out += ellipse(px, py + fall, 2.6, 6, { fill: '#d7e6ee', opacity: dripOn * 0.9 });
        out += ellipse(px, py + 2, 3, 3 * (1 - k), { fill: '#d7e6ee', opacity: dripOn * 0.7 });
      }
    }
    return out;
  }

  function bulb(t, x, y, cableTop, { glow = 1, r = 16, sway = 2 } = {}) {
    const dx = Math.sin(t * 1.3) * sway;
    return line(x, cableTop, x + dx, y - r, { stroke: '#2a2a30', strokeWidth: 3 }) +
      rect(x + dx - 7, y - r - 10, 14, 12, { fill: '#5b5f66' }) +
      circle(x + dx, y, r, { fill: '#fff4cf', stroke: '#e8b860', strokeWidth: 2 }) +
      circle(x + dx, y, r * 2.2, { fill: '#fff1c0', opacity: 0.35 * glow });
  }
  // Big warm light pool, drawn on top with screen blending.
  function glowPool(x, y, rx, ry, a = 1, id = 'glow') {
    return ellipse(x, y, rx, ry, { fill: `url(#${id})`, opacity: a, style: 'mix-blend-mode:screen' });
  }

  function stool(x, y, s = 1, color = '#d6463d') {
    const dk = mix(color, '#000000', 0.25);
    return g({ transform: T(x, y, s) },
      path('M -46 -112 L 46 -112 L 58 0 L 34 0 C 30 -40 -30 -40 -34 0 L -58 0 Z', { fill: color, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' }),
      path('M 30 -112 L 46 -112 L 58 0 L 40 0 Z', { fill: dk, opacity: 0.6 }),
      rect(-54, -124, 108, 16, { rx: 5, fill: mix(color, '#ffffff', 0.12), stroke: INK, strokeWidth: 3 }),
      circle(0, -78, 9, { fill: dk, stroke: INK, strokeWidth: 2 }));
  }

  // Folding steel table with the four-jar condiment set (เครื่องปรุง).
  function table(x, y, s = 1, { caddy = true, w = 300 } = {}) {
    return g({ transform: T(x, y, s) },
      path(`M ${-w / 2 + 30} -150 L ${w / 2 - 40} 0 M ${w / 2 - 30} -150 L ${-w / 2 + 40} 0`, { stroke: '#8a939c', strokeWidth: 8, strokeLinecap: 'round' }),
      rect(-w / 2, -176, w, 22, { rx: 4, fill: 'url(#steel)', stroke: INK, strokeWidth: 3 }),
      caddy ? condiments(-w / 2 + 70, -176, 0.6) : '');
  }

  function condiments(x, y, s = 1) {
    const jars = [['#c2382f', '#e25a3c'], ['#f4f1e8', '#ffffff'], ['#c78a3a', '#e3a84f'], ['#e9e3c2', '#89b14a']];
    let out = rect(-96, -8, 192, 10, { fill: '#9aa3ab', stroke: INK, strokeWidth: 2.4 }) + line(0, -8, 0, -150, { stroke: '#9aa3ab', strokeWidth: 6 }) + circle(0, -156, 12, { fill: 'none', stroke: '#9aa3ab', strokeWidth: 5 });
    jars.forEach(([c, dot], i) => {
      const jx = -72 + i * 48;
      out += rect(jx - 20, -96, 40, 88, { rx: 8, fill: '#eaf3f6', fillOpacity: 0.5, stroke: INK, strokeWidth: 2.4 });
      out += rect(jx - 16, -66, 32, 54, { rx: 6, fill: c });
      out += circle(jx - 6, -44, 4, { fill: dot }) + circle(jx + 7, -30, 3.4, { fill: dot });
      out += rect(jx - 22, -106, 44, 14, { rx: 4, fill: '#c9ced4', stroke: INK, strokeWidth: 2.2 });
      out += rect(jx - 3, -122, 6, 18, { fill: '#d6463d', stroke: INK, strokeWidth: 1.6 });
    });
    return g({ transform: T(x, y, s) }, out);
  }

  // The rooster bowl (ชามตราไก่) seen from slightly above, full of noodle soup.
  function bowl(t, x, y, s = 1, { full = 1, steamOn = 1, spoon = 0, sticks = 0 } = {}) {
    const W = 170, H = 110;
    const rooster = g({ transform: T(-40, 52, 0.9) },
      path('M 0 0 C -20 -6 -26 -26 -10 -34 C 0 -40 14 -34 16 -22 C 28 -26 36 -18 34 -6 C 30 4 14 8 0 0 Z', { fill: '#e0553f', stroke: INK, strokeWidth: 2 }),
      path('M -26 -10 C -40 -26 -36 -44 -20 -46 M -26 -6 C -46 -14 -48 -32 -34 -38', { stroke: '#2c2c34', strokeWidth: 3, fill: 'none', strokeLinecap: 'round' }),
      path('M 14 -36 l 4 -8 l 4 6 l 5 -6 l 1 9 Z', { fill: '#d23a2a' }),
      circle(20, -26, 2, { fill: INK }), path('M 30 -24 l 8 2 l -8 3 Z', { fill: '#f0b23a' }),
      path('M 6 4 l -2 10 M 14 4 l 2 10', { stroke: '#f0b23a', strokeWidth: 2.4 }),
      path('M 60 -10 C 66 -30 82 -30 88 -14 C 80 -18 70 -16 60 -10 Z M 70 -2 C 80 -12 94 -8 96 2 C 88 0 78 0 70 -2 Z', { fill: '#3f8a4c', stroke: INK, strokeWidth: 1.6 }),
      path('M 120 -6 C 126 -18 136 -18 140 -6 C 134 -10 126 -10 120 -6 Z', { fill: '#3f8a4c', stroke: INK, strokeWidth: 1.6 }));
    let soup = '';
    if (full > 0) {
      const r = rng(31);
      soup += ellipse(0, -2, W - 16, 30, { fill: 'url(#soupG)' });
      let nd = '';
      for (let i = 0; i < 9; i++) { const sx = -110 + r() * 200, sy = -16 + r() * 22; nd += `M${fmt(sx)} ${fmt(sy)} q 22 ${fmt(-10 + r() * 20)} 44 0 `; }
      soup += path(nd, { stroke: '#f4d27a', strokeWidth: 5, fill: 'none', strokeLinecap: 'round' });
      for (let i = 0; i < 4; i++) soup += circle(-70 + i * 46, -6 + (i % 2) * 8, 13, { fill: '#f7f3ea', stroke: INK, strokeWidth: 1.6 });
      for (let i = 0; i < 16; i++) soup += circle(-110 + r() * 220, -18 + r() * 28, 3.4, { fill: r() > 0.3 ? '#5fae4e' : '#d6463d' });
      soup += ellipse(-40, -10, 50, 7, { fill: '#ffffff', opacity: 0.25 });
    }
    const out = g({},
      ellipse(0, 112, W * 0.55, 12, { fill: '#000000', opacity: 0.25 }),
      path(`M ${-W} 0 C ${-W + 6} ${H * 0.9} ${-W * 0.4} ${H} 0 ${H} C ${W * 0.4} ${H} ${W - 6} ${H * 0.9} ${W} 0 Z`, { fill: '#f7f5ef', stroke: INK, strokeWidth: 3 }),
      rect(-46, H - 6, 92, 14, { rx: 4, fill: '#e7e4dc', stroke: INK, strokeWidth: 2.4 }),
      rooster,
      ellipse(0, 0, W, 34, { fill: '#fbfaf6', stroke: INK, strokeWidth: 3 }),
      soup,
      path(`M ${-W + 20} 10 C ${-W + 26} 50 ${-W + 50} 80 -80 96`, { stroke: '#ffffff', strokeWidth: 6, fill: 'none', strokeOpacity: 0.8, strokeLinecap: 'round' }),
      sticks > 0 ? g({ opacity: sticks }, line(40, -60, 200, 40, { stroke: '#c58b4c', strokeWidth: 7, strokeLinecap: 'round' }), line(58, -66, 214, 30, { stroke: '#b27a3f', strokeWidth: 7, strokeLinecap: 'round' })) : '',
      spoon > 0 ? g({ opacity: spoon }, path('M -150 -30 L -60 -8', { stroke: '#d9dde2', strokeWidth: 9, strokeLinecap: 'round' }), ellipse(-50, -4, 24, 12, { fill: '#e6e9ec', stroke: INK, strokeWidth: 2 })) : '');
    return g({ transform: T(x, y, s) }, out, steamOn > 0 ? CF.steam(t, 0, -20, { n: 5, h: 260, spread: 160, opacity: 0.5 * steamOn, width: 20 }) : '');
  }

  // Puddle with a warm streak reflection
  function puddle(x, y, rx, ry, { refl = 0, t = 0, color = '#5b6c7b' } = {}) {
    return ellipse(x, y, rx, ry, { fill: color, opacity: 0.85 }) +
      (refl > 0 ? ellipse(x + Math.sin(t * 1.3) * 3, y, rx * 0.18, ry * 0.8, { fill: '#ffd38a', opacity: 0.45 * refl }) : '');
  }

  // A burst of splash droplets (for stepping into a puddle). k = 0..1 progress.
  function splash(x, y, k, { n = 12, seed = 4, size = 1, ring = true } = {}) {
    if (k <= 0 || k >= 1) return '';
    const r = rng(seed);
    let out = '';
    for (let i = 0; i < n; i++) {
      const a = -Math.PI * (0.1 + 0.8 * r()), v = (120 + r() * 160) * size;
      const px = x + Math.cos(a) * v * k, py = y + Math.sin(a) * v * k + 420 * k * k * size;
      out += ellipse(px, py, 3.4 * size, 4.6 * size, { fill: '#d9e8f0', opacity: 1 - k });
    }
    if (ring) out += ellipse(x, y, 60 * size * (0.4 + k), 14 * size * (0.4 + k), { fill: 'none', stroke: '#d9e8f0', strokeWidth: 3, opacity: 1 - k });
    return out;
  }

  window.PROPS = { defs, clouds, skyline, railway, moon, stars, shophouse, pole, cart, tarp, bulb, glowPool, stool, table, condiments, bowl, puddle, splash };
})();
