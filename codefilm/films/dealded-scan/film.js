// dealded-scan: a 9:16 reel made only with code. Remake of case 005 (a Thai "how I make product pictures for Shopee
// affiliate pins" reel): the same before -> after hook and big outlined Thai captions, but the phone-filming-a-laptop
// tutorial becomes a code-drawn "DealDed scanner" that picks 5 real tech products from dealded.com, shows the numbers,
// validates each one (products.json is written by scripts/dealded/validate.py) and builds the pin picture for it.
(function () {
  const { g, rect, circle, el, path, line, key, clamp, prog, ease, T, mix, fmt, rng } = CF;
  const W = 1080, H = 1920, FPS = 30;
  const BPM = 132, BAR = 240 / BPM, BEAT = BAR / 4;
  const S = { hook: 0, scan: 2, prod: 4, recap: 24, cta: 26, end: 29 };     // section starts, in bars
  const DUR = S.end * BAR;
  const C = { bg0: '#070a14', bg1: '#10182c', rose: '#f43f5e', amber: '#fbbf24', cyan: '#22d3ee', green: '#34d399', ink: '#2d2a33', paper: '#fff8ef', yellow: '#ffd23f' };
  const FUNNEL = [['EXTRA COMM', 832, C.rose], ['คอม ≥ 10%', 350, C.amber], ['คนทำน้อย / ขายดี', 179, C.cyan], ['สายแกดเจ็ต คัดมา', 5, C.green]];

  // what we say about each product: only facts from its dealded.com description
  const COPY = [
    { short: 'สายชาร์จ LOOP mini 240W', brand: 'ANTIMONSTER', scale: 1.15, pastel: ['#ffe3d3', '#dfe7ff'], zoom: [1.9, 150, 0],
      big: ['240W', 'ชาร์จเร็วสูงสุด'], calls: ['ขดสปริง ไม่พันกัน', 'หัว Type-C ทั้งสองข้าง', 'ชาร์จเร็วสุด 240W', '5 สีทูโทน'] },
    { short: 'พัดลมพกพา GFS007', brand: 'GOOJODOQ', scale: 1.0, pastel: ['#ffe0ea', '#e9e2ff'], zoom: [1.6, 0, 110],
      big: ['100', 'ระดับแรงลม ปรับละเอียด'], calls: ['พกไปไหนก็เย็น', 'จอ LED บอกระดับลม', 'ปรับได้ 100 ระดับ', 'มี 4 สีให้เลือก'] },
    { short: 'หูฟัง Simgot EG280', brand: 'SIMGOT', scale: 1.15, pastel: ['#e3e8f2', '#dff6ff'], zoom: [1.6, -120, -130],
      big: ['FPS', 'ฟังเสียงฝีเท้าชัด'], calls: ['faceplate สองสี', 'เงินกระจก / ดำใส', 'สายเกม FPS ต้องมี', 'สายถัก 2-pin ถอดได้'] },
    { short: 'พาวเวอร์แบงค์จิ๋ว 5000mAh', brand: 'GOOJODOQ', scale: 1.0, pastel: ['#dcfff4', '#fff1dc'], zoom: [1.6, 0, 150],
      big: ['100g', 'เบาราว 100 กรัม'], calls: ['จิ๋วพกใส่กระเป๋าเสื้อ', 'หัว Type-C พับเก็บได้', 'ไฟ LED 4 ดวงบอกแบต', 'มี 5 สีให้เลือก'] },
    { short: 'ไฟ RGB หลังจอคอม', brand: 'USB 5V', scale: 1.2, pastel: ['#e6e0ff', '#dff9ff'], zoom: [1.7, 200, 160],
      big: ['USB', 'เสียบ 5V ใช้ได้เลย'], calls: ['ไฟสาดหลังจอ ลดล้าตา', 'คลิปหนีบขอบจอ', 'เสียบ USB ใช้ได้ทันที', 'โต๊ะเกมมิ่งมีมิติ'] },
  ];
  let DATA = null;  // products.json (validated)

  // ---------------------------------------------------------------- text helpers
  const ZW = /[\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]/;
  function tw(s, size) {                    // rough advance width of a Kanit string
    let w = 0;
    for (const ch of s) {
      if (ZW.test(ch)) continue;
      if (ch === ' ') w += 0.26; else if (/[A-Z0-9฿%]/.test(ch)) w += 0.6; else if (/[a-z]/.test(ch)) w += 0.5;
      else if (/[\u0E00-\u0E7F]/.test(ch)) w += 0.56; else w += 0.45;
    }
    return w * size;
  }
  const txt = (x, y, s, size, o = {}) => el('text', { x, y, fontFamily: 'Kanit', fontWeight: o.w || 500, fontSize: size, fill: o.fill || '#fff',
    textAnchor: o.anchor || 'start', opacity: o.op, stroke: o.stroke, strokeWidth: o.sw, paintOrder: o.stroke ? 'stroke' : undefined,
    strokeLinejoin: 'round', letterSpacing: o.ls, transform: o.tr }, esc(s));
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const money = (v) => '฿' + (Math.abs(v - Math.round(v)) < 0.005 ? Math.round(v).toLocaleString('en-US') : v.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 2 }));
  const pop = (t, t0, d = 0.22) => (t < t0 ? 0 : ease.outBack(clamp((t - t0) / d)));

  // reference-style caption: big white text, thick black outline, [keywords] in yellow, hard pop-in
  function caption(t, t0, t1, s, y = 300) {
    if (t < t0 || t >= t1) return '';
    const size = 68, parts = s.split(/(\[[^\]]+\])/).filter(Boolean);
    const plain = parts.map((p) => p.replace(/[\[\]]/g, '')).join('');
    const sc = Math.min(1, 980 / tw(plain, size));
    const k = 0.82 + 0.18 * ease.outBack(clamp((t - t0) / 0.16));
    const spans = parts.map((p) => p.startsWith('[') ? `<tspan fill="${C.yellow}">${esc(p.slice(1, -1))}</tspan>` : esc(p)).join('');
    return g({ transform: `${T(W / 2, y)} scale(${fmt(k * sc)})` },
      el('text', { x: 0, y: 0, fontFamily: 'Kanit', fontWeight: 600, fontSize: size, fill: '#fff', textAnchor: 'middle', stroke: '#06070c',
        strokeWidth: 16, paintOrder: 'stroke', strokeLinejoin: 'round' }, spans));
  }

  // ---------------------------------------------------------------- shared pieces
  function defs(t) {
    return `<defs>
      <linearGradient id="bgG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${C.bg1}"/><stop offset="1" stop-color="${C.bg0}"/></linearGradient>
      <radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.55"/></radialGradient>
      <filter id="wire" x="-20%" y="-20%" width="140%" height="140%"><feColorMatrix type="matrix" values="0 0 0 0 0.37  0 0 0 0 0.95  0 0 0 0 1  0 0 0 0.28 0"/></filter>
      <filter id="glow" filterUnits="userSpaceOnUse" x="-200" y="-200" width="1480" height="2320"><feGaussianBlur stdDeviation="10"/></filter>
      <filter id="soft" filterUnits="userSpaceOnUse" x="-200" y="-200" width="1480" height="2320"><feGaussianBlur stdDeviation="22"/></filter>
      <filter id="toR"><feColorMatrix type="matrix" values="1 0 0 0 0.2  0 0 0 0 0  0 0 0 0 0.1  0 0 0 0.6 0"/></filter>
      <filter id="toC"><feColorMatrix type="matrix" values="0 0 0 0 0  0 1 0 0 0.3  0 0 1 0 0.4  0 0 0 0.6 0"/></filter>
      <filter id="shadow" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="24" stdDeviation="24" flood-color="#000" flood-opacity="0.55"/></filter>
    </defs>`;
  }

  function background(t) {
    let grid = '';
    const hy = 1180, off = (t * 0.9) % 1;
    for (let i = 0; i < 14; i++) {                         // perspective floor lines, scrolling toward camera
      const z = (i + off) / 14, y = hy + (H - hy) * z * z;
      grid += line(0, y, W, y, { stroke: C.cyan, strokeOpacity: 0.05 + 0.18 * z, strokeWidth: 1 + 1.5 * z });
    }
    for (let i = -10; i <= 10; i++) grid += line(W / 2 + i * 30, hy, W / 2 + i * 260, H, { stroke: C.cyan, strokeOpacity: 0.1, strokeWidth: 1.5 });
    let dots = '';
    const r = rng(42);
    for (let i = 0; i < 70; i++) {
      const x = r() * W, y0 = r() * H, sp = 10 + r() * 30, y = (y0 - t * sp + H * 10) % H;
      dots += circle(x, y, 1 + r() * 2.2, { fill: r() > 0.7 ? C.rose : '#9fb4ff', opacity: 0.12 + r() * 0.3 });
    }
    return rect(0, 0, W, H, { fill: 'url(#bgG)' }) + grid + dots +
      circle(W / 2, 760, 520, { fill: C.rose, opacity: 0.06, filter: 'url(#soft)' });
  }

  function pill(x, y, s = 1, r = -35) {         // the DealDed capsule logo, drawn
    return g({ transform: T(x, y, s, r) },
      rect(-46, -20, 92, 40, { rx: 20, fill: '#ffffff', stroke: '#0b0d18', strokeWidth: 4 }),
      path('M0 -20 L-26 -20 A20 20 0 0 0 -26 20 L0 20 Z', { fill: C.rose }),
      rect(-38, -13, 30, 7, { rx: 3.5, fill: '#ffffff', opacity: 0.45 }));
  }

  function header(t, active) {
    let pips = '';
    for (let i = 0; i < 5; i++) {
      const on = i < active, cur = i === active;
      pips += circle(760 + i * 54, 100, cur ? 17 : 13, { fill: on ? C.green : cur ? C.rose : 'none', stroke: on ? C.green : cur ? C.rose : '#4b5878', strokeWidth: 4 });
    }
    return g({}, rect(0, 0, W, 190, { fill: '#05070e', opacity: 0.55 }),
      pill(96, 100, 0.9), txt(150, 116, 'DealDed', 48, { w: 600 }),
      rect(352, 76, 118, 48, { rx: 12, fill: C.rose }), txt(411, 112, 'SCAN', 32, { w: 600, anchor: 'middle', ls: 3 }), pips);
  }

  const watermark = (op = 1) => txt(W / 2, 1888, 'dealded.com', 30, { anchor: 'middle', fill: '#c7d2ee', op: 0.55 * op, w: 400, ls: 2 });

  function corners(x, y, w, h, c, L = 46, sw = 6) {
    return path(`M${x} ${y + L}V${y}H${x + L}M${x + w - L} ${y}H${x + w}V${y + L}M${x + w} ${y + h - L}V${y + h}H${x + w - L}M${x + L} ${y + h}H${x}V${y + h - L}`,
      { stroke: c, strokeWidth: sw, fill: 'none', strokeLinecap: 'round' });
  }

  // ---------------------------------------------------------------- the pin picture: 4 panels + hand callouts
  function heart(x, y, s, c) { return path('M0 8 C -14 -6, -6 -18, 0 -9 C 6 -18, 14 -6, 0 8 Z', { transform: T(x, y, s), fill: c }); }
  function poster(i, lt, t, born = 0) {
    const cp = COPY[i], PW = 920, gap = 14, P = (PW - 3 * gap) / 2, top = 118;
    const panel = (k, px, py, inner, bg) => {
      const id = `pc${i}_${k}`;
      return el('clipPath', { id }, rect(px, py, P, P, { rx: 18 })) + g({ clipPath: `url(#${id})` }, rect(px, py, P, P, { fill: bg }), inner);
    };
    const pos = [[gap, top], [gap * 2 + P, top], [gap, top + gap + P], [gap * 2 + P, top + gap + P]];
    const cx = (k) => pos[k][0] + P / 2, cy = (k) => pos[k][1] + P / 2;
    const art = (k, s, o = {}, dx = 0, dy = 0) => g({ transform: T(cx(k) + dx, cy(k) + dy, s) }, ART[i](t, o));
    const [zs, zx, zy] = cp.zoom;
    let variants = '';
    const nv = Math.min(3, ART_VARIANTS[i]);
    for (let v = 0; v < nv; v++) variants += art(3, 0.3, { c: v, still: true }, (v - (nv - 1) / 2) * 135, v % 2 ? 40 : -30);
    const inner = panel(0, ...pos[0], art(0, 0.56 * cp.scale, {}), cp.pastel[0]) +
      panel(1, ...pos[1], art(1, 0.56 * zs, {}, -zx * 0.56 * zs, -zy * 0.56 * zs), cp.pastel[1]) +
      panel(2, ...pos[2], g({}, rect(pos[2][0], pos[2][1], P, P, { fill: '#171b2b' }),
        txt(cx(2), cy(2) + 40, cp.big[0], tw(cp.big[0], 150) > P - 40 ? 150 * (P - 40) / tw(cp.big[0], 150) : 150, { w: 600, anchor: 'middle', fill: C.yellow }),
        txt(cx(2), cy(2) + 110, cp.big[1], 34, { anchor: 'middle', fill: '#fff', w: 500 })), '#171b2b') +
      panel(3, ...pos[3], variants, '#fff4e6');
    // callouts: dark hand-written text with a white halo, a curved arrow and an underline squiggle (as in the reference)
    let calls = '';
    const anchor = [[24, 62, 'start'], [P - 24, P - 40, 'end'], [24, 62, 'start'], [P - 24, P - 40, 'end']];
    for (let k = 0; k < 4; k++) {
      const a = pop(lt, born + 0.12 + k * BEAT, 0.25);
      if (a <= 0) continue;
      const [ax, ay, an] = anchor[k], x = pos[k][0] + ax, y = pos[k][1] + ay, w = tw(cp.calls[k], 34);
      const sx = an === 'start' ? x : x - w, ex = an === 'start' ? x + 40 : x - 40;
      const arrow = an === 'start' ? `M${sx + 30} ${y + 18} C ${sx + 10} ${y + 80}, ${sx + 60} ${y + 120}, ${sx + 120} ${y + 130}`
        : `M${x - 30} ${y - 46} C ${x - 10} ${y - 110}, ${x - 60} ${y - 150}, ${x - 130} ${y - 160}`;
      const head = an === 'start' ? [sx + 120, y + 130, 10] : [x - 130, y - 160, 190];
      const sq = `M${sx} ${y + 12} q ${w / 8} 8 ${w / 4} 0 t ${w / 4} 0 t ${w / 4} 0 t ${w / 4} 0`;
      calls += g({ opacity: clamp(a * 1.5), transform: `translate(${fmt(x)} ${fmt(y)}) scale(${fmt(0.6 + 0.4 * a)}) translate(${fmt(-x)} ${fmt(-y)})` },
        path(arrow, { stroke: '#fff', strokeWidth: 9, fill: 'none', strokeLinecap: 'round' }),
        path(arrow, { stroke: C.ink, strokeWidth: 4, fill: 'none', strokeLinecap: 'round' }),
        path('M-14 -9 L0 0 L-14 9', { transform: `translate(${head[0]} ${head[1]}) rotate(${head[2]})`, stroke: C.ink, strokeWidth: 4, fill: 'none', strokeLinecap: 'round' }),
        path(sq, { stroke: k === 2 ? C.rose : '#ff9f1c', strokeWidth: 5, fill: 'none', strokeLinecap: 'round' }),
        txt(x, y, cp.calls[k], 34, { anchor: an, fill: C.ink, w: 600, stroke: '#fff', sw: 8 }), heart(an === 'start' ? sx + w + 22 : sx - 22, y - 14, 1.1, C.rose));
    }
    const title = `ป้ายยา! ${cp.short}`;
    const ts = Math.min(46, 46 * (PW - 60) / tw(title, 46));
    return g({ filter: 'url(#shadow)' }, rect(0, 0, PW, top + 2 * P + 2 * gap, { rx: 28, fill: C.paper })) + inner + calls +
      txt(PW / 2, 78, title, ts, { anchor: 'middle', fill: C.ink, w: 600 }) +
      path(`M${PW / 2 - 160} 94 q 40 10 80 0 t 80 0 t 80 0 t 80 0`, { stroke: C.rose, strokeWidth: 5, fill: 'none', strokeLinecap: 'round' });
  }
  const POSTER_H = 118 + 2 * ((920 - 42) / 2) + 28;

  // ---------------------------------------------------------------- scenes (lt = time since the scene started)
  function hook(t) {
    const lt = t, cut = 2 * BEAT * 2;                     // the "after" lands on bar 1
    let pic;
    if (lt < cut) {
      const z = 1 + 0.04 * lt;
      pic = g({ transform: `${T(540, 1010)} scale(${fmt(z)})` },
        rect(-430, -430, 860, 860, { fill: '#ffffff', stroke: '#d9dbe2', strokeWidth: 3 }),
        txt(-400, -380, 'รูปจากหน้าร้าน', 34, { fill: '#8a8f9c', w: 400 }),
        g({ transform: T(0, 20, 1.1) }, ART[0](0, { still: true })));
      const gl = prog(lt, cut - 0.18, cut);               // glitch out
      if (gl > 0) pic = g({ filter: 'url(#toR)', transform: T(-16 * gl, 0) }, pic) + g({ filter: 'url(#toC)', transform: T(16 * gl, 6 * gl) }, pic) + g({ opacity: 1 - gl }, pic);
    } else {
      const k = ease.outBack(clamp((lt - cut) / 0.3));
      pic = g({ transform: `translate(540 ${fmt(1010)}) scale(${fmt(0.85 + 0.15 * k)}) rotate(${fmt(-2 * k)}) translate(-460 ${-POSTER_H / 2})` }, poster(0, lt, t, cut));
    }
    const flash = Math.max(0, 1 - Math.abs(lt - cut) / 0.12);
    return background(t) + pic + rect(0, 0, W, H, { fill: '#fff', opacity: 0.85 * flash }) +
      caption(t, 0.05, cut, 'รูปสินค้าธรรมดา[แบบนี้]', 330) + caption(t, cut, 2 * BAR, 'กลายเป็น[แบบนี้] ด้วยโค้ดล้วน', 330);
  }

  function scan(t) {
    const lt = t - S.scan * BAR;
    const n = Math.round(1265 * ease.outCubic(prog(lt, 0.15, 1.2)));
    // radar
    const r = rng(9);
    let blips = '';
    const sweep = (lt * 260) % 360;
    for (let i = 0; i < 46; i++) {
      const a = r() * 360, d = 60 + r() * 250, age = ((sweep - a) % 360 + 360) % 360;
      blips += circle(540 + Math.cos(a * Math.PI / 180) * d, 720 + Math.sin(a * Math.PI / 180) * d, 7, { fill: r() > 0.85 ? C.rose : C.cyan, opacity: clamp(1 - age / 200) * 0.9 });
    }
    const radar = g({ opacity: 1 - 0.6 * prog(lt, BAR - 0.2, BAR + 0.2) },
      [100, 200, 320].map((rr) => circle(540, 720, rr, { fill: 'none', stroke: C.cyan, strokeOpacity: 0.35, strokeWidth: 3 })).join(''),
      path(`M540 720 L${540 + 320 * Math.cos(sweep * Math.PI / 180)} ${720 + 320 * Math.sin(sweep * Math.PI / 180)}`, { stroke: C.cyan, strokeWidth: 6, strokeLinecap: 'round' }),
      blips,
      txt(540, 760, n.toLocaleString('en-US'), 120, { anchor: 'middle', w: 600, stroke: '#070a14', sw: 12 }),
      txt(540, 830, 'สินค้าบน dealded.com', 38, { anchor: 'middle', fill: '#c7d2ee', w: 400, stroke: '#070a14', sw: 8 }));
    // funnel rows land on the beats of the second bar
    let rows = '';
    FUNNEL.forEach(([label, count, col], k) => {
      const t0 = BAR + k * BEAT, a = pop(lt, t0, 0.2);
      if (a <= 0) return;
      const y = 1110 + k * 165, wbar = 820 * Math.max(0.03, Math.log(count + 1) / Math.log(1266)) * clamp((lt - t0) / 0.3);
      const last = k === FUNNEL.length - 1;
      rows += g({ opacity: clamp(a * 1.4), transform: T(0, (1 - a) * 40) },
        rect(110, y, 860, 130, { rx: 22, fill: last ? '#17281f' : '#121a2e', stroke: last ? C.green : '#2a3656', strokeWidth: last ? 5 : 3 }),
        rect(130, y + 92, wbar, 16, { rx: 8, fill: col }),
        txt(140, y + 68, label, 44, { w: 500 }),
        txt(950, y + 72, count.toLocaleString('en-US'), 58, { anchor: 'end', w: 600, fill: col }));
    });
    return background(t) + header(t, -1) + radar + rows + watermark() +
      caption(t, S.scan * BAR, S.scan * BAR + BAR, 'วันนี้ไม่รู้จะ[ปักอะไร?]') + caption(t, S.scan * BAR + BAR, S.prod * BAR, 'ให้ [DealDed] คัดให้ก่อน');
  }

  function product(t, i) {
    const t0 = (S.prod + 4 * i) * BAR, lt = t - t0, p = DATA.products[i], cp = COPY[i];
    const B1 = BAR, B2 = 2 * BAR, B3 = 3 * BAR;
    const inA = ease.outCubic(clamp(lt / 0.35));
    const posterK = clamp((lt - B3) / 0.35);
    const dim = 0.75 * ease.outCubic(posterK);
    // stage: the product, revealed by a scan line (above the line: drawn, below: cyan wireframe)
    const sy0 = 440, sh = 700, scanY = sy0 + sh * ease.inOutSine(prog(lt, 0.15, 1.45));
    const artG = (o = {}) => g({ transform: T(540, sy0 + sh / 2 + 10, cp.scale) }, ART[i](t, o));
    const stage = g({ transform: T(0, (1 - inA) * 120), opacity: inA },
      rect(70, sy0, 940, sh, { rx: 28, fill: '#0c1222', stroke: '#24304e', strokeWidth: 3 }),
      el('clipPath', { id: `rev${i}` }, rect(70, sy0, 940, scanY - sy0)),
      el('clipPath', { id: `wir${i}` }, rect(70, scanY, 940, sy0 + sh - scanY)),
      el('clipPath', { id: `stg${i}` }, rect(70, sy0, 940, sh, { rx: 28 })),
      g({ clipPath: `url(#stg${i})` },
        g({ clipPath: `url(#wir${i})`, filter: 'url(#wire)' }, artG()),
        g({ clipPath: `url(#rev${i})` }, artG()),
        lt < 1.6 ? g({}, rect(70, scanY - 3, 940, 6, { fill: C.cyan }), rect(70, scanY - 14, 940, 28, { fill: C.cyan, opacity: 0.5, filter: 'url(#glow)' })) : ''),
      corners(70, sy0, 940, sh, C.cyan),
      rect(70, sy0 + sh - 96, 940, 96, { fill: '#05070e', opacity: 0.72 }),
      txt(110, sy0 + sh - 40, cp.short.slice(0, Math.ceil(cp.short.length * clamp((lt - 0.4) / 0.6))), 46, { w: 600 }),
      txt(970, sy0 + sh - 40, cp.brand, 30, { anchor: 'end', fill: '#8fa0c8', w: 400, ls: 2 }),
      rect(100, sy0 + 26, 96, 56, { rx: 14, fill: C.rose }), txt(148, sy0 + 66, `#${i + 1}`, 38, { anchor: 'middle', w: 600 }));
    // stat tiles count up on bar 2
    const k2 = ease.outCubic(clamp((lt - B1) / 0.6));
    const tiles = [['ราคา', money(p.price * k2), '#fff'], ['ค่าคอม', (p.commission_pct * k2).toFixed(p.commission_pct % 1 ? 1 : 0) + '%', C.amber],
      ['ได้ต่อชิ้น', money(Math.round(p.earn_per_sale * k2 * 100) / 100), C.rose]];
    let tl = '';
    tiles.forEach(([lab, val, col], k) => {
      const a = pop(lt, B1 + k * 0.08, 0.25);
      if (a <= 0) return;
      const x = 70 + k * 320, y = 1170;
      tl += g({ opacity: clamp(a * 1.5), transform: `translate(${x + 150} ${y + 85}) scale(${fmt(0.7 + 0.3 * a)}) translate(${-x - 150} ${-y - 85})` },
        rect(x, y, 300, 170, { rx: 24, fill: '#111a30', stroke: k === 2 ? C.rose : '#2a3656', strokeWidth: k === 2 ? 5 : 3 }),
        txt(x + 150, y + 52, lab, 34, { anchor: 'middle', fill: '#9fb0d6', w: 400 }),
        txt(x + 150, y + 132, val, val.length > 6 ? 54 : 64, { anchor: 'middle', fill: col, w: 600 }));
    });
    // badges pop on the beats of bar 2
    let bx = 0, chips = [];
    p.badges.forEach((b) => { const w = tw(b, 36) + 56; chips.push([b, bx, w]); bx += w + 18; });
    let badges = '';
    chips.forEach(([b, x, w], k) => {
      const a = pop(lt, B1 + (k + 1) * BEAT, 0.22);
      if (a <= 0) return;
      const col = b === 'EXTRA COMM' ? C.rose : b === 'คอมสูง' ? C.amber : b === 'ขายดี' ? '#fb923c' : C.cyan;
      const X = (W - bx + 18) / 2 + x, Y = 1372;
      badges += g({ transform: `translate(${fmt(X + w / 2)} ${Y + 34}) scale(${fmt(a)}) translate(${fmt(-X - w / 2)} ${-Y - 34})` },
        rect(X, Y, w, 68, { rx: 34, fill: col }), txt(X + w / 2, Y + 47, b, 36, { anchor: 'middle', w: 600, fill: col === C.amber || col === C.cyan ? '#0b0d18' : '#fff' }));
    });
    // validation checklist on bar 3, then the stamp
    const checks = [['อยู่ในลิสต์ DealDed', `${DATA.catalogue_size.toLocaleString('en-US')} รายการ`],
      ['ลิงก์ /go → Shopee', `302 ✓`], ['sub_id ตรงร้าน+สินค้า', `item ${String(p.item_id).slice(-6)}`],
      ['คอม ≥ 10% จริง', `${p.commission_pct}%`]];
    let cl = '';
    checks.forEach(([lab, val], k) => {
      const a = pop(lt, B2 + k * BEAT, 0.2);
      if (a <= 0) return;
      const y = 1480 + k * 92, ok = p.checks[['listed', 'redirect', 'sub_id', 'badges'][k]];
      cl += g({ opacity: clamp(a * 1.4), transform: T((1 - a) * -60, 0) },
        rect(70, y, 940, 78, { rx: 18, fill: '#0f1a24', stroke: '#1f3a3a', strokeWidth: 2 }),
        circle(118, y + 39, 24, { fill: ok ? C.green : C.rose }),
        path(ok ? `M106 ${y + 40} l9 9 l17 -19` : `M108 ${y + 29} l20 20 M128 ${y + 29} l-20 20`, { stroke: '#06120c', strokeWidth: 6, fill: 'none', strokeLinecap: 'round' }),
        txt(162, y + 52, lab, 38, { w: 500 }), txt(985, y + 52, val, 32, { anchor: 'end', fill: '#9fe8c9', w: 400 }));
    });
    const st = pop(lt, B2 + 3 * BEAT + BEAT / 2, 0.3);
    const stamp = st > 0 ? g({ transform: `translate(800 ${sy0 + 150}) rotate(-12) scale(${fmt(2.2 - 1.2 * st)})`, opacity: clamp(st * 2) },
      rect(-170, -62, 340, 124, { rx: 20, fill: 'none', stroke: C.green, strokeWidth: 10 }),
      txt(0, 22, 'ผ่าน ✓ ปักได้', 62, { anchor: 'middle', w: 600, fill: C.green })) : '';
    // bar 4: the pin picture flies in over everything
    let post = '';
    if (posterK > 0) {
      const k = ease.outBack(posterK);
      post = g({ transform: `translate(540 ${fmt(1000 + (1 - k) * 700)}) rotate(${fmt(-6 + 4 * k)}) scale(${fmt(0.62 + 0.38 * k)}) translate(-460 ${-POSTER_H / 2})` }, poster(i, lt, t, B3)) +
        g({ opacity: clamp((lt - B3 - 0.5) / 0.3) }, rect(170, 1600, 740, 84, { rx: 42, fill: '#0b1020', stroke: C.rose, strokeWidth: 4 }),
          txt(540, 1655, `ลิงก์ → dealded.com/go/${p.short_code}`, 36, { anchor: 'middle', w: 500 }));
    }
    const caps = [
      [0, B1, `[#${i + 1}] ${cp.short}`], [B1, B2, `ขาย 1 ชิ้น ได้ [${money(p.earn_per_sale)}]` + (p.earn_per_sale > 300 ? ' !!' : '')],
      [B2, B3, 'เช็คครบ [4 ข้อ] ผ่าน!'], [B3, 4 * BAR, 'ทำรูปแบบนี้ [ปักตะกร้า]ได้เลย']];
    return background(t) + header(t, i) + stage + tl + badges + cl + stamp +
      rect(0, 0, W, H, { fill: '#05070e', opacity: dim }) + post + watermark(1 - posterK) +
      caps.map(([a, b, s]) => caption(t, t0 + a, t0 + b, s)).join('');
  }

  function recap(t) {
    const t0 = S.recap * BAR, lt = t - t0;
    let rows = '';
    DATA.products.forEach((p, i) => {
      const a = pop(lt, i * BEAT, 0.25);
      if (a <= 0) return;
      const y = 470 + i * 196;
      rows += g({ opacity: clamp(a * 1.4), transform: T((1 - a) * 80, 0) },
        rect(70, y, 940, 170, { rx: 26, fill: '#111a30', stroke: '#2a3656', strokeWidth: 3 }),
        el('clipPath', { id: `rc${i}` }, circle(160, y + 85, 66)), circle(160, y + 85, 66, { fill: COPY[i].pastel[0] }),
        g({ clipPath: `url(#rc${i})` }, g({ transform: T(160, y + 90, 0.17 * COPY[i].scale) }, ART[i](t, { still: true }))),
        txt(250, y + 74, COPY[i].short, 42, { w: 600 }), txt(250, y + 126, `${money(p.price)} · คอม ${p.commission_pct}%`, 32, { fill: '#9fb0d6', w: 400 }),
        txt(985, y + 104, money(p.earn_per_sale), 50, { anchor: 'end', fill: C.rose, w: 600 }),
        circle(985 - tw(money(p.earn_per_sale), 50) - 40, y + 88, 18, { fill: C.green }));
    });
    const total = DATA.products.reduce((s, p) => s + p.earn_per_sale, 0);
    const kt = ease.outCubic(clamp((lt - 5 * BEAT) / 0.8));
    const tot = kt > 0 ? g({ opacity: clamp(kt * 3) },
      rect(70, 1470, 940, 190, { rx: 30, fill: '#1c0f18', stroke: C.rose, strokeWidth: 6 }),
      txt(120, 1546, 'ขายได้ตัวละ 1 ชิ้น', 40, { fill: '#f6c4cf', w: 400 }),
      txt(120, 1622, 'ค่าคอมรวม', 48, { w: 600 }),
      txt(970, 1620, money(Math.round(total * kt * 100) / 100), 96, { anchor: 'end', w: 600, fill: C.yellow })) : '';
    return background(t) + header(t, 5) + rows + tot + watermark() +
      caption(t, t0, t0 + BAR, '5 ตัวนี้ [ผ่านหมด] 5/5') + caption(t, t0 + BAR, t0 + 2 * BAR, `รวมค่าคอม [${money(Math.round(total))}]`);
  }

  function cta(t) {
    const t0 = S.cta * BAR, lt = t - t0;
    const a = ease.outBack(clamp(lt / 0.5)), b = pop(lt, BEAT * 2, 0.3), c = pop(lt, BAR, 0.3), d = pop(lt, BAR + BEAT * 2, 0.3);
    const pulse = 1 + 0.04 * Math.sin(lt * 8);
    const out = clamp((DUR - t) / 0.6);
    return g({ opacity: out }, background(t),
      circle(540, 760, 300, { fill: C.rose, opacity: 0.18 * a, filter: 'url(#soft)' }),
      pill(540, 760, 3.2 * a, -35 + 360 * (1 - a)),
      g({ opacity: clamp(b * 1.5) }, txt(540, 1040, 'DealDed', 120 * (0.8 + 0.2 * b), { anchor: 'middle', w: 600 })),
      g({ opacity: clamp(c * 1.5) }, txt(540, 1140, 'ป้ายยา จนกว่าจะแมส', 64, { anchor: 'middle', w: 500, fill: '#f6c4cf' })),
      g({ transform: `translate(540 1330) scale(${fmt(d * pulse)})` }, rect(-330, -70, 660, 140, { rx: 70, fill: C.rose }),
        txt(0, 24, 'dealded.com', 76, { anchor: 'middle', w: 600 })),
      g({ opacity: clamp(d * 1.5) }, txt(540, 1500, 'คัดของน่าปัก อัปเดตให้ทุกวัน', 46, { anchor: 'middle', fill: '#c7d2ee', w: 400 }),
        txt(540, 1566, 'ดูค่าคอม · ดูว่าคนทำเยอะไหม ก่อนโพส', 38, { anchor: 'middle', fill: '#8fa0c8', w: 400 })),
      caption(t, t0 + BAR, DUR, 'ไปคัดต่อที่ [dealded.com]', 330));
  }

  function frame(t) {
    const bar = t / BAR;
    let pic;
    if (bar < S.scan) pic = hook(t);
    else if (bar < S.prod) pic = scan(t);
    else if (bar < S.recap) pic = product(t, Math.floor((bar - S.prod) / 4));
    else if (bar < S.cta) pic = recap(t);
    else pic = cta(t);
    // a quick white wipe on every section cut
    const cuts = [S.scan, ...[0, 1, 2, 3, 4].map((i) => S.prod + 4 * i), S.recap, S.cta].map((b) => b * BAR);
    let wipe = 0;
    for (const c of cuts) wipe = Math.max(wipe, 1 - Math.abs(t - c) / 0.08);
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${defs(t)}${pic}
      ${rect(0, 0, W, H, { fill: 'url(#vig)' })}${rect(0, 0, W, H, { fill: '#fff', opacity: 0.35 * Math.max(0, wipe) })}</svg>`;
  }

  // sound cues, from the same constants that place the picture (audio.py reads out/events.json)
  function events() {
    const ev = [];
    const E = (t, type, extra = {}) => ev.push({ t: +t.toFixed(4), type, ...extra });
    E(0.05, 'pop'); E(2 * BEAT * 2 - 0.18, 'glitch'); E(2 * BEAT * 2, 'boom');
    for (let k = 0; k < 4; k++) E(2 * BEAT * 2 + 0.12 + k * BEAT, 'pop');
    const s = S.scan * BAR;
    E(s, 'whoosh'); E(s + 0.15, 'roll', { dur: 1.05 });
    FUNNEL.forEach((_, k) => E(s + BAR + k * BEAT, k === 3 ? 'ding' : 'pop'));
    DATA.products.forEach((p, i) => {
      const t0 = (S.prod + 4 * i) * BAR;
      E(t0, 'whoosh'); E(t0 + 0.15, 'scan', { dur: 1.3 }); E(t0 + 0.4, 'type', { dur: 0.6 });
      E(t0 + BAR, 'roll', { dur: 0.6 });
      p.badges.forEach((_, k) => E(t0 + BAR + (k + 1) * BEAT, 'pop'));
      for (let k = 0; k < 4; k++) E(t0 + 2 * BAR + k * BEAT, 'tick');
      E(t0 + 2 * BAR + 3.5 * BEAT, 'stamp');
      E(t0 + 3 * BAR, 'whoosh');
      for (let k = 0; k < 4; k++) E(t0 + 3 * BAR + 0.12 + k * BEAT, 'pop');
    });
    const r = S.recap * BAR;
    E(r, 'whoosh');
    for (let i = 0; i < 5; i++) E(r + i * BEAT, 'tick');
    E(r + 5 * BEAT, 'roll', { dur: 0.8 }); E(r + 5 * BEAT + 0.8, 'ding');
    const c = S.cta * BAR;
    E(c, 'boom'); E(c + 2 * BEAT, 'pop'); E(c + BAR, 'pop'); E(c + BAR + 2 * BEAT, 'ding');
    return { bpm: BPM, bar: BAR, duration: DUR, sections: S, events: ev.sort((a, b) => a.t - b.t) };
  }

  const stage = document.getElementById('stage');
  window.FILM_READY = (async () => {
    DATA = await (await fetch('products.json')).json();
    await Promise.all([400, 500, 600].map((w) => document.fonts.load(`${w} 40px Kanit`, 'ป้ายยา DealDed ฿')));
    await document.fonts.ready;
    window.FILM = { duration: DUR, fps: FPS, width: W, height: H, seek(t) { stage.innerHTML = frame(t); }, events };
    if (!navigator.webdriver) {
      const q = new URLSearchParams(location.search);
      if (q.has('t')) FILM.seek(+q.get('t'));
      else { const t0 = performance.now(); const loop = () => { FILM.seek(((performance.now() - t0) / 1000) % DUR); requestAnimationFrame(loop); }; loop(); }
    }
    return true;
  })();
})();
