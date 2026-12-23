// One function per scene: SHOTS[i](t, scene) -> svg.  p(k) = the moment subtitle phrase k starts.
(function () {
  const { g, el, rect, circle, ellipse, line, path, poly, clamp, lerp, prog, ease, key, rng, noise1, fmt } = CF;
  const { C, pop, fade, at, txt, head, pill, arrow, person, check, cross, runes, runeW, stag, greek, jacket, LAPEL, bag, shoe, cloak, scholar, panel } = PROPS;
  const P = (s) => (k) => s.phrases[k].t;
  const talk = (t) => clamp(0.5 + 0.5 * Math.sin(t * 21) + 0.35 * Math.sin(t * 13.3));
  const blink = (t) => (t % 3.1) > 2.98;
  const thai = (x, y, s, str, fill = C.gold, o = {}) => txt(x, y, s, str, { fill, out: 12, ...o });
  // camera on the jacket: [x, y, zoom] in jacket coordinates, drawn around (540, 840)
  const shot = (c, o, sh = 0) => g({ transform: `translate(${fmt(540 + sh)} 840) scale(${fmt(c[2])}) translate(${fmt(-c[0])} ${fmt(-c[1])})` }, jacket(o));
  const win = (id, y, h, inner, o = {}) => `<clipPath id="${id}"><rect x="50" y="${y}" width="980" height="${h}" rx="44"/></clipPath>` + g({ clipPath: `url(#${id})`, opacity: o.op }, rect(50, y, 980, h, { fill: '#0b1a14' }), circle(540, y + h * 0.45, 560, { fill: 'url(#glowGreen)', opacity: 0.4 }), inner) + rect(50, y, 980, h, { rx: 44, fill: 'none', stroke: o.st || C.green, strokeOpacity: 0.6, strokeWidth: 5, opacity: o.op });
  const FULL = [0, -45, 0.86];

  // 1 ---- the jacket and its unreadable words
  function s1(t, s) {
    const p = P(s), c = key(t, [[0.2, [-172, 250, 4.3]], [p(1) - 0.1, [-168, 240, 3.5]], [p(2) - 0.3, [-90, -120, 1.9]], [p(2) + 1.1, FULL], [p(5) - 0.05, FULL], [p(5) + 0.75, [-172, 272, 3.7]]]);
    const st = p(5) + 1.05, imp = t > st ? 14 * Math.exp(-(t - st) * 7) * Math.sin((t - st) * 70) : 0, k = prog(t, st - 0.14, st);
    const wave = (n) => { const d = { REVENGE: 0, LAPEL: 0.8, HEART: 2, JUSTICE: 2.4, CUFF: 2.8 }[n]; return n === 'REVENGE' ? 1 : prog(t, p(1) - 0.6 + d * 0.8, p(1) + d * 0.8); };
    const who = pop(t, p(3)) * (1 - prog(t, p(4) - 0.2, p(4) + 0.05)), tl = pop(t, p(4)) * (1 - prog(t, p(5) - 0.15, p(5) + 0.1)), bar = ease.inOutCubic(prog(t, p(4) + 0.2, p(4) + 1));
    return win('w1', 380, 940, shot(c, { lit: wave }, imp)) + head(t, -1, t < p(4) ? 'รหัสลับบนเสื้อ Doom' : t < p(5) ? 'ก่อนหนังฉาย' : 'อ่านว่าอะไร?', { fill: t < p(5) ? C.cream : C.gold }) +
      at(540, 1215, who, panel(0, 0, 780, 176, C.gold) + txt(0, -8, 62, 'Robert Downey Jr.', { fill: C.gold }) + txt(0, 56, 42, 'San Diego Comic-Con · 25 ก.ค. 2026', { w: 500 })) +
      at(540, 1205, tl, panel(0, 0, 880, 200, C.gold) + line(-340, 34, 340, 34, { stroke: C.grey, strokeWidth: 8, strokeLinecap: 'round' }) + line(-340, 34, -340 + 680 * bar, 34, { stroke: C.gold, strokeWidth: 12, strokeLinecap: 'round' }) + circle(-340, 34, 18, { fill: C.green }) + circle(340, 34, 18, { fill: bar > 0.98 ? C.red : C.grey }) +
        txt(-340, 86, 36, 'ใส่เสื้อ', { w: 500 }) + txt(332, 86, 36, 'หนังฉาย', { w: 500 }) + txt(-330, -10, 42, '25 ก.ค.', { fill: C.green }) + txt(330, -10, 42, '18 ธ.ค.', { fill: C.red }) + txt(0, -14, 72, `${Math.round(146 * bar)} วัน`, { fill: C.gold })) +
      (k > 0 ? at(540, 1120, lerp(2.4, 1, ease.inCubic(k)), rect(-290, -98, 580, 190, { rx: 22, fill: '#2a0f0e', stroke: C.red, strokeWidth: 14 }) + txt(0, 44, 124, 'รหัสลับ!', { fill: C.red }), { r: -6, op: k }) : '') +
      g({ opacity: fade(t, 0.3) * (1 - prog(t, p(2), p(2) + 0.4)) }, pill(540, 1590, 34, 'มีสปอยล์ช่วงท้าย เตือนก่อนแน่นอน', { st: C.gold, wd: 640 }));
  }

  // 2 ---- the coffee bag is the key; the Rosetta Stone
  const HIERO = ['M4 45Q24 10 46 45Q24 78 4 45ZM17 45a8 8 0 1 0 16 0a8 8 0 1 0 -16 0M24 66V84', 'M4 30l10 -14l10 14l10 -14l10 14M4 56l10 -14l10 14l10 -14l10 14', 'M8 45a17 17 0 1 0 34 0a17 17 0 1 0 -34 0M25 45v1', 'M10 84V20Q10 6 24 6Q36 8 32 24M10 40H26', 'M4 66Q14 34 26 56T46 40V26', 'M8 84H42M12 84V50Q25 22 38 50V84', 'M25 84V40M25 40Q6 36 10 12Q24 16 25 40Q26 16 40 12Q44 36 25 40'];
  function s2(t, s) {
    const p = P(s), sw = prog(t, p(5) - 0.2, p(5) + 0.12), b = pop(t, p(1) - 0.35, 0.5);
    let A = '', B = '';
    if (sw < 1) {
      const c = key(t, [[p(2) - 0.35, [0, 0, 1]], [p(2) + 0.45, [0, 128, 1.75]]]), dr = stag(t, p(3) + 0.05, 0.35, 0.09), kk = pop(t, p(4) - 0.05);
      const sky = 1 - prog(t, p(2) - 0.3, p(2) + 0.2), lit = prog(t, p(2) + 0.2, p(2) + 0.6);
      const town = g({ opacity: sky }, [[70, 200, 300], [230, 130, 420], [350, 170, 250], [820, 190, 360], [660, 170, 280], [560, 120, 200]].map(([x, w, h]) => rect(x, 1340 - h, w, h, { fill: '#12301f', stroke: '#2b5a43', strokeWidth: 4 }) + [...Array(Math.floor(h / 70))].map((_, r) => rect(x + 24, 1370 - h + r * 66, w - 48, 14, { fill: C.gold, opacity: 0.25 })).join('')).join(''),
        at(870, 1340, 1, rect(-55, -640, 110, 640, { fill: '#1d4230', stroke: '#3f7a5c', strokeWidth: 5 }) + path('M-66 -640L0 -800L66 -640Z', { fill: '#2b5a43', stroke: '#3f7a5c', strokeWidth: 5 }) + circle(0, -570, 42, { fill: C.cream, stroke: C.ink, strokeWidth: 6 }) + path('M0 -570V-598M0 -570L18 -560', { stroke: C.ink, strokeWidth: 6, strokeLinecap: 'round' })));
      const L = 'DOM LATVERIA', word = { a: 78, b: 135 };
      A = win('w2', 380, 940, town + g({ transform: `translate(540 ${fmt(860 + (1 - b) * 700)}) scale(${fmt(c[2])}) translate(${fmt(-c[0])} ${fmt(-c[1])}) rotate(${fmt(Math.sin(t * 1.6) * 1.5 * (c[2] < 1.02 ? 1 : 0))})` }, b > 0 ? bag(lit, 1, (i) => dr(i)) : ''), { op: 1 - sw }) +
        g({ opacity: 1 - sw }, head(t, s.start + 0.05, t < p(1) - 0.1 ? 'ลอนดอน · มิ.ย. 2026' : t < p(3) ? 'กาแฟของ Doom' : t < p(4) ? 'ตัวอะไรเนี่ย?' : 'นี่แหละกุญแจ!', { fill: t < p(4) ? C.cream : C.gold }),
          at(540, 1195, kk, panel(0, 0, 900, 210, C.gold) + ['D', 'O', 'M', 'L', 'A'].map((ch, i) => at(-350 + i * 150, 0, pop(t, p(4) + 0.1 + i * 0.12), runes(ch, 0, -40, 78) + txt(0, 66, 62, ch, { fill: C.cream }) + (i < 5 ? txt(75, 34, 40, '·', { fill: C.grey }) : ''))).join('') + txt(400, 26, 80, '…', { fill: C.grey })),
          PROPS.key(880, 500, kk * 1.15, -20 + Math.sin(t * 5) * 6));
    }
    if (sw > 0) {
      const q = p(5), row = (k) => fade(t, q + 0.1 + k * 0.3, 0.3), r = rng(9);
      const demotic = [0, 1].map((n) => { let d = ''; for (let x = 210; x < 850; x += 30 + r() * 26) d += `M${fmt(x)} ${fmt(812 + n * 62 + r() * 16)}q${fmt(6 + r() * 10)} ${fmt(-30 + r() * 12)} ${fmt(16 + r() * 8)} ${fmt(6 + r() * 14)}`; return path(d, { fill: 'none', stroke: '#e9eee9', strokeWidth: 7, strokeLinecap: 'round' }); }).join('');
      const e2 = prog(t, q + 1.0, q + 1.6);
      B = g({ opacity: sw }, head(t, q, 'ศิลาโรเซตตา'), path('M150 470L300 410L560 440L820 400L930 500L920 1160Q900 1230 820 1236L230 1240Q150 1230 146 1150Z', { fill: '#3b444a', stroke: C.ink, strokeWidth: 9, strokeLinejoin: 'round' }), path('M172 486L304 432L560 462L810 424L906 510L898 1150', { fill: 'none', stroke: '#59656c', strokeWidth: 6 }),
        line(170, 740, 910, 740, { stroke: '#262d31', strokeWidth: 6 }), line(170, 950, 910, 950, { stroke: '#262d31', strokeWidth: 6 }),
        g({ opacity: row(0) }, [0, 1].map((n) => HIERO.concat(HIERO).slice(n * 3, n * 3 + 11).map((d, i) => path(d, { transform: `translate(${212 + i * 60} ${512 + n * 108})`, fill: 'none', stroke: C.gold, strokeWidth: 6, strokeLinecap: 'round', strokeLinejoin: 'round' })).join('')).join('')),
        g({ opacity: row(1) }, demotic), g({ opacity: row(2) }, greek('ΠΤΟΛΕΜΑΙΟΣ', 540, 1050, 74, C.green), greek('ΠΤΟΛΕΜΑΙΟΣ', 540, 1160, 50, '#7fb99a')),
        at(540, 850, pop(t, q + 1.05), panel(0, 0, 900, 200, C.green) + txt(-225, -20, 44, 'ภาษาที่อ่านออก', { fill: C.green }) + txt(-225, 48, 60, 'กรีก', {}) + arrow(-60, 10, -60 + 120 * e2, 10, C.gold, 16) + txt(230, -20, 44, 'ภาษาที่อ่านไม่ออก', { fill: C.gold }) + txt(230, 48, 60, 'อียิปต์โบราณ', {})));
    }
    return A + B;
  }

  // 3 ---- T ? E
  const KNOWN = 'DOMLATVERI';
  function s3(t, s) {
    const p = P(s), sw = prog(t, p(1) - 0.2, p(1) + 0.15), fin = p(5);
    let out = '';
    if (sw < 1) out += g({ opacity: 1 - sw }, head(t, s.start + 0.05, `รู้แล้ว ${KNOWN.length} จาก 26`), [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].map((c, i) => {
      const col = i % 6, row = Math.floor(i / 6), last = row === 4, x = (last ? 465 : 165) + col * 150, y = 480 + row * 178, on = KNOWN.includes(c), k = pop(t, s.start + 0.15 + i * 0.025, 0.25);
      return at(x, y, k, rect(-66, -80, 132, 160, { rx: 20, fill: on ? '#14402b' : '#0c1512', stroke: on ? C.green : '#33463d', strokeWidth: 5 }) + (on ? runes(c, 0, -22, 66) + txt(0, 64, 46, c, {}) : txt(0, 22, 70, '?', { fill: '#4b6156' })));
    }).join(''));
    if (sw > 0) {
      const W = [0, 1, 2].map((i) => 540 + (i - 1) * 290), y = 640, L = ['T', 'H', 'E'], sol = [p(2) + 0.65, fin - 0.15, p(3) + 0.65], up = pop(t, p(1) + 0.55, 0.45), win3 = t > fin, bump = win3 ? 1 + 0.08 * Math.exp(-(t - fin) * 6) * Math.cos((t - fin) * 20) : 1;
      const TRY = [['I', 'TIE', p(4) + 0.05], ['O', 'TOE', p(4) + 0.45]];
      out += g({ opacity: sw }, head(t, p(1) - 0.1, win3 ? 'ได้แล้ว!' : 'บนแขนเสื้อ', { fill: win3 ? C.gold : C.cream }),
        g({ opacity: 1 - 0.75 * prog(t, p(2) - 0.2, p(2) + 0.1) }, runes('TO THE VICTOR', 540, 445, 62, { color: (i) => (i > 2 && i < 6 ? C.gold : C.green) }), t > p(1) + 0.4 ? rect(540 - runeW('TO THE VICTOR', 62) / 2 + 82, 398, 132, 94, { rx: 14, fill: 'none', stroke: C.gold, strokeWidth: 6, opacity: fade(t, p(1) + 0.4) }) : ''),
        g({ transform: `translate(540 ${y + 60}) scale(${bump.toFixed(4)}) translate(-540 ${-y - 60})` }, W.map((x, i) => {
          const q = prog(t, sol[i] - 0.1, sol[i] + 0.3), ok = q > 0.5, c = i === 1 ? C.gold : C.green;
          return at(x, y, up, rect(-120, -110, 240, 220, { rx: 30, fill: '#0c1512', stroke: c, strokeWidth: 7 }) + runes(L[i], 0, 0, 140, { fill: c })) +
            at(x, y + 245, up, rect(-120, -105, 240, 210, { rx: 30, fill: ok ? (i === 1 ? '#3a2f10' : '#14402b') : '#0c1512', stroke: ok ? c : '#33463d', strokeWidth: 7 }) + g({ transform: `scale(${fmt(Math.abs(Math.cos(q * Math.PI)) || 0.01)} 1)` }, txt(0, 56, 160, ok ? L[i] : '?', { fill: ok ? C.cream : '#4b6156' })));
        }).join('')),
        TRY.map(([c, w, t0], i) => at(290 + i * 500, 1175, pop(t, t0) * (1 - prog(t, fin + 0.1, fin + 0.3)), panel(0, 0, 470, 210, C.red, { bg: '#1d1110' }) + txt(-90, 2, 92, w + '?', { fill: C.cream }) + (t > t0 + 0.3 ? cross(155, -28, 70 * pop(t, t0 + 0.3, 0.2)) : '') + txt(0, 72, 38, `ตัว ${c} หน้าตาไม่ใช่แบบนี้`, { fill: C.grey, w: 500 }))).join(''),
        at(540, 1170, pop(t, fin + 0.25), panel(0, 0, 720, 170, C.gold) + txt(0, 26, 66, 'ได้ตัว H เพิ่มอีกตัว', { fill: C.gold }), {}));
    }
    return out;
  }

  // 4 ---- al-Kindi: count the letters
  const TEXTS = [LAPEL, 'JUSTICE', 'REVENGE', 'TO THE VICTOR', 'GO THE SPOILS'], ALL = TEXTS.join('').replace(/ /g, '');
  const COUNT = Object.entries([...ALL].reduce((m, c) => ((m[c] = (m[c] || 0) + 1), m), {})).sort((a, b) => b[1] - a[1]).slice(0, 5);
  const ENG = [['E', 12.7], ['T', 9.1], ['A', 8.2], ['O', 7.5], ['I', 7.0]];
  function bars(t, t0, data, unit, hot, rn) {
    const mx = data[0][1], y = 1100;
    return line(120, y, 960, y, { stroke: C.grey, strokeWidth: 6, strokeLinecap: 'round' }) + data.map(([c, v], i) => {
      const k = ease.outCubic(prog(t, t0 + i * 0.07, t0 + 0.55 + i * 0.07)), h = 430 * (v / mx) * k, x = 205 + i * 168, col = i === 0 ? hot : '#3a7d5c';
      return rect(x - 58, y - h, 116, h, { rx: 12, fill: col, stroke: C.ink, strokeWidth: 6 }) + txt(x, y - h - 22, i === 0 ? 62 : 46, unit === '%' ? (v * k).toFixed(1) : Math.round(v * k), { fill: i === 0 ? hot : C.cream, out: 10 }) + (rn ? runes(c, x - 30, y + 66, 74, { fill: i ? C.green : hot }) + txt(x + 30, y + 90, 68, c, { fill: i ? C.cream : hot }) : txt(x, y + 90, 80, c, { fill: i ? C.cream : hot }));
    }).join('');
  }
  const RAIN = (() => { const r = rng(12); return Array.from({ length: 34 }, (_, i) => [130 + r() * 820, r(), 'ETAOINSRHL'[Math.floor(r() * 10)], 50 + r() * 34]); })();
  function s4(t, s) {
    const p = P(s), a = prog(t, p(1) - 0.15, p(1) + 0.1), b = prog(t, p(2) - 0.12, p(2) + 0.15), c = prog(t, p(3) - 0.12, p(3) + 0.12), d = prog(t, p(4) - 0.1, p(4) + 0.1);
    let out = '';
    if (a < 1) { const k = ease.inOutCubic(prog(t, p(0) + 0.1, p(0) + 1.3)); out += g({ opacity: 1 - a }, head(t, s.start + 0.05, 'วิชานี้มาจากไหน?'), circle(540, 760, 420, { fill: 'url(#glowGold)', opacity: 0.6 }), txt(540, 800, 250, Math.round(lerp(2026, 850, k)), { fill: C.gold, out: 18 }), txt(540, 620, 60, 'ราวปี ค.ศ.', { fill: C.cream, w: 500 }), line(140, 1000, 940, 1000, { stroke: C.grey, strokeWidth: 10, strokeLinecap: 'round' }), circle(lerp(940, 180, k), 1000, 26, { fill: C.gold, stroke: C.ink, strokeWidth: 7 }), txt(940, 1080, 46, 'วันนี้', { w: 500 }), txt(190, 1080, 46, 'แบกแดด', { w: 500 })); }
    if (a > 0 && b < 1) out += g({ opacity: a * (1 - b) }, head(t, p(1) - 0.1, 'อัลคินดี', { s: 104, fill: C.gold }), circle(540, 790, 380, { fill: '#1e4a39', stroke: C.gold, strokeWidth: 7 }), path('M300 1080V760Q300 560 540 470Q780 560 780 760V1080', { fill: '#17342b', stroke: '#c79a4a', strokeWidth: 8 }), `<clipPath id="ak"><circle cx="540" cy="790" r="376"/></clipPath>`,
      g({ clipPath: 'url(#ak)' }, g({ transform: `translate(540 ${fmt(800 + 4 * Math.sin(t * 3))}) scale(1.22)` }, scholar({ blink: blink(t + 0.6), talk: talk(t) * 0.7 }))), at(540, 1245, pop(t, p(1) + 0.3), panel(0, 0, 760, 130, C.gold) + txt(0, 18, 54, 'แบกแดด · ราว ค.ศ. 850')));
    if (b > 0 && c < 1) {
      const n = Math.floor(ALL.length * prog(t, p(2) + 0.15, p(3) - 0.2));
      out += g({ opacity: b * (1 - c) }, head(t, p(2) - 0.1, 'นับทุกตัว!'), `<clipPath id="rn"><rect x="70" y="390" width="940" height="640" rx="40"/></clipPath>`, g({ clipPath: 'url(#rn)' }, rect(70, 390, 940, 640, { fill: '#0b1a14' }), RAIN.map(([x, o, ch, h]) => { const y = 340 + (((t - p(2)) * 0.45 + o) % 1) * 740; return runes(ch, x, y, h, { glow: false, fill: ch === 'E' ? C.gold : '#2f9c63' }); }).join('')), rect(70, 390, 940, 640, { rx: 40, fill: 'none', stroke: C.green, strokeWidth: 5 }),
        at(540, 1180, pop(t, p(2) + 0.1), panel(0, 0, 700, 190, C.gold) + txt(0, 40, 118, `นับแล้ว ${n}`, { fill: C.gold })));
    }
    if (c > 0 && d < 1) out += g({ opacity: c * (1 - d) }, head(t, p(3) - 0.08, 'ภาษาอังกฤษทั่วไป'), pill(540, 460, 44, 'ความถี่เป็น %', { wd: 380 }), bars(t, p(3), ENG, '%', C.gold, false));
    if (d > 0) out += g({ opacity: d }, head(t, p(4) - 0.08, 'แต่บนเสื้อ...', { fill: C.red }), pill(540, 460, 44, 'จำนวนครั้งที่เจอ', { wd: 460, st: C.red }), bars(t, p(4) + 0.05, COUNT, 'n', C.red, true),
      at(540, 458, pop(t, p(5)), panel(0, 0, 800, 190, C.gold, { bg: '#2a2410', sw: 10 }) + txt(0, -14, 64, `มีแค่ ${ALL.length} ตัวอักษร`, { fill: C.gold }) + txt(0, 66, 54, 'น้อยไป สถิติเลยเพี้ยน'), { r: -2 }));
    return out;
  }

  // 5 ---- the pockets and the lapel
  function s5(t, s) {
    const p = P(s), lp = prog(t, p(4) - 0.15, p(4) + 0.35);
    const c = key(t, [[s.start, FULL], [p(1) + 0.35, [0, 330, 1.68]], [p(4) - 0.1, [0, 330, 1.68]], [p(4) + 0.7, [-70, -40, 1.5]]]);
    const card = (x, w, th, t0, col) => { const f = stag(t, t0 - 0.35, 0.4, 0.06); return at(x, 1060, pop(t, t0 - 0.65), panel(0, 0, 450, 300, col) + runes(w, 0, -46, 80, { fill: col, turn: f, lcol: () => C.cream }) + txt(0, 96, 58, th, { fill: col, op: fade(t, t0 + 0.1) })); };
    const rows = [['THERE IS NO', 0], ['PROMISE OF', 0.45], ['TOMORRO', 0.85]];
    return head(t, s.start + 0.05, t < p(1) ? 'ถอดรหัสได้แล้ว!' : t < p(4) ? 'กระเป๋า 2 ข้าง' : 'บนปกเสื้อ', { fill: t < p(1) ? C.gold : C.cream }) +
      win('w5', 380, 940, shot(c, { lit: (n) => (t < p(1) ? 1 : t < p(4) ? (n === 'REVENGE' || n === 'JUSTICE' ? 1 : 0.15) : n === 'LAPEL' ? 1 : 0.15), col: (n) => (n === 'REVENGE' ? C.red : n === 'JUSTICE' ? C.gold : C.green) })) +
      g({ opacity: 1 - lp }, card(785, 'JUSTICE', 'ความยุติธรรม', p(2), C.gold), card(295, 'REVENGE', 'การแก้แค้น', p(3), C.red)) +
      (lp > 0 ? at(540, 880, lerp(0.9, 1, lp), panel(0, 0, 900, 640, C.green, { bg: '#0d1c16' }) + rows.map(([w, d], i) => runes(w, 0, -215 + i * 140, 100, { turn: stag(t, p(4) + 0.45 + d, 0.4, 0.045) })).join('') +
        at(345, 65, pop(t, p(5) + 0.7), txt(0, 20, 84, 'W', { fill: C.red, op: 0.45 }) + txt(0, 62, 32, 'ไม่มี W', { fill: C.red, w: 500 })) + line(-380, 170, 380, 170, { stroke: C.green, strokeOpacity: 0.4, strokeWidth: 4 }) + txt(0, 245, 50, 'ไม่มีอะไรรับประกันวันพรุ่งนี้', { fill: C.gold, op: fade(t, p(5)) }), { op: lp }) : '');
  }

  // 6 ---- the cuffs and the pun
  function s6(t, s) {
    const p = P(s), v = prog(t, p(2) - 0.1, p(2) + 0.2), n = prog(t, p(3) - 0.12, p(3) + 0.12);
    const cuff = (sx, w, t0, y) => g({ transform: `translate(${540 + sx * lerp(500, 0, ease.outCubic(prog(t, s.start, s.start + 0.45)))} ${y})` },
      path(sx < 0 ? 'M-600 -112L330 -96Q352 -92 352 -70V84Q350 104 328 106L-600 122Z' : 'M600 -112L-330 -96Q-352 -92 -352 -70V84Q-350 104 -328 106L600 122Z', { fill: '#101418', stroke: '#4d6a5c', strokeWidth: 6 }),
      [0, 1].map((i) => circle(sx * -1 * (290 - i * 0) + 0, -58 + i * 116, 10, { fill: '#24302b', stroke: '#4d6a5c', strokeWidth: 4 })).join(''),
      path(sx < 0 ? 'M352 -66Q430 -84 470 -40Q500 4 470 48Q430 90 352 78Z' : 'M-352 -66Q-430 -84 -470 -40Q-500 4 -470 48Q-430 90 -352 78Z', { fill: '#f0c4a0', stroke: C.ink, strokeWidth: 7 }),
      path([-34, 2, 38].map((y) => `M${sx * -470} ${y}H${sx * -410}`).join(''), { stroke: C.ink, strokeWidth: 6, strokeLinecap: 'round', fill: 'none' }),
      runes(w, sx * 30, 4, w.length > 12 ? 78 : 78, { turn: stag(t, t0, 0.4, 0.045), color: (i) => (sx < 0 && i > 6 ? CF.mix(C.green, C.gold, v) : C.green), lcol: (i) => (sx < 0 && i > 6 ? CF.mix(C.cream, C.gold, v) : C.cream) }));
    const A = n >= 1 ? '' : g({ opacity: 1 - n }, head(t, s.start + 0.05, 'แขนเสื้อ 2 ข้าง'), cuff(-1, 'TO THE VICTOR', p(0) + 0.05, 540), cuff(1, 'GO THE SPOILS', p(0) + 0.3, 800),
      v < 1 ? at(540, 1110, pop(t, p(1) - 0.05) * (1 - v), panel(0, 0, 860, 200, C.gold) + txt(0, 28, 76, 'ผู้ชนะได้ทุกอย่างไป', { fill: C.gold })) : '',
      at(540, 1110, v, panel(0, 0, 860, 230, C.gold, { sw: 8 }) + txt(-215, 34, 100, 'VICTOR', { fill: C.gold }) + txt(35, 30, 90, '=') + txt(245, 30, 84, 'ผู้ชนะ')));
    const B = n <= 0 ? '' : g({ opacity: n }, head(t, p(3) - 0.08, 'ปักชื่อตัวเองชัด ๆ', { fill: C.gold }), win('w6', 380, 940, circle(540, 760, 480, { fill: 'url(#glowGreen)' }) + g({ transform: `translate(540 ${fmt(1110 + 5 * Math.sin(t * 2))}) scale(${fmt(lerp(1.06, 1.12, prog(t, p(3), s.end)))})` }, cloak())),
      at(540, 1200, lerp(1.8, 1, ease.inCubic(prog(t, p(3) - 0.05, p(3) + 0.12))), panel(0, 0, 880, 190, C.gold, { sw: 10 }) + el('text', { x: 0, y: 32, fontFamily: 'Kanit', fontWeight: 600, fontSize: 92, textAnchor: 'middle', fill: C.cream, 'xml:space': 'preserve' }, `<tspan fill="${C.gold}">Victor</tspan> von Doom`)));
    return A + B;
  }

  // 7 ---- the shoes (spoiler)
  function portrait(x, y, k) {                                    // mother and son, in a frame with a black ribbon
    const m = (dx, dy, s, hair, cloth, long) => g({ transform: `translate(${dx} ${dy}) scale(${s})` }, long ? path('M-128 -20Q-150 -170 0 -172Q150 -170 128 -20Q160 120 130 230H-130Q-160 120 -128 -20Z', { fill: hair, stroke: C.ink, strokeWidth: 7 }) : '', person({ hairCol: hair, cloth, skin: '#f2cda8' }));
    return at(x, y, k, rect(-330, -350, 660, 660, { rx: 14, fill: '#8a6430', stroke: C.ink, strokeWidth: 9 }) + rect(-306, -326, 612, 612, { rx: 6, fill: 'none', stroke: '#d9a857', strokeWidth: 8 }) + `<clipPath id="pt"><rect x="-276" y="-296" width="552" height="552"/></clipPath>` +
      g({ clipPath: 'url(#pt)' }, rect(-276, -296, 552, 552, { fill: '#25483a' }), circle(-40, -60, 300, { fill: 'url(#glowGold)', opacity: 0.6 }), m(-72, -40, 1.12, '#6b4a30', '#7a2f45', true), m(128, 110, 0.78, '#4a3527', '#2f5f8a', false)) + rect(-276, -296, 552, 552, { fill: 'none', stroke: C.ink, strokeWidth: 7 }) + path('M150 -350L330 -170V-240L220 -350Z', { fill: '#0a0c0e', stroke: '#2b3136', strokeWidth: 4 }));
  }
  function s7(t, s) {
    const p = P(s), w = prog(t, p(1) - 0.05, p(1) + 0.12) * (1 - prog(t, p(2) - 0.15, p(2) + 0.05)), b = prog(t, p(3) - 0.12, p(3) + 0.12), c = prog(t, p(4) - 0.12, p(4) + 0.12), d = prog(t, p(5) - 0.1, p(5) + 0.15);
    let out = '';
    if (b < 1) {
      const kk = stag(t, p(2) + 0.1, 0.35, 0.07), z = key(t, [[p(2) - 0.1, 1.08], [p(2) + 0.7, 1.2]]);
      out += g({ opacity: 1 - b }, head(t, s.start + 0.05, t < p(2) ? 'ยังมีบนรองเท้าอีก' : 'VALERIA', { fill: t < p(2) ? C.cream : C.gold, s: t < p(2) ? 84 : 110 }), win('w7', 380, 940, rect(50, 1010, 980, 330, { fill: '#12271d' }) + circle(540, 780, 520, { fill: 'url(#glowGreen)', opacity: 0.7 }) + g({ transform: `translate(${fmt(lerp(1200, 540, ease.outCubic(prog(t, s.start, s.start + 0.6))))} ${fmt(850 - Math.abs(Math.sin(t * 3)) * 8)}) scale(${fmt(z)})` }, shoe())),
        at(540, 1200, pop(t, p(2)), panel(0, 0, 820, 200, C.gold, { sw: 8 }) + runes('VALERIA', 0, 0, 116, { turn: kk, fill: C.gold })));
    }
    if (w > 0) {
      const t0 = p(1) + 0.9, T = p(2) - 0.1 - t0, k = clamp((t - t0) / T), n = Math.max(1, Math.ceil(3 * (1 - k)));
      out += g({ opacity: w }, rect(-60, -80, 1200, 2080, { fill: '#1c0807' }), circle(540, 760, 620, { fill: 'url(#glowRed)', opacity: 0.6 + 0.15 * Math.sin(t * 9) }), at(540, 640, pop(t, p(1)), path('M0 -230L240 170H-240Z', { fill: C.gold, stroke: C.ink, strokeWidth: 16, strokeLinejoin: 'round' }) + txt(0, 122, 250, '!', { fill: C.ink })),
        txt(540, 960, 118, 'ระวังสปอยล์!', { fill: C.cream, out: 16 }), t > t0 ? at(540, 1150, 1, circle(0, 0, 104, { fill: '#2a0f0e', stroke: '#5a2320', strokeWidth: 16 }) + path('M0 -104A104 104 0 1 1 -0.1 -104', { fill: 'none', stroke: C.red, strokeWidth: 16, pathLength: 100, strokeDasharray: `${fmt((1 - k) * 100)} 200`, strokeLinecap: 'butt' }) + txt(0, 46, 132, n, { fill: C.cream })) : '');
    }
    if (b > 0 && c < 1) {
      const k = pop(t, p(3) + 1.0), link = prog(t, p(3) + 0.7, p(3) + 1.1);
      const who = (x, lab, o) => at(x, 610, pop(t, p(3) + (x > 540 ? 0.3 : 0.1)), circle(0, 0, 160, { fill: '#17345a', stroke: C.cyan, strokeWidth: 6 }) + `<clipPath id="c${x}"><circle r="157"/></clipPath>` + g({ clipPath: `url(#c${x})` }, g({ transform: 'translate(0 26) scale(.86)' }, o)) + txt(0, 224, 56, lab, { fill: C.cyan, out: 10 }));
      out += g({ opacity: b * (1 - c) }, head(t, p(3) - 0.08, 'ตอนนั้นแฟน ๆ เดาว่า...'), path(`M540 700V${fmt(700 + 210 * link)}M430 700H650`, { stroke: C.cyan, strokeWidth: 9, strokeDasharray: '18 14' }), who(290, 'Reed', person({ hairCol: '#5a4030', cloth: '#2b62b0', blink: blink(t) })), who(790, 'Sue', path('M-128 -20Q-150 -170 0 -172Q150 -170 128 -20Q160 120 130 230H-130Q-160 120 -128 -20Z', { fill: '#e6bf5a', stroke: C.ink, strokeWidth: 7 }) + person({ hairCol: '#e6bf5a', cloth: '#2b62b0', blink: blink(t + 1) })),
        at(540, 1060, k, circle(0, 0, 150, { fill: '#2b2410', stroke: C.gold, strokeWidth: 7, strokeDasharray: '26 16' }) + txt(0, 66, 190, '?', { fill: C.gold })), at(540, 1290, k, txt(0, 0, 58, 'Valeria Richards?', { fill: C.gold, out: 10 })));
    }
    if (c > 0) {
      const y = 760, crk = prog(t, p(5) + 0.1, p(5) + 0.6);
      out += g({ opacity: c }, head(t, p(4) - 0.08, d > 0.5 ? 'ปมแค้นของ Doom' : 'ความจริงในหนัง', { fill: d > 0.5 ? C.red : C.cream }), circle(540, y, 520, { fill: d > 0 ? 'url(#glowRed)' : 'url(#glowGold)', opacity: 0.55 }), portrait(540, y, pop(t, p(4), 0.45)),
        [180, 900].map((x, i) => at(x, 1080, pop(t, p(4) + 0.4), rect(-28, -60, 56, 150, { rx: 8, fill: C.cream, stroke: C.ink, strokeWidth: 6 }) + circle(0, -106, 80, { fill: 'url(#glowGold)' }) + path(`M0 -70Q-26 -100 ${fmt(6 * Math.sin(t * 9 + i * 2))} -150Q28 -100 0 -70Z`, { fill: '#ffb84a', stroke: C.ink, strokeWidth: 5 }))).join(''),
        at(540, 1205, pop(t, p(4) + 0.55) * (1 - d), panel(0, 0, 860, 200, C.gold) + txt(0, -14, 68, 'Valeria von Doom', { fill: C.gold }) + txt(0, 60, 46, 'เสียชีวิตพร้อมลูกชาย', { w: 500 })),
        at(540, 1200, d, panel(0, 0, 860, 210, C.red, { bg: '#1d0d0c', sw: 9 }) + runes('REVENGE', 0, 0, 124, { fill: C.red, at: stag(t, p(5) + 0.1, 0.35, 0.08) })));
    }
    return out;
  }

  // 8 ---- the word nobody has read
  function s8(t, s) {
    const p = P(s), z = prog(t, p(2) - 0.15, p(2) + 0.25), end = s.phrases[4].end, e = prog(t, end - 0.1, end + 0.25);
    const c = key(t, [[s.start, FULL], [p(1) - 0.35, FULL], [p(1) + 0.55, [196, -118, 3.1]]]), beat = Math.max(0, Math.sin((t - p(1)) * 7.4)) ** 6;
    let out = '';
    if (z < 1) out += g({ opacity: 1 - z }, head(t, s.start + 0.05, t < p(1) ? 'เหลืออีก 1 คำ' : 'ตรงหัวใจพอดี', { fill: C.gold }), win('w8', 380, 940, shot(c, { lit: (n) => (n === 'HEART' ? 1 : lerp(1, 0.12, prog(t, p(0), p(0) + 0.6))), col: (n) => (n === 'HEART' ? C.gold : C.green) }) + (t > p(1) ? circle(540, 800, 380 + 60 * beat, { fill: 'url(#glowRed)', opacity: 0.35 + 0.5 * beat }) : ''), { st: C.gold }));
    if (z > 0) {
      const S = [['L', 'L', p(2) + 0.75], ['1', '?', 0], ['O', 'O', p(2) + 1.35], ['2', '?', 0]];
      const G = ['LOSS', 'LOKI', 'ALL BOW', 'HELLBOY'], ask = prog(t, p(4) - 0.1, p(4) + 0.15);
      out += g({ opacity: z * (1 - e) }, head(t, p(2) - 0.1, t < p(3) ? 'รู้แค่ 2 ตัว' : t < p(4) ? 'ยังไม่มีใครรู้แน่' : 'คุณว่าคำว่าอะไร?', { fill: t < p(4) ? C.cream : C.gold }),
        S.map(([r, l, t0], i) => {
          const x = 540 + (i - 1.5) * 232, ok = l !== '?', q = ok ? prog(t, t0 - 0.15, t0 + 0.25) : 0, on = q > 0.5, k = pop(t, p(2) - 0.05 + i * 0.08), wob = ok ? 0 : Math.sin(t * 4 + i) * 3;
          return at(x, 560, k, rect(-104, -120, 208, 230, { rx: 28, fill: '#0c1512', stroke: ok ? C.green : C.gold, strokeWidth: 7 }) + runes(r, 0, -4, 140, { fill: ok ? C.green : C.gold })) + at(x, 805, k, rect(-104, -100, 208, 200, { rx: 28, fill: on ? '#14402b' : '#2b2410', stroke: on ? C.green : C.gold, strokeWidth: 7, strokeDasharray: on ? undefined : '24 14' }) + txt(0, 54, 150, on ? l : '?', { fill: on ? C.cream : C.gold }), { r: wob });
        }).join(''),
        at(540, 955, fade(t, p(2) + 0.3), txt(0, 0, 40, 'ปกเสื้อบังอยู่ อาจมีตัวอื่นซ่อนอีก', { fill: C.grey, w: 500 })),
        g({ opacity: 1 - ask }, at(540, 1035, fade(t, p(3)), txt(0, 0, 46, 'แฟน ๆ เดากันไปต่าง ๆ นานา', { fill: C.cream, w: 500 })), G.map((w, i) => at(540 + (i % 2 ? 225 : -225), 1130 + Math.floor(i / 2) * 135, pop(t, p(3) + 0.2 + i * 0.3), panel(0, 0, 420, 112, '#5d7a6b', { rx: 24, sw: 5 }) + txt(0, 22, 62, w + '?', { fill: C.cream }), { r: Math.sin(t * 2 + i) * 1.5 })).join('')),
        ask > 0 ? at(540, 1160, pop(t, p(4)), path('M-300 100L-350 190L-200 112Z', { fill: C.cream, stroke: C.ink, strokeWidth: 8, strokeLinejoin: 'round' }) + rect(-430, -120, 860, 240, { rx: 60, fill: C.cream, stroke: C.ink, strokeWidth: 8 }) + txt(0, 0, 74, 'คอมเมนต์คำตอบ', { fill: C.ink }) + txt(0, 78, 54, 'ของคุณมาเลย', { fill: C.deep }) + ([0, 1, 2].map((i) => circle(320 + i * 34, -74, 10, { fill: C.deep, opacity: 0.3 + 0.7 * Math.max(0, Math.sin(t * 6 - i)) })).join(''))) : '');
    }
    if (e > 0) out += at(540, 860, lerp(0.92, 1, ease.outBack(e)), panel(0, 0, 900, 860, C.green, { bg: '#0d1c16', sw: 7 }) + txt(0, -335, 50, 'ผู้ถอดรหัส', { fill: C.grey, w: 500 }) + txt(0, -255, 76, '@editwithego', { fill: C.gold }) + txt(0, -178, 52, 'Grant DeArmitt (Popverse)', { fill: C.gold }) + line(-360, -125, 360, -125, { stroke: C.green, strokeOpacity: 0.5, strokeWidth: 4 }) +
      txt(0, -55, 46, 'ข้อมูลเพิ่มเติม', { fill: C.grey, w: 500 }) + txt(0, 12, 46, 'ARGNet · CBR · The Independent') + txt(0, 78, 46, 'SlashFilm · Simon Singh') + line(-360, 125, 360, 125, { stroke: C.green, strokeOpacity: 0.5, strokeWidth: 4 }) + runes('DOOM', 0, 215, 100, { at: stag(t, end + 0.15, 0.4, 0.12) }) + txt(0, 340, 38, 'คลิปแฟนเมด ไม่เกี่ยวข้องกับ Marvel', { fill: C.grey, w: 400 }), { op: e });
    return out;
  }

  window.SHOTS = [s1, s2, s3, s4, s5, s6, s7, s8];

  // sound cues for audio.py: [time, kind, length]
  window.SFX = () => {
    const S = TL.scenes, q = (i, k) => S[i].phrases[k].t, ev = [];
    const add = (t, kind, d = 0) => ev.push({ t: +t.toFixed(3), kind, d: +d.toFixed(3) }), ticks = (t, n, st) => { for (let i = 0; i < n; i++) add(t + i * st, 'tick'); };
    S.slice(1).forEach((s) => add(s.start - 0.18, 'whoosh'));
    add(0.05, 'hum', 1.6); add(q(0, 1) - 0.5, 'shine'); add(q(0, 2) - 0.2, 'whoosh'); add(q(0, 3), 'pop'); add(q(0, 4), 'pop'); add(q(0, 4) + 0.2, 'rise', 0.8); add(q(0, 5) - 0.05, 'whoosh'); add(q(0, 5) + 1.05, 'stamp');
    add(q(1, 1) - 0.1, 'thud'); add(q(1, 2) - 0.3, 'whoosh'); ticks(q(1, 3) + 0.1, 11, 0.09); add(q(1, 4) - 0.05, 'shine'); add(q(1, 5) - 0.15, 'whoosh'); add(q(1, 5) + 1.05, 'pop');
    ticks(S[2].start + 0.2, 12, 0.055); add(q(2, 1) - 0.15, 'whoosh'); add(q(2, 1) + 0.55, 'pop'); add(q(2, 2) + 0.7, 'ding'); add(q(2, 3) + 0.7, 'ding'); add(q(2, 4) + 0.35, 'buzz'); add(q(2, 4) + 0.78, 'buzz'); add(q(2, 5) + 0.02, 'fanfare');
    add(q(3, 0) + 0.1, 'rise', 1.2); add(q(3, 0) + 1.3, 'ding'); add(q(3, 1) - 0.1, 'whoosh'); ticks(q(3, 2) + 0.15, 20, 0.085); add(q(3, 3) - 0.05, 'pop'); add(q(3, 3) + 0.5, 'ding'); add(q(3, 4) - 0.05, 'pop'); add(q(3, 4) + 0.55, 'buzz'); add(q(3, 5), 'thud');
    add(q(4, 0), 'shine'); ticks(q(4, 2) - 0.3, 7, 0.06); add(q(4, 2) + 0.15, 'ding'); ticks(q(4, 3) - 0.3, 7, 0.06); add(q(4, 3) + 0.15, 'stamp'); add(q(4, 4) - 0.1, 'whoosh'); ticks(q(4, 4) + 0.5, 22, 0.06); add(q(4, 5) + 0.7, 'pop');
    ticks(q(5, 0) + 0.1, 14, 0.055); add(q(5, 1), 'pop'); add(q(5, 2), 'ding'); add(q(5, 3) + 0.1, 'stamp');
    add(q(6, 0) - 0.05, 'thud'); add(q(6, 1), 'stamp'); add(q(6, 1) + 0.25, 'buzz'); const w0 = q(6, 1) + 0.9, w = q(6, 2) - 0.1 - w0; for (let i = 0; i < 3; i++) add(w0 + (i * w) / 3, 'thud'); add(q(6, 2) - 0.05, 'whoosh'); ticks(q(6, 2) + 0.15, 7, 0.07); add(q(6, 2) + 0.7, 'shine');
    add(q(6, 3) + 0.1, 'pop'); add(q(6, 3) + 0.3, 'pop'); add(q(6, 3) + 1.0, 'ding'); add(q(6, 4) - 0.1, 'whoosh'); add(q(6, 4) + 0.1, 'hum', 2.2); add(q(6, 5), 'stamp');
    add(q(7, 1) - 0.2, 'whoosh'); for (let i = 0; i < 2; i++) { add(q(7, 1) + 0.15 + i * 0.85, 'thud'); } add(q(7, 2) - 0.05, 'pop'); add(q(7, 2) + 0.8, 'ding'); add(q(7, 2) + 1.4, 'ding'); for (let i = 0; i < 4; i++) add(q(7, 3) + 0.2 + i * 0.3, 'pop'); add(q(7, 4), 'shine'); add(S[7].phrases[4].end, 'whoosh'); add(S[7].phrases[4].end + 0.6, 'fanfare');
    return ev.sort((a, b) => a.t - b.t);
  };
})();
