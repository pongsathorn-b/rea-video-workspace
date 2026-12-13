// 18 stickers (6 x 3) in the three pens of the reference sheet. Cell = 370 x 320.
// Each sticker is a function (no state): the same call always draws the same picture; SK.boil shifts every stroke's wobble (animated "line boil").
(function () {
  const { critter, svg, g, T, PEN, PAL, text, line, ink, body, soft, blush, heart, sparkle, plus, dot, tick, burst, flower, leaf, cloud, plaque, paw, okHand, mochiPts, ell, spline, pathOf } = SK;
  const CW = 370, CH = 320;
  SK.charScale = 0.9;
  const BR = PEN.brown, BL = PEN.black, GR = PEN.grey;
  const glow = (cx, cy, r, c, id) => `<defs><radialGradient id="${id}"><stop offset="0" stop-color="${c}" stop-opacity=".95"/><stop offset=".55" stop-color="${c}" stop-opacity=".55"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient></defs><circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#${id})"/>`;
  const rect = (x, y, w, h, c, r = 0, op = 1) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" opacity="${op}"/>`;
  const spark3 = (x, y, r, c1, c2) => sparkle(x, y, r, c1) + sparkle(x + r * 1.5, y + r * 1.2, r * 0.5, c2 || c1, { pinch: 0.22 });

  // --- props -----------------------------------------------------------------
  const alarm = (x, y, s, pen) => { // alarm clock: lilac face, pink ring, two bells, flame icon
    let h = '';
    for (const sd of [-1, 1]) h += body(ell(sd * 44, -50, 17, 15, 9, 3), { pen, seed: 70 + sd, fill: PAL.pink, w: 0.8, reg: 1 });
    h += body(ell(0, 0, 58, 58, 16, 4), { pen, seed: 71, fill: PAL.pink, w: 1.1, reg: 1.2 });
    h += body(ell(0, 0, 44, 44, 16, 5), { pen, seed: 72, fill: '#cfc4ee', w: 0.8, reg: 1 });
    h += soft(ell(-8, -10, 28, 26, 10, 3), '#fbe3ec', { blur: 5, op: 0.9, core: false });
    h += body([[0, -30], [14, -8], [10, 14], [0, 22], [-12, 14], [-14, -6], [-5, -14]], { pen, seed: 73, fill: '#ffd36b', w: 0.6, reg: 1 });
    h += line([[0, 0], [0, -14]], { pen, seed: 74, w: 0.8 }) + line([[0, 0], [11, 6]], { pen, seed: 75, w: 0.8 });
    h += line([[-30, 56], [-38, 68]], { pen, seed: 76, w: 0.9 }) + line([[30, 56], [38, 68]], { pen, seed: 77, w: 0.9 });
    return `<g transform="translate(${x} ${y}) scale(${s})">${h}</g>`;
  };
  const bowl = (x, y, s, pen) => { // rice bowl with a mound of rice and chopsticks
    let h = '';
    h += body([[-60, -20], [-30, -64], [0, -74], [30, -64], [60, -20], [40, 14], [0, 18], [-40, 14]].map(([a, b]) => [a, b - 20]), { pen, seed: 80, fill: '#fff', w: 0.9, reg: 1 });
    h += tick(-20, -62, -14, -50, '#e6e6e6', 2) + tick(8, -66, 14, -54, '#e6e6e6', 2) + tick(-4, -78, 2, -68, '#e6e6e6', 2);
    h += body([[-68, -22], [68, -22], [58, 22], [30, 44], [0, 48], [-30, 44], [-58, 22]], { pen, seed: 81, fill: '#cfe6ee', w: 1, reg: 1 });
    h += line([[-42, -4], [42, -4]], { pen: BR, seed: 82, w: 0.35, color: '#ffffff' }) + dot(-18, 18, 3, '#ffffff') + dot(14, 24, 3, '#ffffff') + dot(30, 8, 3, '#ffffff');
    h += line([[34, -62], [78, -108]], { pen, seed: 83, w: 0.9, color: '#c9a37a' }) + line([[44, -58], [90, -100]], { pen, seed: 84, w: 0.9, color: '#c9a37a' });
    return `<g transform="translate(${x} ${y}) scale(${s})">${h}</g>`;
  };
  const moon = (x, y, s, pen) => body([[0, -56], [-34, -42], [-52, -6], [-40, 36], [-4, 56], [30, 50], [8, 34], [-6, 4], [4, -26], [28, -44]].map(([a, b]) => [x + a * s, y + b * s]), { pen, seed: 90, fill: '#ffe8a0', w: 0.9, reg: 1 });
  const bigOK = (x, y, size, rot = 0) => `<g transform="translate(${x} ${y}) rotate(${rot})"><text font-family="Mali" font-weight="600" font-size="${size}" fill="#b3b5ee" stroke="#b3b5ee" stroke-width="${size * 0.07}" stroke-linejoin="round" text-anchor="middle" font-style="italic">OK</text></g>`;
  const mintOK = (x, y, s) => { // inflated mint letters: dark outline underneath, mint fill + mint stroke on top
    const t = (ch, dx, dy, rot, size) => `<g transform="translate(${dx} ${dy}) rotate(${rot})" font-family="Mali" font-weight="600" font-size="${size}" text-anchor="middle">` +
      `<text fill="#4a3b3b" stroke="#4a3b3b" stroke-width="9" stroke-linejoin="round">${ch}</text><text fill="#bfe6e0" stroke="#bfe6e0" stroke-width="3.5" stroke-linejoin="round">${ch}</text>` +
      `<text fill="#f1fffd" stroke="#f1fffd" stroke-width="0" opacity=".0">${ch}</text></g>`;
    return `<g transform="translate(${x} ${y}) scale(${s})">${t('O', 0, 0, -6, 104)}${t('K', 4, 84, 4, 100)}</g>`;
  };
  const crown = (x, y, s, rot, pen) => body([[-14, 8], [-16, -10], [-8, -2], [0, -14], [8, -2], [16, -10], [14, 8]].map(([a, b]) => [a * s, b * s]).map(([a, b]) => [x + a, y + b]), { pen, seed: 95, fill: '#f6a37f', w: 0.65, reg: 0.8 });
  const chick = (x, y, s, pen) => { // tiny yellow chick buddy
    let h = body(ell(0, -22, 30, 26, 12, 6), { pen, seed: 96, fill: '#fff0b0', w: 0.95, reg: 1.2 });
    h += dot(-10, -26, 2.6, '#1d1d1d') + dot(10, -26, 2.6, '#1d1d1d') + body([[-5, -20], [0, -22], [5, -20], [0, -14]], { pen, seed: 97, fill: '#f6a05a', w: 0.45, reg: 0.5 });
    h += blush(-19, -17, 6, 4, { blur: 0.6 }) + blush(19, -17, 6, 4, { blur: 0.6 });
    h += line([[-3, -48], [-6, -58]], { pen, seed: 98, w: 0.7 }) + line([[3, -48], [7, -57]], { pen, seed: 99, w: 0.7 });
    h += line([[-8, -2], [-8, 4]], { pen, seed: 100, w: 0.8 }) + line([[8, -2], [8, 4]], { pen, seed: 101, w: 0.8 });
    return `<g transform="translate(${x} ${y}) scale(${s})">${h}</g>`;
  };
  const pot = (x, y, s, pen, cols) => { // flower + stem group
    let h = '';
    cols.forEach(([dx, dy, r, c, d, rot], i) => { h += flower(x + dx * s, y + dy * s, r * s, { pen, color: c, deep: d, seed: 110 + i, rot, stem: [x + dx * s * 0.5, y + 48 * s], bend: dx > 0 ? 6 : -6, leaf: dx > 0 ? -0.5 : Math.PI + 0.5 }); });
    return h;
  };
  const cheek = (x, y, w, h, n = 3) => blush(x, y, w, h, { ticks: n });

  // --- the 18 stickers ----------------------------------------------------------
  const S = [];
  // Row 1: cat, brown pen, heavy brush text
  S.push(() => critter({ kind: 'cat', x: 130, y: 312, s: 1.02, eyes: 'happy', mouth: 'open', arms: { l: [135, 56, 30], r: [135, 56, 30] }, seed: 1 }) +
    text(['ฮัล', 'โหล'], 300, 118, 66, { style: 'brush', pen: BR, lh: 1.05 }));
  S.push(() => critter({ kind: 'cat', x: 120, y: 312, s: 1.02, eyes: 'dot', mouth: 'o', mx: 0, armsFront: true, shY: 0.55, arms: { l: [-48, 50, 26], r: [-48, 50, 26] }, seed: 2,
    front: () => tick(-92, -52, -104, -44, '#9a8d88', 2.5) + tick(92, -52, 104, -44, '#9a8d88', 2.5) }) +
    text(['หิว', 'จัง'], 300, 124, 66, { style: 'brush', pen: BR, lh: 1.05 }) + `<path d="M208 108q8 14 0 24q-8 -10 0 -24z" fill="#a8dcf3"/>`);
  S.push(() => critter({ kind: 'cat', x: 118, y: 312, s: 1.0, eyes: 'closed', mouth: 'open', tilt: -5, arms: { l: [20, 40], r: [20, 40] }, seed: 3, patchSide: -1 }) +
    text('z', 262, 112, 54, { style: 'brush', pen: BR, rot: -10 }) + text('z', 300, 82, 40, { style: 'brush', pen: BR, rot: 8 }) + text('z', 330, 54, 30, { style: 'brush', pen: BR, rot: -6 }) +
    text('ง่วงจัง', 292, 262, 48, { style: 'brush', pen: BR }));
  S.push(() => critter({ kind: 'cat', x: 118, y: 312, s: 1.0, eyes: 'cry', mouth: 'w', armsFront: true, shY: 0.3, arms: { l: [-125, 50, 24], r: [-125, 50, 24] }, seed: 4, patchSide: 1 }) +
    text(['ขอโทษ', 'น้า'], 290, 118, 54, { style: 'brush', pen: BR, lh: 1.08 }) + heart(300, 232, 28, { pen: BR, fill: '#f6b9c8' }));
  S.push(() => critter({ kind: 'cat', x: 138, y: 312, s: 1.0, eyes: 'happy', mouth: 'smile', armsFront: true, seed: 5, patchSide: 0,
    front: () => heart(0, -36, 84, { pen: BR, fill: '#f7a9bf', w: 0.8 }) + paw(-42, -44, 16, 0.8, BR, 7) + paw(42, -44, 16, -0.8, BR, 8) }) +
    text(['รัก', 'นะ'], 312, 122, 62, { style: 'brush', pen: BR, lh: 1.05 }) + heart(268, 236, 24, { pen: BR, fill: '#f6b9c8', rot: 0.3 }));
  S.push(() => glow(170, 160, 150, '#fff0b8', 'gl1') + critter({ kind: 'cat', x: 148, y: 304, s: 1.0, eyes: 'squint', mouth: 'open', tilt: -8, arms: { l: [150, 56, 29], r: [100, 50, 29] }, seed: 6, patchSide: -1 }) +
    sparkle(56, 70, 16, '#f6c75a') + sparkle(300, 76, 12, '#f8d77a') + flower(40, 268, 16, { pen: BR, color: '#f6a9c8', deep: '#e5779f', seed: 31 }) + flower(318, 270, 13, { pen: BR, color: '#ffd98a', deep: '#f0b24f', seed: 32 }) +
    text('เย้~', 318, 170, 52, { style: 'brush', pen: BR, rot: 6 }));

  // Row 2: bear, black pen, thin spaced text on top, flowers / clouds / sparkles
  S.push(() => cloud(48, 130, 80) + cloud(318, 150, 90) + cloud(92, 78, 46) + cloud(290, 84, 48) + sparkle(30, 70, 11, '#f7c3d3') + sparkle(336, 62, 11, '#f7c3d3') + sparkle(48, 200, 9, '#f7c3d3') + sparkle(330, 214, 9, '#f7c3d3') +
    critter({ kind: 'bear', x: 185, y: 312, s: 1.0, eyes: 'dot', mouth: 'tri', armsFront: true, seed: 7,
      front: () => paw(-12, -42, 12, 0.6, BL, 5) + paw(12, -42, 12, -0.6, BL, 6) }) +
    pot(88, 272, 0.9, BL, [[0, -22, 20, PAL.pink, PAL.pinkDeep, 0.1], [-26, 0, 14, '#9fb8ee', '#6f86d6', 0.5], [26, -2, 14, '#f9d4e6', PAL.pinkDeep, 0.3]]) +
    pot(288, 280, 0.8, BL, [[0, -20, 18, PAL.pink, PAL.pinkDeep, 0.2], [-24, 2, 13, '#f9d4e6', PAL.pinkDeep, 0.4], [26, 4, 14, '#9fb8ee', '#6f86d6', 0.1]]) +
    text('สวัสดีค่ะ', 185, 52, 46, { style: 'pen', pen: BL }));
  S.push(() => flower(34, 98, 24, { pen: BL, seed: 41 }) + flower(46, 232, 24, { pen: BL, seed: 42, rot: 0.4 }) + flower(326, 126, 24, { pen: BL, seed: 43, rot: 0.2 }) + flower(332, 246, 24, { pen: BL, seed: 44, rot: 0.6 }) +
    sparkle(300, 86, 10, '#f7c3d3') + sparkle(60, 168, 9, '#f7c3d3') + sparkle(86, 60, 8, '#cfd6f4') +
    critter({ kind: 'bear', x: 190, y: 314, s: 1.04, eyes: 'happy', mouth: 'open', arms: { l: [128, 70, 29], r: [20, 40] }, seed: 8, wide: 1.03 }) +
    crown(74, 192, 1.5, 0, BL) +
    text('รับทราบค่ะ', 190, 46, 44, { style: 'pen', pen: BL }));
  S.push(() => burst(186, 150, 130, 170, 3, -2.7, -2.1, '#f6dc8a', 3, 1) + burst(186, 150, 140, 176, 3, -1.0, -0.4, '#f6dc8a', 3, 2) + sparkle(332, 60, 12, '#a5c6f0') + sparkle(350, 100, 8, '#a5c6f0') + sparkle(34, 56, 11, '#c7defa') +
    critter({ kind: 'bear', x: 150, y: 270, s: 1.0, eyes: 'closed', mouth: 'open', armsFront: true, seed: 9, front: () => paw(-12, -42, 12, 0.6, BL, 5) + paw(12, -42, 12, -0.6, BL, 6) }) +
    chick(300, 238, 0.9, BL) + plaque(190, 268, 330, 86, { pen: BL, seed: 13 }) +
    flower(44, 236, 18, { pen: BL, seed: 51, color: '#b8cdf3', deep: '#7f95db', rot: 0.4 }) + flower(70, 224, 16, { pen: BL, seed: 52, color: PAL.pink, deep: PAL.pinkDeep }) + flower(338, 238, 16, { pen: BL, seed: 53, rot: 0.2 }) +
    text('ขอบคุณค่ะ', 196, 282, 40, { style: 'pen', pen: BL }));
  S.push(() => bigOK(250, 128, 112, -6) + critter({ kind: 'bear', x: 112, y: 312, s: 1.0, eyes: 'happy', mouth: 'open', arms: { l: [20, 40], r: [135, 64, 27] }, seed: 10, wide: 1.0 }) +
    text('ค่ะ', 318, 184, 44, { style: 'pen', pen: BL }) + flower(50, 74, 18, { pen: BL, seed: 54 }) + flower(240, 250, 18, { pen: BL, seed: 55, color: PAL.pink, deep: PAL.pinkDeep }) + flower(332, 252, 18, { pen: BL, seed: 56, rot: 0.3 }) +
    sparkle(330, 74, 14, '#f7c3d3') + sparkle(210, 40, 9, '#cfd6f4') + plus(300, 232, 7, '#f7c3d3', 2));
  S.push(() => critter({ kind: 'bear', x: 272, y: 314, s: 0.9, eyes: 'dot', mouth: 'o', arms: { l: [20, 40], r: [20, 40] }, seed: 11, wide: 1.0 }) +
    alarm(112, 226, 1.0, BL) + sparkle(46, 92, 12, '#f7c3d3') + sparkle(332, 90, 11, '#f7c3d3') + `<path d="M330 80q-8 -8 -2 -22" stroke="#f7c3d3" stroke-width="3" fill="none" stroke-linecap="round"/>` +
    burst(122, 218, 76, 100, 3, -2.9, -2.4, BL.color, 2.4, 3) + burst(122, 218, 76, 100, 3, -0.75, -0.3, BL.color, 2.4, 4) +
    text(['ด่วน', 'นะคะ'], 118, 52, 38, { style: 'pen', pen: BL, lh: 1.05 }));
  S.push(() => glow(185, 170, 175, '#fcd3dc', 'gl2') + critter({ kind: 'bear', x: 170, y: 312, s: 1.02, eyes: 'closed', mouth: 'dot', tilt: 3, armsFront: true, seed: 12, front: () => moon(-2, -58, 0.56, BL) }) +
    sparkle(48, 96, 14, '#f5b6c8') + sparkle(318, 80, 12, '#c9d3f5') + sparkle(300, 220, 10, '#f5c0d0') + flower(50, 252, 14, { pen: BL, seed: 57, color: '#b8cdf3', deep: '#7f95db' }) +
    text('ฝันดีค่ะ', 190, 50, 44, { style: 'pen', pen: BL }) + text('z', 292, 138, 30, { style: 'pen', pen: BL, color: '#9aa4d8' }) + text('z', 318, 108, 22, { style: 'pen', pen: BL, color: '#9aa4d8' }));

  // Row 3: pup, grey pen, hand text, hearts
  const hooks = (pen, seed) => ({
    l: line([[-98, -52], [-104, -26], [-82, -12], [-60, -26]], { pen, seed, w: 0.95 }),
    r: line([[98, -52], [104, -26], [82, -12], [60, -26]], { pen, seed: seed + 1, w: 0.95 }),
  });
  S.push(() => critter({ kind: 'pup', x: 150, y: 314, s: 1.12, eyes: 'dot', mouth: 'o', seed: 13, legs: false, front: () => { const h = hooks(GR, 3); return h.l + line([[14, -36], [30, -20], [54, -34]], { pen: GR, seed: 5, w: 0.95 }) + line([[-60, -36], [-36, -24]], { pen: GR, seed: 8, w: 0.95 }); } }) +
    text('?', 40, 70, 52, { style: 'hand', pen: GR, rot: -8 }) + text(['ทำไร', 'อยู่'], 300, 98, 54, { style: 'hand', pen: GR, lh: 1.2, dx: [0, 30] }) + heart(318, 230, 26, { pen: GR, fill: PAL.pink, rot: 0.3 }));
  S.push(() => critter({ kind: 'pup', x: 185, y: 314, s: 1.08, eyes: 'chevron', mouth: 'o', seed: 14, legs: true, front: () => {
      return line([[-98, -60], [-118, -34], [-98, -12], [-70, -28]], { pen: GR, seed: 5, w: 0.95 }) + line([[98, -60], [118, -34], [98, -12], [70, -28]], { pen: GR, seed: 6, w: 0.95 }) +
        `<ellipse cx="-92" cy="-8" rx="30" ry="9" fill="none" stroke="#cfcfcf" stroke-width="4"/><ellipse cx="92" cy="-8" rx="30" ry="9" fill="none" stroke="#cfcfcf" stroke-width="4"/>`; } }) +
    heart(56, 112, 28, { pen: GR, fill: PAL.pink, rot: -0.3 }) + heart(318, 112, 28, { pen: GR, fill: PAL.pink, rot: 0.3 }) + tick(72, 140, 80, 156, GR.color, 2.4) + tick(304, 140, 296, 156, GR.color, 2.4) +
    text('คิดถึงมากๆ', 186, 56, 52, { style: 'hand', pen: GR }));
  S.push(() => mintOK(68, 98, 1.05) + critter({ kind: 'pup', x: 242, y: 314, s: 1.05, eyes: 'chevron', mouth: 'long', seed: 15, legs: true, front: () => okHand(-76, -52, 1.15, GR, -20, 9) + line([[98, -52], [104, -26], [82, -12], [60, -26]], { pen: GR, seed: 8, w: 0.95 }) }) +
    heart(296, 28, 24, { pen: GR, fill: PAL.pink, rot: 0.2 }) + tick(286, 52, 290, 66, GR.color, 2.4));
  S.push(() => critter({ kind: 'pup', x: 230, y: 314, s: 1.06, eyes: 'dot', mouth: 'open', seed: 16, legs: true, front: () => bowl(-70, -8, 0.56, GR) + line([[98, -52], [104, -26], [82, -12], [60, -26]], { pen: GR, seed: 9, w: 0.95 }) }) +
    text(['กิน', 'ข้าว'], 72, 90, 52, { style: 'hand', pen: GR, lh: 1.14 }) + text('กัน', 78, 200, 52, { style: 'hand', pen: GR }) + flower(332, 70, 14, { pen: GR, seed: 45, color: '#ffe6a0', deep: '#f2c04f' }) + heart(40, 262, 22, { pen: GR, fill: PAL.pink, rot: -0.2 }));
  S.push(() => critter({ kind: 'pup', x: 248, y: 314, s: 1.06, eyes: 'dot', mouth: 'dot', seed: 17, legs: true, front: () => line([[-98, -56], [-130, -50], [-150, -48]], { pen: GR, seed: 11, w: 0.95 }) + line([[-150, -48], [-160, -56]], { pen: GR, seed: 12, w: 0.8 }) + line([[98, -52], [104, -26], [82, -12], [60, -26]], { pen: GR, seed: 9, w: 0.95 }) }) +
    text(['จัด', 'ไป'], 60, 110, 70, { style: 'hand', pen: GR, lh: 1.15, dx: [0, 18] }) + flower(138, 56, 15, { pen: GR, seed: 46, color: '#ffe6a0', deep: '#f2c04f' }) + sparkle(318, 40, 12, '#f7d4dc'));
  S.push(() => critter({ kind: 'pup', x: 232, y: 314, s: 1.06, eyes: 'closed', mouth: 'dot', seed: 18, legs: true, front: () => line([[-98, -56], [-110, -30], [-90, -14], [-64, -30]], { pen: GR, seed: 5, w: 0.95 }) + line([[98, -52], [104, -26], [82, -12], [60, -26]], { pen: GR, seed: 9, w: 0.95 }) }) +
    text(['รัก', 'นะ'], 62, 100, 66, { style: 'hand', pen: GR, lh: 1.1, dx: [0, 22] }) + heart(318, 56, 34, { pen: GR, fill: PAL.pink, rot: 0.2 }) + heart(54, 252, 22, { pen: GR, fill: PAL.pink, rot: -0.3 }) + sparkle(334, 120, 9, '#f7d4dc'));

  function sheet(b) {
    SK.boil = b;
    let inner = '';
    S.forEach((fn, i) => { inner += g(fn(), `translate(${(i % 6) * CW} ${Math.floor(i / 6) * CH})`); });
    return svg(CW * 6, CH * 3, inner);
  }
  function one(i) { return (b) => { SK.boil = b; return svg(CW, CH, S[i]()); }; }

  window.STICKERS = { count: S.length, cell: [CW, CH], views: {
    sheet: { w: CW * 6, h: CH * 3, draw: sheet },
    ...Object.fromEntries(S.map((_, i) => ['s' + (i + 1), { w: CW, h: CH, draw: one(i) }])),
    test: { w: 1110, h: 400, draw(b) { SK.boil = b; return svg(1110, 400, critter({ kind: 'cat', x: 185, y: 360, s: 1.4, eyes: 'dot', mouth: 'open' }) + critter({ kind: 'bear', x: 555, y: 360, s: 1.4 }) + critter({ kind: 'pup', x: 925, y: 360, s: 1.4, mouth: 'o' })); } },
  } };
})();
