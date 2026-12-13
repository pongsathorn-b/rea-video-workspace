// Three original chubby critters in the three pens of the sticker kit (needs kit.js):
//   cat  (brown pen)  - folded grey ears, grey patch round one eye, soft rim shading, tick-mark blush
//   bear (black pen)  - round ears, thin even black line, big flat pink blush, small outlined mouth
//   pup  (grey pen)   - thick grey line, body left open at the bottom, floppy pale ears, dot face
// Local coordinates: origin at the feet (bottom centre), body ~ 220 wide, ~ 175 tall.
(function () {
  const { PEN, PAL, spline, pathOf, mochiPts, ell, ink, line, body, soft, blush, heart, sparkle, dot, tick, text } = SK;
  const f1 = (x) => Math.round(x * 10) / 10;

  const FACE = { cat: '#4a3d39', bear: '#1d1d1d', pup: '#1a1313' };

  // ---- face parts ----
  function eyes(kind, cx, cy, gap, o) {
    const pen = o.pen, fc = o.face, r = o.eyeR, hl = o.hl;
    let s = '';
    const one = (x, side) => {
      switch (kind) {
        case 'dot': return dot(x, cy, r, fc) + (hl ? dot(x - r * 0.3, cy - r * 0.35, r * 0.34, '#fff') + dot(x + r * 0.28, cy + r * 0.3, r * 0.15, '#ffffffaa') : '');
        case 'wide': return `<ellipse cx="${x}" cy="${cy}" rx="${r * 1.35}" ry="${r * 1.6}" fill="${fc}"/>` + dot(x - r * 0.4, cy - r * 0.55, r * 0.5, '#fff') + dot(x + r * 0.35, cy + r * 0.45, r * 0.22, '#fff');
        case 'happy': return line([[x - r * 1.5, cy + r * 0.5], [x, cy - r * 1.0], [x + r * 1.5, cy + r * 0.5]], { pen, seed: 40 + side, w: 0.85, color: fc });
        case 'closed': return line([[x - r * 1.5, cy - r * 0.3], [x, cy + r * 0.7], [x + r * 1.5, cy - r * 0.3]], { pen, seed: 44 + side, w: 0.85, color: fc });
        case 'chevron': return line([[x + side * r * 1.2, cy - r * 1.2], [x - side * r * 1.2, cy], [x + side * r * 1.2, cy + r * 1.2]], { pen, seed: 48 + side, w: 0.8, color: fc });
        case 'squint': return line([[x + side * r * 1.3, cy - r * 1.1], [x - side * r * 1.1, cy], [x + side * r * 1.3, cy + r * 1.1]], { pen, seed: 52 + side, w: 0.9, color: fc });
        case 'cry': return dot(x, cy, r, fc) + dot(x - r * 0.3, cy - r * 0.35, r * 0.34, '#fff') + `<path d="M${x + side * 1} ${cy + r * 1.3}q${-side * 3} ${r * 2.4} ${-side * 1} ${r * 3.6}q${side * 4} ${-r * 1.2} ${side * 1} ${-r * 3.6}z" fill="#9ed4ef" opacity=".9"/>`;
        case 'dash': return line([[x - r * 1.3, cy], [x + r * 1.3, cy + 0.5]], { pen, seed: 56 + side, w: 0.85, color: fc });
        default: return '';
      }
    };
    s += one(cx - gap, -1) + one(cx + gap, 1);
    return s;
  }
  function mouth(kind, cx, cy, o) {
    const pen = o.pen, fc = o.face, u = o.u;
    switch (kind) {
      case 'w': return line([[cx - u * 7, cy], [cx - u * 3.5, cy + u * 4], [cx, cy + u * 0.5], [cx + u * 3.5, cy + u * 4], [cx + u * 7, cy]], { pen, seed: 60, w: 0.62, color: fc });
      case 'smile': return line([[cx - u * 9, cy], [cx, cy + u * 6], [cx + u * 9, cy]], { pen, seed: 61, w: 0.7, color: fc });
      case 'dot': return `<ellipse cx="${cx}" cy="${cy}" rx="${u * 2}" ry="${u * 2.6}" fill="${fc}"/>`;
      case 'o': return body(ell(cx, cy, u * 4, u * 5.5, 8, 62), { pen, seed: 62, fill: '#f6a8b4', w: 0.55, reg: 0.6 });
      case 'open': return body([[cx - u * 12, cy - u * 3], [cx, cy - u * 5], [cx + u * 12, cy - u * 3], [cx + u * 10, cy + u * 8], [cx, cy + u * 15], [cx - u * 10, cy + u * 8]], { pen, seed: 63, fill: '#f9a9b4', w: 0.62, reg: 0.7 });
      case 'tongue': return body([[cx - u * 9, cy - u * 2], [cx, cy - u * 4], [cx + u * 9, cy - u * 2], [cx + u * 7, cy + u * 8], [cx, cy + u * 12], [cx - u * 7, cy + u * 8]], { pen, seed: 64, fill: '#f7aebb', w: 0.6, reg: 0.7 });
      case 'tri': return body([[cx - u * 10, cy - u * 5], [cx, cy - u * 6], [cx + u * 10, cy - u * 5], [cx + u * 6, cy + u * 7], [cx, cy + u * 9], [cx - u * 6, cy + u * 7]], { pen, seed: 65, fill: '#f6b2bf', w: 0.6, reg: 0.8 });
      case 'long': return `<path d="M${cx - u * 3} ${cy - u * 6}L${cx + u * 3} ${cy - u * 6}L${cx} ${cy + u * 7}Z" fill="#f7b0bb"/>`;
      case 'cat': return line([[cx - u * 9, cy - u * 1], [cx - u * 4.5, cy + u * 3.5], [cx, cy]], { pen, seed: 66, w: 0.6, color: fc }) + line([[cx, cy], [cx + u * 4.5, cy + u * 3.5], [cx + u * 9, cy - u * 1]], { pen, seed: 67, w: 0.6, color: fc });
      default: return '';
    }
  }

  // ---- limbs ----
  // angle a in degrees: 0 hangs down, 90 sticks out sideways, 180 straight up. side -1 left, +1 right.
  function armPts(sx, sy, side, a, len, w) {
    const r = (a * Math.PI) / 180, dx = Math.sin(r) * side, dy = Math.cos(r), nx = -dy * side * -1, ny = dx * side * -1;
    const hx = sx + dx * len, hy = sy + dy * len, mx = sx + dx * len * 0.5, my = sy + dy * len * 0.5;
    return { pts: [[sx + nx * w * 0.5, sy + ny * w * 0.5], [mx + nx * w * 0.55, my + ny * w * 0.55], [hx + nx * w * 0.46, hy + ny * w * 0.46], [hx + dx * w * 0.5, hy + dy * w * 0.5],
      [hx - nx * w * 0.46, hy - ny * w * 0.46], [mx - nx * w * 0.55, my - ny * w * 0.55], [sx - nx * w * 0.5, sy - ny * w * 0.5]], hand: [hx, hy], dir: [dx, dy] };
  }

  // ---- the critter ----
  // o: {kind, x, y, s, eyes, mouth, arms:{l:[a,len], r:[a,len]}, armsFront, tilt, squash, blushOn, patchSide, seed, hold:(svg inserted in front)}
  function critter(o) {
    const kind = o.kind || 'cat', pen = PEN[{ cat: 'brown', bear: 'black', pup: 'grey' }[kind]], face = FACE[kind], seed = o.seed || 1;
    const sx = o.sx == null ? 1 : o.sx, sy = o.sy == null ? 1 : o.sy;
    const rx = 99 * (o.wide || 1), ry = 91 * (o.tall || 1), cy = -(ry + 7);
    const bodyPts = mochiPts(0, cy, rx, ry, { n: kind === 'cat' ? 2.4 : 2.3, N: 16, bottom: -0.03, seed: seed + 2, jit: 0.018 });
    let s = '';
    const eyeR = { cat: 6.2, bear: 3.9, pup: 6.4 }[kind], hl = kind === 'cat';
    const fo = { pen, face, eyeR, hl, u: kind === 'bear' ? 1.15 : 1 };
    const ey = cy + (o.eyeY == null ? (kind === 'pup' ? 0 : 9) : o.eyeY), gap = (kind === 'bear' ? 48 : 50) * (o.wide || 1);

    // feet (behind the body)
    if (kind !== 'pup' && o.feet !== false) {
      for (const sd of [-1, 1]) s += body(ell(sd * 50, -9, 24, 12, 10, seed + 5 + sd), { pen, seed: seed + 6 + sd, w: 0.85, reg: 1 });
    }
    // arms behind the body (hanging / raised) unless armsFront
    const A = o.arms || {}, arms = [];
    const mk = (side, spec) => { if (!spec) return null; const [a, len, w] = spec; return armPts(side * rx * 0.86, cy + ry * (o.shY == null ? 0.12 : o.shY), side, a, len, w || (kind === 'pup' ? 24 : 27)); };
    const L = mk(-1, A.l), R = mk(1, A.r);
    const armSvg = (ar, side) => ar ? body(ar.pts, { pen, seed: seed + 20 + side, w: 0.88, reg: 1 }) : '';

    // ears
    const earSvg = () => {
      if (kind === 'cat') {
        let e = '';
        for (const sd of [-1, 1]) {
          const cx0 = sd * rx * 0.8, cy0 = cy - ry * 0.62;
          const pts = [[cx0 - sd * 22, cy0 - 14], [cx0 + sd * 4, cy0 - 22], [cx0 + sd * 30, cy0 - 6], [cx0 + sd * 36, cy0 + 16], [cx0 + sd * 12, cy0 + 20], [cx0 - sd * 14, cy0 + 8]];
          e += body(pts, { pen, seed: seed + 30 + sd, fill: '#cdcdcd', w: 0.85, reg: 1.4 });
          e += soft([[cx0 - sd * 4, cy0 - 8], [cx0 + sd * 16, cy0 - 2], [cx0 + sd * 10, cy0 + 10]], '#ececec', { blur: 3, op: 0.8, core: false });
        }
        // little curl of fur on top of the head
        e += line([[-6, cy - ry - 4], [-10, cy - ry - 17], [-1, cy - ry - 24], [6, cy - ry - 16], [0, cy - ry - 10]], { pen, seed: seed + 38, w: 0.8 });
        return e;
      }
      if (kind === 'bear') {
        let e = '';
        for (const sd of [-1, 1]) e += body(ell(sd * 76, cy - ry * 0.74, 31, 29, 10, seed + 33 + sd), { pen, seed: seed + 34 + sd, w: 1, reg: 1 });
        return e;
      }
      return '';
    };

    // draw order: feet, arms-behind, ears, body, face, arms-front
    if (!o.armsFront) s += armSvg(L, -1) + armSvg(R, 1);
    s += earSvg();

    // body (+ rim shading)
    const inner = (poly) => {
      const id = 'cl' + Math.floor(seed * 1000 + (o.x || 0) + (o.y || 0) * 7) + kind;
      const sh = pen.shade;
      return `<defs><clipPath id="${id}"><path d="${pathOf(poly)}"/></clipPath><filter id="${id}b" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="${kind === 'bear' ? 5 : 9}"/></filter></defs>` +
        `<g clip-path="url(#${id})"><path d="${pathOf(poly)}" fill="${sh}"/><ellipse cx="${-10 * (o.light || 0.6)}" cy="${cy - ry * 0.18}" rx="${rx * 0.86}" ry="${ry * 0.82}" fill="${pen.fill}" filter="url(#${id}b)"/></g>`;
    };
    const open = kind === 'pup' && o.open !== false;
    if (open) {
      const poly = spline(bodyPts, true, 2.2);
      const thr = -26; // keep the outline only above this y (the bottom is left open, like the reference)
      const n = poly.length; let startIdx = -1;
      for (let i = 0; i < n; i++) { if (poly[i][1] > thr && poly[(i + 1) % n][1] <= thr) { startIdx = (i + 1) % n; break; } }
      const run = []; for (let k = 0; k < n; k++) { const p = poly[(startIdx + k) % n]; if (p[1] > thr) break; run.push(p); }
      s += `<path d="${pathOf(poly)}" fill="${pen.fill}"/>`;
      s += ink(run, { pen, seed, w: 1 });
    } else {
      s += body(bodyPts, { pen, seed, inner, w: 1 });
    }

    // front ears (pup)
    if (kind === 'pup') {
      for (const sd of [-1, 1]) {
        const c = sd * (rx * 0.74), top = cy - ry * 0.78, drop = o.earDrop == null ? 1 : o.earDrop;
        const pts = [[c - sd * 4, top - 8], [c + sd * 18, top + 4], [c + sd * 22, top + 28 * drop], [c + sd * 10, top + 46 * drop], [c - sd * 8, top + 34 * drop], [c - sd * 12, top + 10]];
        s += body(pts, { pen, seed: seed + 36 + sd, fill: '#eeeeee', w: 0.8, reg: 1 });
      }
    } else if (kind === 'cat') {
      // grey patch round one eye
      const ps = o.patchSide == null ? 1 : o.patchSide;
      if (ps) s += soft(ell(ps * gap, ey + 1, 19, 20, 10, seed + 3), '#cfcfcf', { blur: 2.2, op: 0.95 });
    } else if (kind === 'bear') {
      // inner ear tint
      for (const sd of [-1, 1]) s += soft(ell(sd * 76, cy - ry * 0.74 - 2, 11, 10, 8, seed + 4), '#fbdfe4', { blur: 2, op: 0.85, core: false });
    }

    // face
    if (o.blushOn !== false) {
      const by = cy + (kind === 'bear' ? 22 : kind === 'pup' ? 8 : 16);
      if (kind === 'cat') s += blush(-gap - 26, by + 6, 21, 14, { ticks: 3, seed: 3 }) + blush(gap + 26, by + 6, 21, 14, { ticks: 3, seed: 5 });
      if (kind === 'bear') s += blush(-gap - 20, by + 4, 25, 25, { blur: 0.8, op: 1, seed: 3 }) + blush(gap + 20, by + 4, 25, 25, { blur: 0.8, op: 1, seed: 5 });
      if (kind === 'pup') s += blush(-gap - 24, by + 6, 26, 22, { ticks: 2, seed: 3, blur: 1.2 }) + blush(gap + 24, by + 6, 26, 22, { ticks: 2, seed: 5, blur: 1.2 });
    }
    s += eyes(o.eyes || 'dot', 0, ey, gap * (kind === 'bear' ? 0.9 : kind === 'pup' ? 0.74 : 0.9), fo);
    const my = ey + (kind === 'bear' ? 26 : kind === 'pup' ? 18 : 16);
    if (kind === 'cat' && (o.nose !== false)) s += `<path d="M-3.5 ${ey + 8}q3.5 -3 7 0q-3.5 5 -7 0z" fill="#f0a3ae"/>`;
    s += mouth(o.mouth || (kind === 'cat' ? 'w' : kind === 'bear' ? 'tri' : 'dot'), o.mx || 0, my + (kind === 'cat' ? 6 : 0), fo);
    if (kind === 'pup' && o.dotNose !== false) s += dot(0, ey + 6, 3.4, face);
    if (kind === 'pup') {
      // two short legs; lower arcs are drawn by the sticker itself
      if (o.legs !== false) for (const sd of [-1, 1]) s += line([[sd * 62, -34], [sd * 62 + sd * 1, -6]], { pen, seed: seed + 60 + sd, w: 0.95 });
    }

    // arms in front
    if (o.armsFront) s += armSvg(L, -1) + armSvg(R, 1);
    if (o.front) s += o.front({ cy, ry, rx, ey, gap, L, R, pen });

    const K = SK.charScale || 1, tr = `translate(${f1(o.x || 0)} ${f1(o.y || 0)}) rotate(${o.tilt || 0}) scale(${(o.s || 1) * sx * K} ${(o.s || 1) * sy * K})`;
    return `<g transform="${tr}">${s}</g>`;
  }

  // a little round paw (front hands) and the OK hand sign
  function paw(x, y, r, rot, pen, seed = 1) { return body(mochiPts(x, y, r, r * 0.86, { n: 2, N: 10, seed, tilt: rot || 0 }), { pen, seed, w: 0.85, reg: 1 }); }
  function okHand(x, y, s, pen, rot = 0, seed = 1) {
    // palm + three fingers fanned up + a ring made by thumb and index
    let h = '';
    for (const [dx, ang, len] of [[-13, -26, 30], [0, -4, 34], [14, 22, 29]]) {
      const a = (ang * Math.PI) / 180, bx = dx, by = -6, tx = bx + Math.sin(a) * len, ty = by - Math.cos(a) * len, nx = Math.cos(a) * 6.5, ny = Math.sin(a) * 6.5;
      h += body([[bx - nx, by - ny], [tx - nx * 0.9, ty - ny * 0.9], [tx + Math.sin(a) * 6, ty - Math.cos(a) * 6], [tx + nx * 0.9, ty + ny * 0.9], [bx + nx, by + ny]], { pen, seed: seed + dx, w: 0.8, reg: 0.8 });
    }
    h += body(mochiPts(0, 10, 25, 22, { n: 2, N: 10, seed }), { pen, seed: seed + 1, w: 0.85, reg: 1 });
    h += body(mochiPts(-17, -4, 12, 12, { n: 2, N: 10, seed }), { pen, seed: seed + 2, w: 0.8, reg: 0.8 });
    h += ink(mochiPts(-17, -4, 6, 6, { n: 2, N: 8 }).map((p) => p), { pen, seed: seed + 4, closed: true, w: 0.7 });
    return `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${s})">${h}</g>`;
  }
  SK.paw = paw; SK.okHand = okHand;
  SK.critter = critter;
  SK.armPts = armPts;
})();
