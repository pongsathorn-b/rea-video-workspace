// Characters, drawn entirely from code. Flat vector look: dark outline, flat fills, one shade, pink blush.
// Each function returns an SVG string. Origins: girl = between the feet; auntie = waist (she stands behind the cart).
(function () {
  const { g, path, circle, ellipse, rect, line, T, lerp, clamp, fmt } = CF;

  const INK = '#2d2a33';
  const SKIN = '#f6d7bf';
  const SKIN_SH = '#e8bea2';
  const BLUSH = '#f19b94';

  // Two-bone IK: shoulder S, hand target H, segment lengths, elbow bends away from the body (side = ±1).
  function ik(S, H, L1, L2, side, bendUp = false) {
    let dx = H[0] - S[0], dy = H[1] - S[1];
    let d = Math.hypot(dx, dy);
    const maxD = L1 + L2 - 0.5;
    if (d > maxD) { dx *= maxD / d; dy *= maxD / d; d = maxD; }
    const a = Math.atan2(dy, dx);
    const c = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const alpha = Math.acos(c);
    const e1 = [S[0] + L1 * Math.cos(a + alpha), S[1] + L1 * Math.sin(a + alpha)];
    const e2 = [S[0] + L1 * Math.cos(a - alpha), S[1] + L1 * Math.sin(a - alpha)];
    // pick the elbow that sits further outward (or lower, for hanging arms)
    const score = (e) => (bendUp ? -e[1] * 0.2 : 0) + side * e[0];
    const E = score(e1) >= score(e2) ? e1 : e2;
    return { E, H: [S[0] + dx, S[1] + dy] };
  }

  // Outlined limb: draw the outline stroke first, then the fill stroke on top.
  function limb(pts, fill, w, { ink = INK, ow = 3 } = {}) {
    const d = 'M' + pts.map((p) => `${fmt(p[0])} ${fmt(p[1])}`).join(' L');
    return path(d, { stroke: ink, strokeWidth: w + ow * 2, fill: 'none', strokeLinecap: 'round', strokeLinejoin: 'round' }) +
      path(d, { stroke: fill, strokeWidth: w, fill: 'none', strokeLinecap: 'round', strokeLinejoin: 'round' });
  }

  function eyes(kind, cx, cy, gap, { size = 1, look = 0, ink = INK } = {}) {
    let out = '';
    for (const sx of [-1, 1]) {
      const x = cx + sx * gap + look;
      if (kind === 'closed') {
        out += path(`M${fmt(x - 7 * size)} ${fmt(cy)} q ${fmt(7 * size)} ${fmt(4 * size)} ${fmt(14 * size)} 0`, { stroke: ink, strokeWidth: 3, fill: 'none', strokeLinecap: 'round' });
      } else if (kind === 'happy') {
        out += path(`M${fmt(x - 8 * size)} ${fmt(cy + 2)} q ${fmt(8 * size)} ${fmt(-10 * size)} ${fmt(16 * size)} 0`, { stroke: ink, strokeWidth: 3.4, fill: 'none', strokeLinecap: 'round' });
      } else {
        const big = kind === 'wide' ? 1.3 : 1;
        out += ellipse(x, cy, 4.6 * size * big, 6.4 * size * big, { fill: ink });
        out += circle(x + 1.6 * size, cy - 2.4 * size, 1.7 * size * big, { fill: '#ffffff' });
      }
    }
    return out;
  }

  function mouth(kind, x, y, { talk = 0, ink = INK } = {}) {
    if (talk > 0.05) {
      return ellipse(x, y + 1, 6 + talk * 2, 2 + talk * 6, { fill: '#9a3b3b', stroke: ink, strokeWidth: 2.4 });
    }
    switch (kind) {
      case 'grin':
        return path(`M${x - 11} ${y - 2} Q ${x} ${y + 14} ${x + 11} ${y - 2} Z`, { fill: '#9a3b3b', stroke: ink, strokeWidth: 2.6, strokeLinejoin: 'round' }) +
          path(`M${x - 5} ${y + 5} Q ${x} ${y + 2} ${x + 5} ${y + 5}`, { fill: '#e07a72', stroke: 'none' });
      case 'o':
        return ellipse(x, y + 2, 5, 6.5, { fill: '#9a3b3b', stroke: ink, strokeWidth: 2.4 });
      case 'flat':
        return path(`M${x - 6} ${y} h12`, { stroke: ink, strokeWidth: 2.6, strokeLinecap: 'round' });
      default: // smile
        return path(`M${x - 8} ${y - 1} q 8 7 16 0`, { stroke: ink, strokeWidth: 2.8, fill: 'none', strokeLinecap: 'round' });
    }
  }

  // ---------------------------------------------------------------- the girl (office worker caught in the rain)
  const HAIR = '#2b2630';
  const HAIR_HI = '#3d3744';
  const SHIRT = '#f3f0e8';
  const SHIRT_SH = '#d6dbe2';
  const SKIRT = '#38425c';
  const SKIRT_SH = '#2c3449';

  const HAND_POSES = {
    down: [[58, -152], [-58, -152]],
    folder: [[66, -392], [-66, -392]],
    wai: [[5, -236], [-5, -236]],
    eat: [[34, -208], [-44, -196]],
    shake: [[70, -160], [-70, -160]],
  };

  function girlHead(P) {
    const hy = -352;
    const hair = path('M -62 -372 C -66 -430 -26 -446 0 -446 C 30 -446 66 -430 62 -372 C 62 -340 66 -312 58 -296 C 46 -290 34 -296 30 -300 L -30 -300 C -34 -296 -46 -290 -58 -296 C -66 -312 -62 -340 -62 -372 Z',
      { fill: HAIR, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' });
    const face = path('M -48 -362 C -48 -398 -24 -410 0 -410 C 24 -410 48 -398 48 -362 C 48 -326 26 -302 0 -302 C -26 -302 -48 -326 -48 -362 Z',
      { fill: SKIN, stroke: INK, strokeWidth: 3 });
    const shade = path('M -46 -348 C -40 -318 -18 -304 0 -304 C 18 -304 40 -318 46 -348 C 40 -326 20 -312 0 -312 C -20 -312 -40 -326 -46 -348 Z', { fill: SKIN_SH, opacity: 0.6 });
    const bangs = path('M -62 -372 C -66 -430 -26 -446 0 -446 C 30 -446 66 -430 62 -372 L 54 -366 C 46 -384 40 -392 34 -396 C 30 -382 20 -376 12 -372 C 14 -384 12 -392 8 -398 C 0 -384 -14 -376 -26 -372 C -22 -382 -22 -390 -24 -396 C -36 -388 -46 -378 -54 -366 Z',
      { fill: HAIR, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' });
    const shine = path('M -30 -426 C -18 -434 4 -436 20 -430', { stroke: HAIR_HI, strokeWidth: 5, fill: 'none', strokeLinecap: 'round' });
    const brows = P.eyes === 'wide'
      ? path('M -27 -386 q 8 -5 15 -1 M 12 -387 q 7 -4 15 1', { stroke: INK, strokeWidth: 2.6, fill: 'none', strokeLinecap: 'round' })
      : path('M -27 -378 q 8 -3 15 0 M 12 -378 q 7 -3 15 0', { stroke: INK, strokeWidth: 2.6, fill: 'none', strokeLinecap: 'round' });
    const blush = ellipse(-30, -340, 10, 6, { fill: BLUSH, opacity: P.blush }) + ellipse(30, -340, 10, 6, { fill: BLUSH, opacity: P.blush });
    // little drops on wet hair
    let drips = '';
    if (P.wet > 0) {
      for (let i = 0; i < 4; i++) {
        const per = 0.9 + i * 0.23, k = ((P.t + i * 0.37) % per) / per;
        const x = [-58, -40, 44, 60][i], y0 = [-300, -298, -298, -302][i];
        drips += ellipse(x, y0 + k * 120, 2.6, 4.2, { fill: '#cfe3ee', opacity: P.wet * (1 - k) });
      }
    }
    return g({ transform: `rotate(${fmt(P.tilt)} 0 -300)` },
      hair, face, shade, bangs, shine, brows,
      eyes(P.eyes, 0, -356, 19, { look: P.look }),
      blush, mouth(P.mouth, P.look * 0.6, -326, { talk: P.talk }), drips);
  }

  function girl(p) {
    const P = Object.assign({ x: 0, y: 0, s: 1, flip: false, walk: null, tilt: 0, eyes: 'open', mouth: 'smile', blush: 0.55,
      pose: 'down', pose2: null, poseK: 0, look: 0, wet: 0, t: 0, talk: 0, sit: false, sitFoot: 0, bow: 0, folder: true }, p);
    // walk cycle: phase in radians, legs alternate, body bobs
    const ph = P.walk;
    const walking = ph !== null && ph !== undefined;
    const bob = walking ? -Math.abs(Math.sin(ph)) * 7 : 0;

    // hands: blend between two poses
    const A = HAND_POSES[P.pose], B = HAND_POSES[P.pose2 || P.pose];
    const k = P.poseK;
    const hands = [0, 1].map((i) => [lerp(A[i][0], B[i][0], k), lerp(A[i][1], B[i][1], k)]);
    if (walking && (P.pose === 'down')) { hands[0][0] += Math.sin(ph) * 10; hands[1][0] -= Math.sin(ph) * 10; }

    let legs = '';
    if (P.sit) {
      for (const side of [-1, 1]) {
        const hip = [side * 15, -118], knee = [side * 22, -100], foot = [side * 24, P.sitFoot - 10];
        legs += limb([hip, knee, foot], SKIN, 15) + ellipse(foot[0] + 4, foot[1] + 4, 15, 8, { fill: '#26232b', stroke: INK, strokeWidth: 2 });
      }
    } else {
      for (const side of [-1, 1]) {
        const lift = walking ? Math.max(0, Math.sin(ph) * side) : 0;
        const swing = walking ? Math.cos(ph) * side * 12 : 0;
        const hip = [side * 15, -118], foot = [side * 17 + swing, -10 - lift * 22];
        const knee = [lerp(hip[0], foot[0], 0.5) + lift * 8, lerp(hip[1], foot[1], 0.5) - lift * 6];
        legs += limb([hip, knee, foot], SKIN, 15);
        legs += ellipse(foot[0] + 4, foot[1] + 4, 15, 8, { fill: '#26232b', stroke: INK, strokeWidth: 2 });
      }
    }

    const torso = path('M -44 -276 C -50 -270 -52 -250 -48 -222 L -40 -178 L 40 -178 L 48 -222 C 52 -250 50 -270 44 -276 C 30 -284 -30 -284 -44 -276 Z',
      { fill: SHIRT, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' });
    const torsoSh = path('M 20 -276 C 40 -270 48 -250 44 -222 L 38 -182 L 26 -182 C 32 -220 34 -250 20 -276 Z', { fill: SHIRT_SH, opacity: 0.8 });
    const collar = path('M -18 -282 L 0 -258 L 18 -282 M 0 -258 L -14 -266 M 0 -258 L 14 -266', { stroke: INK, strokeWidth: 2.4, fill: 'none', strokeLinejoin: 'round' }) +
      path('M -18 -282 L -4 -262 L -20 -268 Z M 18 -282 L 4 -262 L 20 -268 Z', { fill: '#ffffff', stroke: INK, strokeWidth: 2 });
    const lanyard = path('M -14 -280 L -6 -232 M 14 -280 L 6 -232', { stroke: '#3b6fb6', strokeWidth: 3.2, fill: 'none' }) +
      rect(-11, -234, 22, 28, { rx: 3, fill: '#ffffff', stroke: INK, strokeWidth: 2 }) + rect(-7, -229, 14, 8, { fill: '#9cc0e6' });
    const skirt = path('M -41 -184 L 41 -184 L 50 -110 C 30 -104 -30 -104 -50 -110 Z', { fill: SKIRT, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' }) +
      path('M 14 -184 L 41 -184 L 50 -110 C 42 -108 34 -107 26 -106 Z', { fill: SKIRT_SH });
    const neck = rect(-9, -306, 18, 28, { fill: SKIN_SH, stroke: INK, strokeWidth: 2.4 });

    // arms (shoulder -> elbow -> hand) with IK
    let arms = '', handsSvg = '';
    const sh = [[46, -266], [-46, -266]];
    const bendUp = P.pose === 'folder' || P.pose2 === 'folder';
    [0, 1].forEach((i) => {
      const side = i === 0 ? 1 : -1;
      const { E, H } = ik(sh[i], hands[i], 58, 62, side, bendUp);
      arms += limb([sh[i], E], SHIRT, 20) + limb([E, H], SKIN, 14);
      handsSvg += circle(H[0], H[1], 9.5, { fill: SKIN, stroke: INK, strokeWidth: 2.6 });
    });

    // the folder she holds over her head
    let folder = '';
    const fk = P.pose === 'folder' ? 1 - k : P.pose2 === 'folder' ? k : 0;
    if (P.folder && fk > 0.01) {
      const fy = lerp(-190, -404, fk), rot = lerp(-70, -4, fk), fx = lerp(56, 0, fk);
      folder = g({ transform: T(fx, fy, 1, rot) },
        rect(-84, -10, 168, 20, { rx: 3, fill: '#3e7cc0', stroke: INK, strokeWidth: 3 }),
        rect(-84, -10, 168, 7, { rx: 3, fill: '#5b97d6' }));
    }

    const body = g({},
      legs, skirt, torso, torsoSh, collar, lanyard, neck,
      girlHead(P),
      P.pose === 'wai' || P.pose2 === 'wai' ? '' : '',
      arms, handsSvg, folder);
    const bowRot = P.bow;
    return g({ transform: T(P.x, P.y + bob * P.s, P.s) + (P.flip ? ' scale(-1 1)' : '') },
      g({ transform: `rotate(${fmt(bowRot)} 0 -150)` }, body));
  }

  // ---------------------------------------------------------------- the auntie who runs the noodle cart
  const A_HAIR = '#b5b3bc';
  const A_HAIR_SH = '#8f8d98';
  const A_SHIRT = '#8a6fb0';
  const APRON = '#3f6e5e';

  function auntie(p) {
    const P = Object.assign({ x: 0, y: 0, s: 1, tilt: 0, eyes: 'happy', mouth: 'smile', talk: 0, look: 0, blush: 0.45,
      right: [92, -40], left: [-70, -40], rightTool: 'ladle', toolAngle: 0, t: 0 }, p);
    const head = g({ transform: `rotate(${fmt(P.tilt)} 0 -170)` },
      // bun + hair
      circle(0, -312, 26, { fill: A_HAIR, stroke: INK, strokeWidth: 3 }),
      path('M -58 -232 C -64 -294 -30 -306 0 -306 C 30 -306 64 -294 58 -232 C 54 -250 48 -262 40 -266 C 20 -272 -20 -272 -40 -266 C -48 -262 -54 -250 -58 -232 Z',
        { fill: A_HAIR, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' }),
      path('M -50 -236 C -50 -270 -24 -280 0 -280 C 24 -280 50 -270 50 -236 C 50 -204 28 -182 0 -182 C -28 -182 -50 -204 -50 -236 Z', { fill: SKIN, stroke: INK, strokeWidth: 3 }),
      path('M -52 -250 C -48 -282 -10 -292 10 -288 C -10 -282 -30 -274 -40 -256 Z M 52 -250 C 48 -276 20 -290 2 -288 C 24 -280 40 -270 44 -256 Z', { fill: A_HAIR, stroke: INK, strokeWidth: 2.6, strokeLinejoin: 'round' }),
      path('M -40 -214 C -30 -190 30 -190 40 -214 C 30 -198 -30 -198 -40 -214 Z', { fill: SKIN_SH, opacity: 0.6 }),
      // round glasses
      circle(-19 + P.look, -236, 13, { fill: '#ffffff', fillOpacity: 0.18, stroke: INK, strokeWidth: 2.4 }),
      circle(19 + P.look, -236, 13, { fill: '#ffffff', fillOpacity: 0.18, stroke: INK, strokeWidth: 2.4 }),
      path(`M ${-6 + P.look} -237 h 12`, { stroke: INK, strokeWidth: 2.4 }),
      eyes(P.eyes, 0, -236, 19, { size: 0.85, look: P.look }),
      path('M -27 -258 q 8 -3 15 0 M 12 -258 q 7 -3 15 0', { stroke: '#6e6b75', strokeWidth: 2.6, fill: 'none', strokeLinecap: 'round' }),
      ellipse(-32, -214, 9, 5, { fill: BLUSH, opacity: P.blush }), ellipse(32, -214, 9, 5, { fill: BLUSH, opacity: P.blush }),
      mouth(P.mouth, P.look * 0.6, -203, { talk: P.talk }),
      path('M -16 -192 q 5 3 10 0 M 6 -192 q 5 3 10 0', { stroke: SKIN_SH, strokeWidth: 2, fill: 'none' }));

    const torso = path('M -58 -160 C -70 -150 -74 -110 -70 -60 L -66 20 L 66 20 L 70 -60 C 74 -110 70 -150 58 -160 C 36 -170 -36 -170 -58 -160 Z',
      { fill: A_SHIRT, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' });
    let dots = '';
    const r = CF.rng(42);
    for (let i = 0; i < 26; i++) {
      const x = -60 + r() * 120, y = -156 + r() * 170;
      dots += circle(x, y, 3.2, { fill: '#e7d6f3', opacity: 0.9 });
    }
    const apron = path('M -42 -128 L 42 -128 L 52 20 L -52 20 Z', { fill: APRON, stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' }) +
      path('M -42 -128 L -54 -166 M 42 -128 L 54 -166', { stroke: APRON, strokeWidth: 6 }) +
      rect(-26, -70, 52, 34, { rx: 4, fill: '#356053', stroke: INK, strokeWidth: 2.2 });
    // pha khao ma (checked cloth) over the left shoulder
    const pha = path('M -60 -160 C -40 -170 -24 -168 -18 -160 L -30 -70 L -54 -66 Z', { fill: 'url(#phakhaoma)', stroke: INK, strokeWidth: 2.6, strokeLinejoin: 'round' });
    const neck = rect(-10, -186, 20, 26, { fill: SKIN_SH, stroke: INK, strokeWidth: 2.4 });

    let arms = '';
    const shR = [58, -148], shL = [-58, -148];
    const R = ik(shR, P.right, 64, 66, 1), L = ik(shL, P.left, 64, 66, -1);
    arms += limb([shL, L.E], A_SHIRT, 22) + limb([L.E, L.H], SKIN, 15);
    let tool = '';
    if (P.rightTool === 'ladle') {
      const a = (P.toolAngle * Math.PI) / 180;
      const ex = R.H[0] + Math.sin(a) * 120, ey = R.H[1] + Math.cos(a) * 120;
      tool = line(R.H[0], R.H[1] - 20, ex, ey, { stroke: '#c9ccd2', strokeWidth: 6, strokeLinecap: 'round' }) +
        line(R.H[0], R.H[1] - 20, ex, ey, { stroke: INK, strokeWidth: 1.5, strokeOpacity: 0.35 });
    }
    arms += tool + limb([shR, R.E], A_SHIRT, 22) + limb([R.E, R.H], SKIN, 15);
    const hands = circle(R.H[0], R.H[1], 10, { fill: SKIN, stroke: INK, strokeWidth: 2.6 }) + circle(L.H[0], L.H[1], 10, { fill: SKIN, stroke: INK, strokeWidth: 2.6 });

    return g({ transform: T(P.x, P.y, P.s) }, torso, dots, apron, pha, neck, head, arms, hands);
  }

  // ---------------------------------------------------------------- a cat sleeping under the table
  function cat(p) {
    const P = Object.assign({ x: 0, y: 0, s: 1, t: 0, awake: 0 }, p);
    const tail = Math.sin(P.t * 1.4) * 10;
    const breathe = 1 + Math.sin(P.t * 2.2) * 0.025;
    return g({ transform: T(P.x, P.y, P.s) },
      path(`M 46 -6 C 70 -4 ${80 + tail} -20 ${70 + tail} -34`, { stroke: INK, strokeWidth: 14, fill: 'none', strokeLinecap: 'round' }),
      path(`M 46 -6 C 70 -4 ${80 + tail} -20 ${70 + tail} -34`, { stroke: '#e59a4d', strokeWidth: 8, fill: 'none', strokeLinecap: 'round' }),
      g({ transform: `translate(0 0) scale(1 ${fmt(breathe)})` },
        path('M -52 0 C -56 -40 -20 -52 6 -50 C 40 -48 56 -30 52 0 Z', { fill: '#e59a4d', stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' }),
        path('M -10 -48 C 0 -40 10 -40 20 -47 M 26 -42 C 30 -34 38 -32 44 -34', { stroke: '#c97a33', strokeWidth: 4, fill: 'none', strokeLinecap: 'round' })),
      path('M -66 2 C -72 -24 -60 -40 -40 -40 C -20 -40 -12 -24 -16 2 Z', { fill: '#e59a4d', stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' }),
      path('M -62 -30 L -60 -52 L -46 -38 Z M -30 -38 L -18 -54 L -16 -32 Z', { fill: '#e59a4d', stroke: INK, strokeWidth: 3, strokeLinejoin: 'round' }),
      P.awake > 0.5
        ? circle(-48, -18, 2.6, { fill: INK }) + circle(-30, -18, 2.6, { fill: INK })
        : path('M -54 -18 q 5 4 10 0 M -36 -18 q 5 4 10 0', { stroke: INK, strokeWidth: 2.4, fill: 'none', strokeLinecap: 'round' }),
      path('M -42 -10 l 3 3 l 3 -3', { stroke: INK, strokeWidth: 2, fill: 'none' }),
      ellipse(-54, -10, 5, 3, { fill: BLUSH, opacity: 0.6 }), ellipse(-24, -10, 5, 3, { fill: BLUSH, opacity: 0.6 }));
  }

  window.CHAR = { girl, auntie, cat, INK, limb, ik };
})();
