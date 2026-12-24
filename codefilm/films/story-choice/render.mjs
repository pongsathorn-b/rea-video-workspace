#!/usr/bin/env node
// story-choice: a code-rendered 9:16 "crisis + A/B product choice" episode.
//
// Every frame is an SVG string built from the episode JSON, rasterised with resvg (no browser needed),
// then piped into ffmpeg.  Nothing is drawn from the reference video: characters, city, rain and
// products are all shapes and gradients generated here.
//
//   node films/story-choice/render.mjs --episode night-flood --stills 1,4,7,12,20,26
//   node films/story-choice/render.mjs --episode night-flood --events
//   node films/story-choice/render.mjs --episode night-flood --audio out/audio.wav --out out/video.mp4
//
// Options: --episode <name> (file in episodes/)  --fps N  --scale 0.5  --from S  --to S
//          --stills a,b,c  --events  --audio file.wav  --out file.mp4  --crf N
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { Resvg } = require('@resvg/resvg-js');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, 'out');
const FONTS = ['Kanit-SemiBold.ttf', 'Kanit-Medium.ttf', 'Kanit-Regular.ttf'].map((f) => path.join(HERE, '../../fonts', f));

const args = { episode: 'night-flood', fps: null, scale: 1, from: 0, to: null, stills: null, events: false, audio: null, out: null, crf: 18 };
for (let i = 2; i < process.argv.length; i++) {
  const k = process.argv[i];
  if (k === '--episode') args.episode = process.argv[++i];
  else if (k === '--fps') args.fps = +process.argv[++i];
  else if (k === '--scale') args.scale = +process.argv[++i];
  else if (k === '--from') args.from = +process.argv[++i];
  else if (k === '--to') args.to = +process.argv[++i];
  else if (k === '--stills') args.stills = process.argv[++i].split(',').map(Number);
  else if (k === '--events') args.events = true;
  else if (k === '--audio') args.audio = process.argv[++i];
  else if (k === '--out') args.out = process.argv[++i];
  else if (k === '--crf') args.crf = +process.argv[++i];
}
const EP = JSON.parse(fs.readFileSync(path.join(HERE, 'episodes', args.episode + '.json'), 'utf8'));
const W = EP.size[0], H = EP.size[1], FPS = args.fps || EP.fps || 30, DUR = EP.duration;
const SHOTS = EP.shots;

// ---------------------------------------------------------------- helpers
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, k) => a + (b - a) * k;
const easeOut = (k) => 1 - Math.pow(1 - k, 3);
const easeIn = (k) => k * k * k;
const GRAIN_B64 = (() => {
  try { return fs.readFileSync(path.join(HERE, 'grain.png')).toString('base64'); } catch { return null; }
})();

function mulberry(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const f = (n) => Math.round(n * 10) / 10;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function shotAt(t) {
  let i = 0;
  for (let k = 0; k < SHOTS.length; k++) if (SHOTS[k].t <= t + 1e-6) i = k;
  const s = SHOTS[i], next = SHOTS[i + 1];
  const t0 = s.t, t1 = next ? next.t : DUR;
  return { i, shot: s, next, t0, t1, p: clamp((t - t0) / (t1 - t0)) };
}

// Deterministic scene furniture, generated once for the whole film.
const rnd = mulberry(20261224);
const RAIN = Array.from({ length: 190 }, () => ({
  x: rnd() * (W + 400) - 200, y: rnd() * (H + 300), sp: 1500 + rnd() * 1300, len: 26 + rnd() * 46, w: 1 + rnd() * 1.6, o: 0.1 + rnd() * 0.22,
}));
const SPLASH = Array.from({ length: 46 }, () => ({ x: rnd() * W, y: H * 0.78 + rnd() * H * 0.2, ph: rnd(), sp: 1.4 + rnd() * 1.3, r: 6 + rnd() * 16 }));
const FAR = Array.from({ length: 16 }, () => ({ x: rnd() * W, w: 46 + rnd() * 90, h: 220 + rnd() * 330, lit: 0.25 + rnd() * 0.5 }));
const NEAR = Array.from({ length: 9 }, () => ({ x: rnd() * W, w: 90 + rnd() * 120, h: 360 + rnd() * 420 }));
const WINDOWS = (() => {
  const r = mulberry(77), out = [];
  for (const b of FAR) {
    for (let y = 30; y < b.h - 20; y += 26) for (let x = 8; x < b.w - 10; x += 18) {
      const v = r();
      if (v < b.lit * 0.5) out.push({ x: b.x + x, y: H * 0.62 - b.h + y, w: 7, h: 11, c: v < 0.12 ? '#ffd9a0' : v < 0.24 ? '#a7d8ff' : '#f7c8e0', o: 0.35 + r() * 0.5 });
    }
  }
  return out;
})();
const NEON = [
  { x: 120, y: 690, w: 150, h: 54, c: '#ff4d6d', t: 'มินิมาร์ท' },
  { x: 800, y: 760, w: 130, h: 48, c: '#39d0ff', t: 'ซ่อมรถ' },
  { x: 60, y: 900, w: 120, h: 44, c: '#ffd166', t: 'ก๋วยเตี๋ยว' },
];

// ---------------------------------------------------------------- drawing blocks
// A soft glow is a circle of radius 100 painted with a user-space radial gradient, then scaled.
// (objectBoundingBox gradients on wide ellipses came out with a hard rim, so every glow is a
//  uniform circle scaled by the caller instead.)
const soft = (id, r, g, b, a) => `
  <radialGradient id="${id}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="100">
    <stop offset="0" stop-color="rgb(${r},${g},${b})" stop-opacity="${a}"/>
    <stop offset="1" stop-color="rgb(${r},${g},${b})" stop-opacity="0"/>
  </radialGradient>`;

const defs = () => `
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#04060c"/><stop offset="0.4" stop-color="#08131e"/><stop offset="0.75" stop-color="#12222e"/><stop offset="1" stop-color="#0a1620"/>
  </linearGradient>
  <linearGradient id="water" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#11222d"/><stop offset="0.3" stop-color="#08141c"/><stop offset="1" stop-color="#02070b"/>
  </linearGradient>
  <linearGradient id="waterLit" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#244a5d"/><stop offset="0.22" stop-color="#122a37"/><stop offset="0.6" stop-color="#0a1922"/><stop offset="1" stop-color="#040c11"/>
  </linearGradient>
  <linearGradient id="wall" x1="0" y1="0" x2="1" y2="0.4">
    <stop offset="0" stop-color="#101d27"/><stop offset="0.55" stop-color="#0a141c"/><stop offset="1" stop-color="#060d13"/>
  </linearGradient>
  <linearGradient id="legA" x1="0" y1="0" x2="1" y2="0.25">
    <stop offset="0" stop-color="#2a4b5c"/><stop offset="0.35" stop-color="#132833"/><stop offset="1" stop-color="#050b10"/>
  </linearGradient>
  <linearGradient id="legB" x1="0" y1="0" x2="1" y2="0.25">
    <stop offset="0" stop-color="#1c3745"/><stop offset="0.4" stop-color="#0d1d26"/><stop offset="1" stop-color="#04090d"/>
  </linearGradient>
  <linearGradient id="fog" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#5f8ba6" stop-opacity="0"/><stop offset="0.5" stop-color="#5f8ba6" stop-opacity="0.13"/><stop offset="1" stop-color="#5f8ba6" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="vign" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#000" stop-opacity="0.6"/><stop offset="0.32" stop-color="#000" stop-opacity="0"/>
    <stop offset="0.72" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.75"/>
  </linearGradient>
  <linearGradient id="card" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#16242f"/><stop offset="1" stop-color="#080f16"/>
  </linearGradient>
  <linearGradient id="coat" x1="0" y1="0" x2="1" y2="0.2">
    <stop offset="0" stop-color="#000" stop-opacity="0.45"/><stop offset="0.45" stop-color="#000" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="rainfall" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#9fd0ea" stop-opacity="0.55"/><stop offset="1" stop-color="#9fd0ea" stop-opacity="0.12"/>
  </linearGradient>
  ${GRAIN_B64 ? `<pattern id="grain" width="128" height="128" patternUnits="userSpaceOnUse"><image href="data:image/png;base64,${GRAIN_B64}" width="128" height="128"/></pattern>` : ''}
  ${soft('glowM', 255, 45, 120, 0.42)}${soft('glowC', 57, 208, 255, 0.36)}${soft('glowW', 255, 199, 130, 0.55)}${soft('glowP', 190, 230, 255, 0.5)}
</defs>`;

// Ellipse-shaped glow: one radial gradient with 24 stops following a quadratic falloff.
// (Stacking many low-opacity ellipses looked right on paper but resvg rounds each opacity up,
//  so the stack came out far brighter than asked; a fine-grained gradient ramp is exact.)
const GLOW = { glowM: ['255,45,120', 0.30], glowC: ['57,208,255', 0.26], glowW: ['255,199,130', 0.42], glowP: ['190,230,255', 0.5] };
let GID = 0;
function glow(cx, cy, rx, ry, id, op = 1) {
  const [rgb, base0] = GLOW[id] || ['255,255,255', 0.3];
  const base = base0 * op;
  if (base <= 0.004 || rx <= 0.5 || ry <= 0.5) return '';
  const N = 24;
  let stops = '';
  for (let i = 0; i <= N; i++) {
    const o = i / N;
    stops += `<stop offset="${o.toFixed(3)}" stop-color="rgb(${rgb})" stop-opacity="${(base * (1 - o) * (1 - o)).toFixed(4)}"/>`;
  }
  const uid = 'gl' + GID++;
  return `<defs><radialGradient id="${uid}" cx="0.5" cy="0.5" r="0.5">${stops}</radialGradient></defs>` +
    `<ellipse cx="${f(cx)}" cy="${f(cy)}" rx="${f(rx)}" ry="${f(ry)}" fill="url(#${uid})"/>`;
}


function city(t, { far = true } = {}) {
  let s = '';
  if (far) {
    s += glow(W * 0.18, H * 0.6, 470, 250, 'glowM', 0.34) + glow(W * 0.84, H * 0.58, 430, 230, 'glowC', 0.3);
  }
  const list = far ? FAR : NEAR;
  for (const b of list) {
    const y = H * 0.62 - b.h;
    s += `<rect x="${f(b.x)}" y="${f(y)}" width="${f(b.w)}" height="${f(b.h)}" fill="${far ? '#060c13' : '#03070b'}"/>`;
    // a thin lit roof line so the silhouettes separate from the sky
    s += `<rect x="${f(b.x)}" y="${f(y)}" width="${f(b.w)}" height="3" fill="#1d3444" opacity="0.8"/>`;
    if (!far) s += `<rect x="${f(b.x)}" y="${f(y)}" width="${f(b.w)}" height="16" fill="#0b141c"/>`;
  }
  if (far) {
    for (const w of WINDOWS) s += `<rect x="${f(w.x)}" y="${f(w.y)}" width="${w.w}" height="${w.h}" fill="${w.c}" opacity="${f(w.o * 0.5)}"/>`;
    // elevated track (BTS) crossing the frame
    s += `<rect x="0" y="${f(H * 0.5)}" width="${W}" height="20" fill="#03070b"/>` +
      `<rect x="0" y="${f(H * 0.5 - 6)}" width="${W}" height="6" fill="#101d26" opacity="0.7"/>` +
      `<rect x="0" y="${f(H * 0.5 + 20)}" width="${W}" height="14" fill="#000" opacity="0.55"/>`;
    for (let x = 40; x < W; x += 150) s += `<rect x="${x}" y="${f(H * 0.5 + 18)}" width="24" height="${f(H * 0.12 - 18)}" fill="#04090e"/>`;
  }
  return s;
}

function neon(t) {
  let s = '';
  for (const n of NEON) {
    const flick = 0.72 + 0.28 * Math.sin(t * 9 + n.x) * Math.sin(t * 2.3 + n.y);
    s += glow(n.x + n.w / 2, n.y + n.h / 2, n.w * 0.62, n.h * 0.95, n.c === '#39d0ff' ? 'glowC' : 'glowM', 0.55 * flick);
    s += `<rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="8" fill="#050b11" opacity="0.85"/>` +
      `<rect x="${n.x + 3}" y="${n.y + 3}" width="${n.w - 6}" height="${n.h - 6}" rx="6" fill="none" stroke="${n.c}" stroke-width="2" opacity="${f(0.7 * flick)}"/>` +
      `<text x="${n.x + n.w / 2}" y="${n.y + n.h * 0.68}" font-family="Kanit" font-size="${n.h * 0.46}" fill="${n.c}" opacity="${f(0.92 * flick)}" text-anchor="middle">${esc(n.t)}</text>`;
  }
  // one street lamp
  s += glow(W * 0.62, H * 0.47, 300, 200, 'glowW', 0.5);
  s += `<rect x="${W * 0.615}" y="${H * 0.44}" width="8" height="${H * 0.18}" fill="#04080c"/>` +
    `<rect x="${W * 0.575}" y="${H * 0.435}" width="70" height="9" rx="4" fill="#0a1017"/>` +
    `<ellipse cx="${W * 0.62}" cy="${H * 0.442}" rx="15" ry="6" fill="#ffe9c4"/>`;
  return s;
}

function water(t, cam) {
  const y0 = H * 0.62;
  let s = `<rect x="0" y="${f(y0)}" width="${W}" height="${f(H - y0)}" fill="url(#water)"/>`;
  // neon reflections smearing down into the flood water
  s += glow(W * 0.5, y0 + 6, 620, 46, 'glowC', 0.16);
  s += glow(W * 0.16, y0 + 110, 64, 230, 'glowM', 0.16) + glow(W * 0.79, y0 + 100, 56, 200, 'glowC', 0.14) +
    glow(W * 0.575, y0 + 90, 44, 250, 'glowW', 0.09);
  // ripples
  for (let i = 0; i < 12; i++) {
    const yy = y0 + 18 + i * 26 + Math.sin(t * 1.7 + i) * 3;
    const off = -60 + ((t * 30 + i * 110) % 180);
    s += `<path d="M ${f(off)} ${f(yy)} q 70 ${f(-3 - i * 0.15)} 160 0 t 160 0 t 160 0 t 160 0" fill="none" stroke="#8fdcff" stroke-width="1.5" opacity="${f(0.05 + 0.02 * Math.sin(i * 1.7))}"/>`;
  }
  // the downpour hitting the water
  for (const sp of SPLASH) {
    const k = (t * sp.sp + sp.ph) % 1;
    const r = sp.r * (0.3 + k * 1.6), o = (1 - k) * 0.26;
    s += `<ellipse cx="${f(sp.x)}" cy="${f(sp.y)}" rx="${f(r)}" ry="${f(r * 0.2)}" fill="none" stroke="#c9ecff" stroke-width="1.3" opacity="${f(o)}"/>`;
  }
  return s;
}

// Depth haze: two wide, very soft bands. Without these the flat shapes read as stickers.
function haze(t, strong = 1) {
  return glow(W * 0.5, H * 0.6, 760, 150, 'glowC', 0.16 * strong) +
    glow(W * 0.2, H * 0.53, 520, 120, 'glowP', 0.1 * strong) +
    glow(W * 0.8, H * 0.55, 520, 120, 'glowM', 0.08 * strong);
}

// Lightning: a hard flash, then a weaker flicker — lit from behind the skyline.
function lightning(t, times) {
  let o = 0;
  for (const t0 of times) {
    const d = t - t0;
    if (d < 0 || d > 0.9) continue;
    const a = d < 0.06 ? 1 : d < 0.13 ? 0.35 : d < 0.2 ? 0.8 : Math.max(0, 0.5 - (d - 0.2) * 1.1);
    o = Math.max(o, a);
  }
  if (o <= 0.01) return '';
  return `<rect width="${W}" height="${H}" fill="#cfe4ff" opacity="${f(o * 0.16)}"/>` +
    glow(W * 0.62, H * 0.42, W * 0.9, H * 0.35, 'glowP', 0.55 * o);
}

// Foreground layer: out-of-focus droplets, a railing in silhouette and coloured bokeh.
// This is what gives the wide shots depth instead of a flat backdrop.
function foreground(t, gust = 1) {
  let s = '';
  const drops = [[0.1, 0.14, 46], [0.78, 0.22, 38], [0.3, 0.72, 52], [0.86, 0.66, 44]];
  for (const [x, y, r] of drops) {
    const yy = ((y + t * 0.035 * gust) % 1.1) - 0.05;
    s += `<circle cx="${f(x * W)}" cy="${f(yy * H)}" r="${r}" fill="#dcefff" opacity="0.028"/>` +
      `<circle cx="${f(x * W - r * 0.28)}" cy="${f(yy * H - r * 0.34)}" r="${f(r * 0.26)}" fill="#ffffff" opacity="0.05"/>`;
  }
  for (const [x, y, r, c] of [[0.14, 0.3, 46, 'glowM'], [0.86, 0.24, 40, 'glowC'], [0.74, 0.58, 34, 'glowW']]) {
    s += glow(x * W, y * H + Math.sin(t * 0.6 + x * 9) * 6, r, r, c, 0.5);
  }
  // a railing the camera is looking over (only in the wide shots)
  if (gust > 1.1) {
    s += `<g opacity="0.9"><rect x="${-40}" y="${f(H * 0.86)}" width="${f(W + 80)}" height="14" fill="#04070b"/>` +
      `<rect x="${-40}" y="${f(H * 0.895)}" width="${f(W + 80)}" height="9" fill="#020509"/>` +
      `<rect x="${f(W * 0.14)}" y="${f(H * 0.86)}" width="12" height="${f(H * 0.14)}" fill="#04070b"/>` +
      `<rect x="${f(W * 0.72)}" y="${f(H * 0.86)}" width="12" height="${f(H * 0.14)}" fill="#04070b"/>` +
      `<rect x="${-40}" y="${f(H * 0.858)}" width="${f(W + 80)}" height="3" fill="#7fd7ff" opacity="0.12"/></g>`;
  }
  return s;
}

// Water spray lifted off the surface by the rain.
function spray(t) {
  let s = '';
  for (let i = 0; i < 9; i++) {
    const x = ((i * 137 + t * 24 * (1 + (i % 3) * 0.2)) % (W + 120)) - 60;
    const y = H * 0.64 + Math.sin(t * 1.3 + i) * 10 + (i % 4) * 14;
    s += glow(x, y, 120 + (i % 3) * 40, 26, 'glowP', 0.14);
  }
  return s;
}

function rain(t, front = true) {
  let s = '';
  for (const d of RAIN) {
    if ((d.w > 1.7) !== front) continue;
    const span = H + 360;
    const y = ((d.y + t * d.sp) % span) - 200;
    const x = d.x + y * 0.16;
    s += `<line x1="${f(x)}" y1="${f(y)}" x2="${f(x - d.len * 0.16)}" y2="${f(y + d.len)}" stroke="url(#rainfall)" stroke-width="${f(d.w)}" opacity="${f(d.o)}" stroke-linecap="round"/>`;
  }
  return s;
}

// --- characters ------------------------------------------------------------
// A figure is drawn from shapes only: head, hair, torso, two arms, two legs.
// `pose`: call (phone at the ear) | reach (arm out) | run | kneel
const STYLE = process.env.STYLE || 'silhouette';   // 'silhouette' | 'anime'
function figure({ x, y, h = 620, pal, pose = 'call', flip = false, phone = true, t = 0, dark = 0.55, style = STYLE }) {
  const s = h / 620;
  const drawn = style === 'anime';
  // silhouette: a near-black body, only the rim carries colour.  anime: lit skin, coat and hair.
  const body = '#060a0f';
  const skin = drawn ? pal.skin : body, coat = drawn ? pal.coat : body, hair = drawn ? pal.hair : '#0c141d';
  const limbC = body;
  const rim = pal.rim || '#a8e2ff';
  const g = [];
  const shadow = `<g opacity="${dark}">`; // shading pass, drawn under the rim light
  const limb = (x1, y1, x2, y2, w, c) =>
    g.push(`<line x1="${f(x1)}" y1="${f(y1)}" x2="${f(x2)}" y2="${f(y2)}" stroke="${c}" stroke-width="${f(w)}" stroke-linecap="round"/>`);

  const headR = 52 * s;
  const headY = y - h + headR + 10 * s;
  const shoulderY = y - h * 0.775;
  const hipY = y - h * 0.44;

  // legs, sunk into the water
  if (pose === 'run') {
    limb(x - 8 * s, hipY, x - 52 * s, y - 8 * s, 30 * s, limbC);
    limb(x + 8 * s, hipY, x + 62 * s, y - 30 * s, 30 * s, limbC);
  } else if (pose === 'kneel') {
    limb(x, hipY + 40 * s, x - 44 * s, y - 4 * s, 30 * s, limbC);
    limb(x, hipY + 40 * s, x + 38 * s, y - 4 * s, 30 * s, limbC);
  } else {
    limb(x - 13 * s, hipY, x - 21 * s, y - 4 * s, 31 * s, limbC);
    limb(x + 13 * s, hipY, x + 23 * s, y - 4 * s, 31 * s, limbC);
  }
  // coat: shoulders → waist → hem, a little wider at the bottom
  g.push(`<path d="M ${f(x - 66 * s)} ${f(shoulderY)} q ${f(66 * s)} ${f(-30 * s)} ${f(132 * s)} 0 l ${f(22 * s)} ${f(h * 0.36)} q ${f(-30 * s)} ${f(11 * s)} ${f(-56 * s)} ${f(2 * s)} q ${f(-30 * s)} ${f(16 * s)} ${f(-60 * s)} ${f(3 * s)} q ${f(-34 * s)} ${f(-9 * s)} ${f(-60 * s)} ${f(-5 * s)} z" fill="${coat}"/>`);
  // a vertical shadow so the coat has volume instead of reading as a flat slab
  g.push(`<path d="M ${f(x - 66 * s)} ${f(shoulderY)} q ${f(66 * s)} ${f(-30 * s)} ${f(132 * s)} 0 l ${f(22 * s)} ${f(h * 0.36)} q ${f(-88 * s)} ${f(26 * s)} ${f(-176 * s)} 0 z" fill="url(#coat)"/>`);
  // arms
  if (pose === 'reach') {
    limb(x + 40 * s, shoulderY + 22 * s, x + 156 * s, shoulderY + 56 * s, 25 * s, coat);
    limb(x - 40 * s, shoulderY + 22 * s, x - 48 * s, shoulderY + 126 * s, 25 * s, coat);
  } else if (pose === 'run') {
    limb(x + 44 * s, shoulderY + 20 * s, x + 98 * s, shoulderY + 96 * s, 25 * s, coat);
    limb(x - 44 * s, shoulderY + 20 * s, x - 96 * s, shoulderY + 82 * s, 25 * s, coat);
  } else {
    limb(x - 47 * s, shoulderY + 22 * s, x - 36 * s, shoulderY + 136 * s, 25 * s, coat);
    limb(x + 47 * s, shoulderY + 22 * s, x + headR * 0.95, headY + 46 * s, 25 * s, coat); // hand up to the ear
  }
  // neck + head
  g.push(`<rect x="${f(x - 15 * s)}" y="${f(shoulderY - 20 * s)}" width="${f(30 * s)}" height="${f(32 * s)}" fill="${skin}"/>`);
  g.push(`<ellipse cx="${f(x)}" cy="${f(headY)}" rx="${f(headR * 0.88)}" ry="${f(headR)}" fill="${skin}"/>`);
  // jaw/nose shadow keeps the face from being a bare oval

  // hair: cap over the crown, fringe falling to the brow, longer at the back
  g.push(`<path d="M ${f(x - headR * 0.95)} ${f(headY + headR * 0.2)} q ${f(headR * 0.02)} ${f(-headR * 1.5)} ${f(headR * 0.98)} ${f(-headR * 1.28)} q ${f(headR * 0.95)} ${f(0.15 * headR)} ${f(headR * 1.0)} ${f(headR * 1.34)} q ${f(-0.16 * headR)} ${f(-0.62 * headR)} ${f(-0.62 * headR)} ${f(-0.62 * headR)} q ${f(-0.5 * headR)} ${f(0.02 * headR)} ${f(-0.72 * headR)} ${f(0.3 * headR)} q ${f(-0.34 * headR)} ${f(0.1 * headR)} ${f(-0.64 * headR)} ${f(0.16 * headR)} z" fill="${hair}"/>`);
  if (drawn) {
    // anime-ish face: almond eyes with iris + specular, brows, nose shadow, open mouth
    const ex = headR * 0.36, ey = headY + headR * 0.06;
    const eye = (cx0) => `
      <path d="M ${f(cx0 - headR * 0.2)} ${f(ey)} q ${f(headR * 0.2)} ${f(-headR * 0.22)} ${f(headR * 0.4)} 0 q ${f(-headR * 0.2)} ${f(headR * 0.24)} ${f(-headR * 0.4)} 0 z" fill="#f7fbff"/>
      <circle cx="${f(cx0)}" cy="${f(ey + headR * 0.03)}" r="${f(headR * 0.11)}" fill="#2a1d18"/>
      <circle cx="${f(cx0 + headR * 0.04)}" cy="${f(ey - headR * 0.01)}" r="${f(headR * 0.04)}" fill="#ffffff" opacity="0.95"/>
      <path d="M ${f(cx0 - headR * 0.2)} ${f(ey - headR * 0.02)} q ${f(headR * 0.2)} ${f(-headR * 0.2)} ${f(headR * 0.4)} ${f(-headR * 0.02)}" fill="none" stroke="${hair}" stroke-width="${f(4 * s)}" stroke-linecap="round"/>`;
    g.push(eye(x - ex) + eye(x + ex));
    g.push(`<path d="M ${f(x - ex - headR * 0.18)} ${f(headY - headR * 0.34)} q ${f(headR * 0.18)} ${f(-headR * 0.1)} ${f(headR * 0.36)} 0 M ${f(x + ex - headR * 0.18)} ${f(headY - headR * 0.34)} q ${f(headR * 0.18)} ${f(-headR * 0.1)} ${f(headR * 0.36)} 0" fill="none" stroke="${hair}" stroke-width="${f(5 * s)}" stroke-linecap="round" opacity="0.9"/>`);
    g.push(`<path d="M ${f(x + headR * 0.06)} ${f(headY + headR * 0.16)} q ${f(headR * 0.08)} ${f(headR * 0.12)} ${f(-headR * 0.04)} ${f(headR * 0.14)}" fill="none" stroke="#8a5f46" stroke-width="${f(3 * s)}" opacity="0.55" stroke-linecap="round"/>`);
    g.push(`<path d="M ${f(x - headR * 0.15)} ${f(headY + headR * 0.5)} q ${f(headR * 0.16)} ${f(headR * 0.3)} ${f(headR * 0.32)} 0 q ${f(-headR * 0.16)} ${f(-headR * 0.12)} ${f(-headR * 0.32)} 0 z" fill="#4a1f22"/>`);
    // cheeks catch the phone light
    g.push(`<ellipse cx="${f(x + headR * 0.55)}" cy="${f(headY + headR * 0.3)}" rx="${f(headR * 0.3)}" ry="${f(headR * 0.34)}" fill="#ffe6cf" opacity="0.12"/>`);
  }

  if (!drawn) {
    // half-lit face: sockets, a lash line and a wet glint so it reads as a scared person,
    // never a smiley — the mouth is open, the brows are up at the inner end
    const ey = headY + headR * 0.02, ex = headR * 0.3;
    for (const sx of [-1, 1]) {
      const cx0 = x + sx * ex;
      g.push(`<ellipse cx="${f(cx0)}" cy="${f(ey)}" rx="${f(headR * 0.16)}" ry="${f(headR * 0.11)}" fill="#04080d" opacity="0.5"/>`);
      g.push(`<path d="M ${f(cx0 - headR * 0.14)} ${f(ey - headR * 0.04)} q ${f(headR * 0.14)} ${f(-headR * 0.09)} ${f(headR * 0.28)} ${f(-headR * 0.01)}" fill="none" stroke="#02060a" stroke-width="${f(5 * s)}" stroke-linecap="round"/>`);
      g.push(`<ellipse cx="${f(cx0)}" cy="${f(ey + headR * 0.005)}" rx="${f(headR * 0.07)}" ry="${f(headR * 0.045)}" fill="#e4f2fb" opacity="0.58"/>`);
      g.push(`<circle cx="${f(cx0 - sx * headR * 0.015)}" cy="${f(ey)}" r="${f(headR * 0.024)}" fill="#080f15"/>`);
      g.push(`<ellipse cx="${f(cx0)}" cy="${f(ey + headR * 0.05)}" rx="${f(headR * 0.085)}" ry="${f(headR * 0.018)}" fill="#9fd0ea" opacity="0.2"/>`);
      g.push(`<path d="M ${f(cx0 - sx * headR * 0.19)} ${f(headY - headR * 0.19)} q ${f(sx * headR * 0.13)} ${f(-headR * 0.11)} ${f(sx * headR * 0.31)} ${f(-headR * 0.02)}" fill="none" stroke="#8fc4dd" stroke-width="${f(4 * s)}" opacity="0.26" stroke-linecap="round"/>`);
    }
    // nose shadow, then the open mouth
    g.push(`<path d="M ${f(x + headR * 0.03)} ${f(headY + headR * 0.05)} q ${f(headR * 0.09)} ${f(headR * 0.15)} ${f(-headR * 0.03)} ${f(headR * 0.2)}" fill="none" stroke="#04080d" stroke-width="${f(4.5 * s)}" opacity="0.45" stroke-linecap="round"/>`);
    g.push(`<ellipse cx="${f(x)}" cy="${f(headY + headR * 0.46)}" rx="${f(headR * 0.1)}" ry="${f(headR * 0.065)}" fill="#050a0e"/>`);
    g.push(`<path d="M ${f(x - headR * 0.09)} ${f(headY + headR * 0.415)} q ${f(headR * 0.09)} ${f(-headR * 0.06)} ${f(headR * 0.18)} 0" fill="none" stroke="#cfe9f7" stroke-width="${f(2.4 * s)}" opacity="0.2" stroke-linecap="round"/>`);
    // the fringe edge, so the hair reads as hair and not a headband
    g.push(`<path d="M ${f(x - headR * 0.62)} ${f(headY - headR * 0.34)} q ${f(headR * 0.18)} ${f(headR * 0.24)} ${f(headR * 0.5)} ${f(headR * 0.1)} q ${f(headR * 0.3)} ${f(-headR * 0.08)} ${f(headR * 0.52)} ${f(0.04 * headR)}" fill="none" stroke="#1d2c3a" stroke-width="${f(3.2 * s)}" opacity="0.75" stroke-linecap="round"/>`);
    // jaw and chin catch a little of the street, so the head is not a sticker
    g.push(`<path d="M ${f(x - headR * 0.78)} ${f(headY + headR * 0.2)} q ${f(headR * 0.28)} ${f(headR * 0.86)} ${f(headR * 0.9)} ${f(headR * 0.66)}" fill="none" stroke="${rim}" stroke-width="${f(2.6 * s)}" opacity="0.18" stroke-linecap="round"/>`);
  }

  // a sliver of the phone's light on the cheek, and nothing else — the face stays in shadow
  g.push(`<path d="M ${f(x + headR * 0.28)} ${f(headY - headR * 0.35)} q ${f(headR * 0.5)} ${f(headR * 0.55)} ${f(headR * 0.12)} ${f(headR * 1.1)} q ${f(-headR * 0.34)} ${f(-headR * 0.25)} ${f(-headR * 0.25)} ${f(-headR * 0.9)} z" fill="#cdeaff" opacity="0.08"/>`);
  // rim light: a bright edge on the lit side of the silhouette
  g.push(`<path d="M ${f(x - headR * 0.9)} ${f(headY - headR * 0.45)} q ${f(headR * 0.16)} ${f(-headR * 0.95)} ${f(headR * 1.2)} ${f(-headR * 0.7)}" fill="none" stroke="${rim}" stroke-width="${f(3.4 * s)}" opacity="0.55" stroke-linecap="round"/>`);
  g.push(`<path d="M ${f(x - 66 * s)} ${f(shoulderY + 6 * s)} q ${f(-6 * s)} ${f(h * 0.16)} ${f(-2 * s)} ${f(h * 0.34)}" fill="none" stroke="${rim}" stroke-width="${f(3 * s)}" opacity="0.32"/>`);
  g.push(`<path d="M ${f(x + 68 * s)} ${f(shoulderY + 6 * s)} q ${f(10 * s)} ${f(h * 0.14)} ${f(16 * s)} ${f(h * 0.3)}" fill="none" stroke="${rim}" stroke-width="${f(2.4 * s)}" opacity="0.22"/>`);
  // phone, its light on the cheek, and a wet reflection under the feet
  if (phone) {
    const px = x + headR * 1.02, py = headY + 42 * s;
    g.push(glow(px, py, 150 * s, 150 * s, 'glowP', 0.75));
    g.push(`<rect x="${f(px - 9 * s)}" y="${f(py - 17 * s)}" width="${f(18 * s)}" height="${f(34 * s)}" rx="${f(4 * s)}" fill="#0a1016" stroke="#bfe9ff" stroke-width="${f(1.8 * s)}"/>`);
  }
  // feet just under the surface, and the wet ring they make
  g.push(`<ellipse cx="${f(x - 22 * s)}" cy="${f(y - 2 * s)}" rx="${f(17 * s)}" ry="${f(8 * s)}" fill="#05090e"/>` +
    `<ellipse cx="${f(x + 24 * s)}" cy="${f(y - 2 * s)}" rx="${f(17 * s)}" ry="${f(8 * s)}" fill="#05090e"/>`);
  g.push(`<ellipse cx="${f(x)}" cy="${f(y + 8 * s)}" rx="${f(76 * s)}" ry="${f(13 * s)}" fill="#000" opacity="0.45"/>`);
  g.push(`<ellipse cx="${f(x)}" cy="${f(y + 10 * s)}" rx="${f(104 * s)}" ry="${f(17 * s)}" fill="none" stroke="#8fdcff" stroke-width="${f(1.6 * s)}" opacity="0.22"/>`);
  return `<g transform="${flip ? `translate(${f(2 * x)} 0) scale(-1 1)` : ''}">${g.join('')}</g>`;
}

// --- UI: subtitles, product cards, end card --------------------------------
// Insert shots — these are what let the film cut every 1.5 s without new characters.
// Each one is lit from a single source so the shape reads in a dark frame.
const place = (x, y, rot, inner) => `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)})">${inner}</g>`;

// shared backdrop for the insert shots: dark grade, one bright band at the waterline
function insertStage(t, wy, warm = 0.4) {
  let g = `<rect width="${W}" height="${H}" fill="#05090e"/>`;
  g += glow(W * 0.5, wy - 20, W * 0.95, H * 0.22, 'glowC', 0.5);
  g += glow(W * 0.12, wy + 30, W * 0.5, H * 0.1, 'glowW', warm);
  g += `<rect x="0" y="${f(wy)}" width="${W}" height="${f(H - wy)}" fill="url(#waterLit)"/>`;
  g += `<rect x="0" y="${f(wy)}" width="${W}" height="7" fill="#d6f2ff" opacity="0.3"/>`;
  for (let i = 0; i < 9; i++) {
    const yy = wy + 26 + i * (H - wy) * 0.1;
    const off = -90 + ((t * 42 + i * 130) % 240);
    g += `<path d="M ${f(off)} ${f(yy)} q 140 ${f(-4)} 280 0 t 280 0 t 280 0" fill="none" stroke="#9fe4ff" stroke-width="2.5" opacity="${f(0.2 - i * 0.017)}"/>`;
  }
  return g;
}

function insert(t, which) {
  const jit = Math.sin(t * 9.3) * 3;

  if (which === 'latch') {
    // inside the room: the shut door, lit from below by the phone in her hand
    const wy = H * 0.8;
    const dx = W * 0.22, dw = W * 0.56, dy = -60, dh = wy - dy;
    const lit = '#b9e2f6';
    let g = insertStage(t, wy, 0.55);
    g += glow(W * 0.06, H * 0.94, W * 0.55, H * 0.3, 'glowP', 0.5);
    g += `<g transform="translate(${f(jit)} 0)">`;
    // wall + frame
    g += `<rect x="0" y="0" width="${W}" height="${f(wy)}" fill="url(#wall)"/>`;
    g += `<rect x="${f(dx - 26)}" y="${f(dy - 30)}" width="${f(dw + 52)}" height="${f(dh + 40)}" fill="#060b11"/>`;
    g += `<rect x="${f(dx)}" y="${f(dy)}" width="${f(dw)}" height="${f(dh)}" fill="#1a2a36"/>`;
    // paint: recessed panels, wet streaks
    g += `<rect x="${f(dx + dw * 0.1)}" y="${f(dy + dh * 0.05)}" width="${f(dw * 0.8)}" height="${f(dh * 0.27)}" fill="none" stroke="#243a48" stroke-width="8"/>`;
    g += `<rect x="${f(dx + dw * 0.1)}" y="${f(dy + dh * 0.39)}" width="${f(dw * 0.8)}" height="${f(dh * 0.34)}" fill="none" stroke="#243a48" stroke-width="8"/>`;
    for (let i = 0; i < 5; i++) {
      g += `<rect x="${f(dx + dw * (0.2 + i * 0.15))}" y="${f(dy + dh * 0.1)}" width="5" height="${f(dh * (0.16 + (i % 3) * 0.12))}" rx="2.5" fill="${lit}" opacity="0.08"/>`;
    }
    // hinges on the left jamb
    for (const fy of [0.16, 0.5, 0.84]) {
      g += `<rect x="${f(dx - 30)}" y="${f(dy + dh * fy)}" width="46" height="104" rx="9" fill="#1e2f3b" stroke="#4d6b7e" stroke-width="3.5"/>` +
        `<circle cx="${f(dx + 4)}" cy="${f(dy + dh * fy + 26)}" r="7" fill="#8fb2c6"/><circle cx="${f(dx + 4)}" cy="${f(dy + dh * fy + 78)}" r="7" fill="#8fb2c6"/>`;
    }
    // deadbolt + lever on the right
    const px = dx + dw * 0.62, pw = dw * 0.28, py = dy + dh * 0.4, ph = dh * 0.15;
    g += `<rect x="${f(px)}" y="${f(py)}" width="${f(pw)}" height="${f(ph)}" rx="12" fill="#22333f" stroke="#7fa6bd" stroke-width="4"/>`;
    g += `<circle cx="${f(px + pw * 0.5)}" cy="${f(py + ph * 0.33)}" r="13" fill="#080f15" stroke="${lit}" stroke-width="3" opacity="0.95"/>`;
    g += `<rect x="${f(px + pw * 0.5 - 8)}" y="${f(py + ph * 0.42)}" width="16" height="26" rx="5" fill="#080f15"/>`;
    g += `<rect x="${f(px + pw + 4)}" y="${f(py + ph * 0.55)}" width="118" height="34" rx="17" fill="#2a3d4b" stroke="#8fb2c6" stroke-width="3.5"/>`;
    g += `<rect x="${f(px + pw + 12)}" y="${f(py + ph * 0.55)}" width="100" height="10" rx="5" fill="${lit}" opacity="0.4"/>`;
    // the chain, from the door round to the jamb plate, slack in the middle
    const jx = dx + dw + 18;
    g += `<rect x="${f(jx)}" y="${f(dy + dh * 0.24)}" width="54" height="86" rx="10" fill="#22333f" stroke="#7fa6bd" stroke-width="3.5"/>`;
    const a = [dx + dw - 4, dy + dh * 0.32], b = [jx + 27, dy + dh * 0.31];
    for (let i = 0; i < 9; i++) {
      const u = i / 8;
      const x = a[0] + (b[0] - a[0]) * u;
      const y = a[1] + (b[1] - a[1]) * u + Math.sin(Math.PI * u) * 54 + Math.sin(t * 2.2 + i * 0.8) * 1.5;
      g += `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${i % 2 ? 10 : 17}" ry="${i % 2 ? 17 : 10}" fill="none" stroke="#9fc6da" stroke-width="4.5"/>`;
    }
    // water squeezing in under the door
    g += `<path d="M ${f(dx)} ${f(wy - 6)} l ${f(dw)} 0 l ${f(dw * 0.08)} ${f(H * 0.06)} l ${f(-dw * 1.16)} 0 z" fill="#cdeeff" opacity="0.14"/>`;
    g += `<rect x="${f(dx)}" y="${f(wy - 6)}" width="${f(dw)}" height="7" fill="#e6f7ff" opacity="0.55"/>`;
    g += `</g>`;
    return g + rain(t, true);
  }

  if (which === 'water') {
    // wading: a pair of legs in the flood, seen low and close from the front
    const wy = H * 0.58;
    let g = insertStage(t, wy, 0.5);
    const leg = (cx, w, ph, fill, sc) => {
      const yTop = H * 0.02, yKnee = H * 0.3, yAnkle = H * 0.5;
      const sway = Math.sin(t * 1.5 + ph) * 6;
      const tw = w * 1.15, kw = w, aw = w * 0.62;
      const d = `M ${-tw / 2} ${yTop} L ${tw / 2} ${yTop} L ${kw * 0.5} ${yKnee - 40} ` +
        `Q ${kw * 0.55} ${yKnee} ${kw * 0.46} ${yKnee + 60} L ${aw * 0.42} ${yAnkle} ` +
        `L ${-aw * 0.42} ${yAnkle} L ${-kw * 0.46} ${yKnee + 60} ` +
        `Q ${-kw * 0.55} ${yKnee} ${-kw * 0.5} ${yKnee - 40} Z`;
      let s = `<g transform="translate(${f(cx + sway)} 0)">`;
      // foot under the surface
      s += `<ellipse cx="0" cy="${f(yAnkle + 54)}" rx="${f(aw * 0.62)}" ry="${f(aw * 0.34)}" fill="#071018" opacity="0.9"/>`;
      s += `<path d="${d}" fill="url(#${fill})"/>`;
      // shorts hem, so the shape reads as a person and not a post
      s += `<rect x="${f(-tw * 0.66)}" y="${f(yTop - 10)}" width="${f(tw * 1.32)}" height="64" rx="14" fill="#050a0f"/>`;
      s += `<rect x="${f(-tw * 0.66)}" y="${f(yTop + 46)}" width="${f(tw * 1.32)}" height="7" fill="#8fc4dd" opacity="0.3"/>`;
      // wet rim light down the lit edge
      s += `<path d="M ${f(-tw * 0.5 + 4)} ${f(yTop)} L ${f(-kw * 0.5 + 6)} ${f(yKnee - 40)} Q ${f(-kw * 0.5 + 8)} ${f(yKnee)} ${f(-kw * 0.44)} ${f(yKnee + 60)} L ${f(-aw * 0.4)} ${f(yAnkle)}" fill="none" stroke="#d6f2ff" stroke-width="8" opacity="0.6" stroke-linecap="round"/>`;
      s += `<path d="M ${f(tw * 0.5 - 4)} ${f(yTop)} L ${f(kw * 0.5 - 8)} ${f(yKnee - 40)} Q ${f(kw * 0.5 - 10)} ${f(yKnee)} ${f(kw * 0.44)} ${f(yKnee + 60)} L ${f(aw * 0.4)} ${f(yAnkle)}" fill="none" stroke="#6fb4d2" stroke-width="5" opacity="0.32" stroke-linecap="round"/>`;
      s += `<ellipse cx="${f(-w * 0.06)}" cy="${f(yKnee - 6)}" rx="${f(w * 0.3)}" ry="${f(w * 0.16)}" fill="#bfe6f8" opacity="0.1"/>`;
      s += `</g>`;
      return s;
    };
    g += leg(W * 0.62, 176, 0, 'legB');
    g += leg(W * 0.36, 160, 1.6, 'legA');
    // the surface breaks around the legs
    for (const [cx, w, ph] of [[W * 0.36, 160, 1.6], [W * 0.62, 176, 0]]) {
      const x = cx + Math.sin(t * 1.5 + ph) * 6;
      const rw = w * 0.55;
      g += `<ellipse cx="${f(x)}" cy="${f(wy)}" rx="${f(rw * 1.2)}" ry="${f(rw * 0.4)}" fill="#e8f8ff" opacity="0.32"/>`;
      g += `<ellipse cx="${f(x)}" cy="${f(wy + 4)}" rx="${f(rw)}" ry="${f(rw * 0.26)}" fill="#0a1a24" opacity="0.55"/>`;
      for (let i = 0; i < 4; i++) {
        const u = (t * 0.5 + i / 4 + ph * 0.1) % 1;
        g += `<ellipse cx="${f(x)}" cy="${f(wy + 6)}" rx="${f(rw * (0.9 + u * 2))}" ry="${f(rw * (0.24 + u * 0.5))}" fill="none" stroke="#d6f2ff" stroke-width="3" opacity="${f(0.3 * (1 - u))}"/>`;
      }
    }
    g += spray(t);
    return g + rain(t, true);
  }

  if (which === 'hand') {
    // a fist closed on the wet railing, seen from the side
    const barY = H * 0.64;
    let g = insertStage(t, H * 0.9, 0.45);
    g += glow(W * 0.5, H * 0.55, W * 0.9, H * 0.3, 'glowW', 0.2);
    g += glow(W * 0.12, H * 0.32, W * 0.6, H * 0.3, 'glowC', 0.28);
    g += `<g transform="translate(${f(jit * 0.4)} ${f(Math.sin(t * 3.1) * 2)}">`;
    // rail
    g += `<rect x="-40" y="${f(barY)}" width="${W + 80}" height="58" rx="29" fill="#0e1a22"/>`;
    g += `<rect x="-40" y="${f(barY)}" width="${W + 80}" height="14" rx="7" fill="#cfe9f7" opacity="0.5"/>`;
    g += `<rect x="-40" y="${f(barY + 44)}" width="${W + 80}" height="14" rx="7" fill="#000" opacity="0.55"/>`;
    // forearm, from the bottom left, tapering into the wrist
    g += `<path d="M ${f(-40)} ${f(barY + 300)} L ${f(W * 0.24)} ${f(barY + 96)} L ${f(W * 0.52)} ${f(barY + 24)} L ${f(W * 0.6)} ${f(barY + 210)} L ${f(W * 0.3)} ${f(H)} Z" fill="#0b141b"/>`;
    g += `<path d="M ${f(-40)} ${f(barY + 296)} L ${f(W * 0.22)} ${f(barY + 92)}" stroke="#8fc4dd" stroke-width="7" opacity="0.35"/>`;
    // the fist: back of the hand above the bar
    g += `<path d="M ${f(W * 0.2)} ${f(barY + 6)} Q ${f(W * 0.24)} ${f(barY - 170)} ${f(W * 0.44)} ${f(barY - 168)} Q ${f(W * 0.62)} ${f(barY - 166)} ${f(W * 0.64)} ${f(barY + 4)} Q ${f(W * 0.42)} ${f(barY + 40)} ${f(W * 0.2)} ${f(barY + 6)} Z" fill="#0f1c25" stroke="#42606f" stroke-width="3.5"/>`;
    // knuckle ridges
    for (let i = 0; i < 4; i++) {
      const x = W * (0.28 + i * 0.085);
      g += `<ellipse cx="${f(x)}" cy="${f(barY - 128 + (i % 2) * 6)}" rx="${f(W * 0.04)}" ry="${f(H * 0.022)}" fill="#132430" stroke="#42606f" stroke-width="2.5"/>`;
    }
    // fingers curled round the front of the bar, tips tucked under
    for (let i = 0; i < 4; i++) {
      const x = W * (0.275 + i * 0.088);
      const fw = W * 0.072;
      g += `<rect x="${f(x)}" y="${f(barY + 30 + i * 4)}" width="${f(fw)}" height="${f(64 + i * 4)}" rx="${f(fw * 0.45)}" fill="#0d1a22" stroke="#42606f" stroke-width="3"/>`;
      g += `<rect x="${f(x + fw * 0.18)}" y="${f(barY + 40 + i * 4)}" width="6" height="${f(44)}" rx="3" fill="#bfe0f2" opacity="0.3"/>`;
    }
    // thumb laid along the top of the bar
    g += `<path d="M ${f(W * 0.22)} ${f(barY - 24)} Q ${f(W * 0.1)} ${f(barY + 46)} ${f(W * 0.3)} ${f(barY + 70)} Q ${f(W * 0.44)} ${f(barY + 84)} ${f(W * 0.46)} ${f(barY + 30)} Q ${f(W * 0.34)} ${f(barY + 8)} ${f(W * 0.22)} ${f(barY - 24)} Z" fill="#0f1c25" stroke="#42606f" stroke-width="3.5"/>`;
    g += `<path d="M ${f(W * 0.225)} ${f(barY - 16)} Q ${f(W * 0.13)} ${f(barY + 42)} ${f(W * 0.3)} ${f(barY + 62)}" fill="none" stroke="#bfe0f2" stroke-width="6" opacity="0.35"/>`;
    g += `</g>`;
    return g + rain(t, true);
  }

  // debris drifting on the flood: things you can actually name
  const wy = H * 0.6;
  let g = insertStage(t, wy, 0.4);
  const items = [
    { sp: 26, y: wy + 70, sc: 1.5, kind: 'thong', rot: -14 },
    { sp: 44, y: wy + 250, sc: 1.25, kind: 'bottle', rot: 16 },
    { sp: 18, y: wy + 470, sc: 1.7, kind: 'bag', rot: 7 },
    { sp: 34, y: wy + 690, sc: 1.1, kind: 'cup', rot: -9 },
  ];
  const bits = items.map((it, i) => {
    const x = ((i * 380 + t * it.sp) % (W + 620)) - 310;
    const bob = Math.sin(t * 1.1 + i * 1.7) * 8;
    const rot = it.rot + Math.sin(t * 0.7 + i) * 8;
    let inner = '';
    if (it.kind === 'thong') {
      inner += `<rect x="-96" y="-40" width="192" height="80" rx="40" fill="#0e1b23" stroke="#6d93a9" stroke-width="5"/>`;
      inner += `<path d="M -74 -22 L 74 -22" stroke="#9fc6da" stroke-width="5" opacity="0.5"/>`;
      inner += `<path d="M -42 -16 L 2 2 L 44 -16" fill="none" stroke="#7fa6bd" stroke-width="9" stroke-linecap="round"/>`;
      inner += `<circle cx="2" cy="2" r="8" fill="#b9e2f6"/>`;
    } else if (it.kind === 'bottle') {
      inner += `<rect x="-34" y="-86" width="68" height="152" rx="24" fill="#0e1b23" stroke="#6d93a9" stroke-width="5"/>`;
      inner += `<rect x="-17" y="-118" width="34" height="36" rx="7" fill="#0e1b23" stroke="#6d93a9" stroke-width="5"/>`;
      inner += `<rect x="-22" y="-136" width="44" height="22" rx="8" fill="#1b2c37" stroke="#9fc6da" stroke-width="3.5"/>`;
      inner += `<rect x="-27" y="-52" width="11" height="92" rx="5.5" fill="#cfeaff" opacity="0.35"/>`;
      inner += `<rect x="-88" y="-70" width="34" height="34" rx="8" fill="none" stroke="#6d93a9" stroke-width="4" opacity="0.55"/>`;
    } else if (it.kind === 'bag') {
      inner += `<path d="M -92 -34 Q -104 30 -44 38 Q 14 46 48 22 Q 88 36 94 -8 Q 98 -48 42 -44 Q -32 -56 -92 -34 Z" fill="#0e1b23" stroke="#6d93a9" stroke-width="5"/>`;
      inner += `<path d="M -76 -28 Q -6 -36 66 -12" fill="none" stroke="#cfeaff" stroke-width="5" opacity="0.35"/>`;
      inner += `<path d="M -22 -36 l 14 -30 l 10 28" fill="none" stroke="#6d93a9" stroke-width="6"/>`;
    } else {
      inner += `<path d="M -36 -62 L 36 -62 L 50 50 L -50 50 Z" fill="#0e1b23" stroke="#6d93a9" stroke-width="5"/>`;
      inner += `<ellipse cx="0" cy="-64" rx="38" ry="13" fill="#1b2c37" stroke="#9fc6da" stroke-width="3.5"/>`;
      inner += `<rect x="-31" y="-32" width="9" height="62" rx="4.5" fill="#cfeaff" opacity="0.32"/>`;
    }
    return `<ellipse cx="${f(x)}" cy="${f(it.y + 46 + bob)}" rx="${f(104 * it.sc)}" ry="${f(20 * it.sc)}" fill="#000" opacity="0.5"/>` +
      `<ellipse cx="${f(x)}" cy="${f(it.y + 44 + bob)}" rx="${f(126 * it.sc)}" ry="${f(30 * it.sc)}" fill="none" stroke="#bfe9ff" stroke-width="3" opacity="0.2"/>` +
      place(x, it.y + bob, rot, `<g transform="scale(${f(it.sc)})">${inner}</g>`);
  });
  return g + bits.join('') + spray(t) + rain(t, true);
}

function subtitle(text) {
  if (!text) return '';
  const words = text.split(' ');
  const size = text.length > 26 ? 58 : 66;
  const y = H * 0.845;
  const parts = words.map((w) => (w === 'A' || w === 'B' || w === 'A/B' ? `<tspan fill="#ffd166">${esc(w)}</tspan>` : esc(w))).join(' ');
  return `<g>
    <text x="${W / 2 + 3}" y="${y + 4}" font-family="Kanit" font-size="${size}" font-weight="600" fill="#000" opacity="0.55" text-anchor="middle" style="paint-order:stroke" stroke="#000" stroke-width="10" stroke-linejoin="round">${parts}</text>
    <text x="${W / 2}" y="${y}" font-family="Kanit" font-size="${size}" font-weight="600" fill="#ffffff" text-anchor="middle" style="paint-order:stroke" stroke="#05070a" stroke-width="10" stroke-linejoin="round" letter-spacing="0.5">${parts}</text>
  </g>`;
}

function productGlyph(kind, cx, cy, w, h) {
  if (kind === 'speaker') {
    return `<g>
      <rect x="${cx - w / 2}" y="${cy - h / 2}" width="${w}" height="${h}" rx="${w * 0.14}" fill="#1c2733" stroke="#3c4d5e" stroke-width="2"/>
      <rect x="${cx - w / 2 + 8}" y="${cy - h / 2 + 8}" width="${w - 16}" height="${h - 16}" rx="${w * 0.1}" fill="#131c25"/>
      <circle cx="${cx}" cy="${cy + h * 0.08}" r="${h * 0.19}" fill="#0b1319" stroke="#4b6274" stroke-width="3"/>
      <circle cx="${cx}" cy="${cy + h * 0.08}" r="${h * 0.09}" fill="#22313d"/>
      <text x="${cx}" y="${cy - h * 0.2}" font-family="Kanit" font-size="${h * 0.16}" fill="#cfdae4" text-anchor="middle">JMAX</text>
    </g>`;
  }
  if (kind === 'ledstring') {
    // a garland of bulbs on a wavy cable, with the small controller box at one end
    const n = 10, x0 = cx - w * 0.46, x1 = cx + w * 0.36;
    const pt = (i) => {
      const u = i / (n - 1);
      return [x0 + (x1 - x0) * u, cy + Math.sin(u * Math.PI * 2.4) * h * 0.2];
    };
    let cable = `M ${f(x0)} ${f(pt(0)[1])}`;
    for (let i = 1; i < n; i++) cable += ` L ${f(pt(i)[0])} ${f(pt(i)[1])}`;
    const bulbs = Array.from({ length: n }, (_, i) => {
      const [x, y] = pt(i);
      return `<circle cx="${f(x)}" cy="${f(y)}" r="${f(h * 0.075)}" fill="#ffd166" opacity="0.22"/>` +
        `<circle cx="${f(x)}" cy="${f(y)}" r="${f(h * 0.04)}" fill="#ffeab5"/>`;
    }).join('');
    return `<g>
      <path d="${cable}" fill="none" stroke="#33475a" stroke-width="${f(h * 0.035)}" stroke-linejoin="round"/>
      ${bulbs}
      <rect x="${f(x1 + w * 0.02)}" y="${f(cy - h * 0.12)}" width="${f(w * 0.16)}" height="${f(h * 0.24)}" rx="${f(h * 0.05)}" fill="#1c2933" stroke="#4b6274" stroke-width="2"/>
      <rect x="${f(x1 + w * 0.06)}" y="${f(cy - h * 0.05)}" width="${f(w * 0.08)}" height="${f(h * 0.1)}" rx="3" fill="#8ff2ff" opacity="0.55"/>
    </g>`;
  }
  if (kind === 'longbrush') {
    // telescopic handle with an angled hexagonal head and bristles
    const L = w * 0.86;
    return `<g>
      <rect x="${cx - L / 2}" y="${cy - h * 0.05}" width="${L}" height="${h * 0.1}" rx="${h * 0.05}" fill="#33475a"/>
      <rect x="${cx - L / 2}" y="${cy - h * 0.05}" width="${L * 0.42}" height="${h * 0.1}" rx="${h * 0.05}" fill="#4d6478"/>
      <rect x="${cx + L / 2 - w * 0.02}" y="${cy - h * 0.05}" width="${w * 0.1}" height="${h * 0.1}" rx="4" fill="#8a9dae"/>
      <g transform="rotate(-18 ${cx + L / 2} ${cy})">
        <path d="M ${f(cx + L / 2)} ${f(cy - h * 0.16)} l ${f(w * 0.2)} ${f(-h * 0.02)} l ${f(w * 0.05)} ${f(h * 0.16)} l ${f(-w * 0.2)} ${f(h * 0.1)} z" fill="#2a3f4e" stroke="#6f8699" stroke-width="2.5"/>
        ${Array.from({ length: 5 }, (_, i) => `<line x1="${f(cx + L / 2 + w * 0.03 + i * w * 0.04)}" y1="${f(cy + h * 0.14)}" x2="${f(cx + L / 2 + w * 0.02 + i * w * 0.04)}" y2="${f(cy + h * 0.24)}" stroke="#9fb6c6" stroke-width="2" opacity="0.8"/>`).join('')}
      </g>
    </g>`;
  }
  // remote-control truck: body, cabin, four wheels
  const bw = w * 0.86, bh = h * 0.46;
  return `<g>
    <rect x="${cx - bw / 2}" y="${cy - bh * 0.15}" width="${bw}" height="${bh}" rx="${bh * 0.22}" fill="#2b1f4a" stroke="#6f5ad6" stroke-width="2"/>
    <rect x="${cx - bw * 0.22}" y="${cy - bh * 0.72}" width="${bw * 0.5}" height="${bh * 0.62}" rx="${bh * 0.2}" fill="#3a2a63" stroke="#6f5ad6" stroke-width="2"/>
    <rect x="${cx - bw * 0.16}" y="${cy - bh * 0.62}" width="${bw * 0.34}" height="${bh * 0.4}" rx="6" fill="#8ff2ff" opacity="0.55"/>
    ${[-1, 1].map((sx) => [-1, 1].map((sy) => `<circle cx="${cx + sx * bw * 0.3}" cy="${cy + bh * 0.5 + sy * 6}" r="${bh * 0.34}" fill="#0c0f14" stroke="#5c6b7a" stroke-width="3"/>`).join('')).join('')}
  </g>`;
}

function card(p, side, cy) {
  const cw = W * 0.4, ch = 470;
  const cx = side === 'A' ? W * 0.28 : W * 0.72;
  const accent = side === 'A' ? '#39d0ff' : '#ff4d6d';
  return `<g>
    <rect x="${cx - cw / 2}" y="${cy - ch / 2}" width="${cw}" height="${ch}" rx="28" fill="url(#card)" stroke="${accent}" stroke-width="4" opacity="0.97"/>
    <rect x="${cx - cw / 2}" y="${cy - ch / 2}" width="${cw}" height="72" rx="28" fill="${accent}" opacity="0.9"/>
    <text x="${cx}" y="${cy - ch / 2 + 52}" font-family="Kanit" font-size="46" fill="#06121a" text-anchor="middle" font-weight="600">${side}</text>
    ${productGlyph(p.kind, cx, cy - ch / 2 + 205, cw * 0.66, 190)}
    <text x="${cx}" y="${cy - ch / 2 + 330}" font-family="Kanit" font-size="34" fill="#eaf4ff" text-anchor="middle">${esc(p.name)}</text>
    <text x="${cx}" y="${cy - ch / 2 + 372}" font-family="Kanit" font-size="26" fill="#9fb6c8" text-anchor="middle">${esc(p.tag)}</text>
    <text x="${cx}" y="${cy - ch / 2 + 428}" font-family="Kanit" font-size="40" fill="#ffd166" text-anchor="middle">${esc(p.price)}</text>
  </g>`;
}

// ---------------------------------------------------------------- composition
function frame(t) {
  const { shot, t0, p } = shotAt(t);
  const zoom = (shot.cam ? shot.cam[0] : 1) + 0.02 * p;
  const panY = (shot.cam ? shot.cam[1] : 0) * H + p * 8;
  const shake = Math.sin(t * 13.7) * 1.6 + Math.sin(t * 31.1) * 0.9;
  const kind = shot.kind;

  const cam = (inner) =>
    `<g transform="translate(${f(W / 2 + shake)} ${f(H / 2 + panY)}) scale(${f(zoom * 100) / 100}) translate(${f(-W / 2)} ${f(-H / 2)})">${inner}</g>`;

  const recent = clamp((t - t0) / 0.25); // 0..1 after a cut, used for a quick fade-in
  let scene = '';

  if (kind === 'black') {
    scene = `<rect width="${W}" height="${H}" fill="#02040a"/>` +
      `<text x="${W / 2}" y="${H * 0.46}" font-family="Kanit" font-size="76" fill="#ffffff" text-anchor="middle" font-weight="600" opacity="${f(clamp(p * 6))}">${esc(shot.text)}</text>`;
    return wrap(scene, t, { hideSub: true });
  }

  const brother = EP.cast.brother, sister = EP.cast.sister;

  const FLASHES = [6.2, 15.1, 27.4, 41.0];

  if (kind === 'insert') {
    scene += insert(t, shot.which || 'debris');
    scene += `<rect width="${W}" height="${H}" fill="url(#vign)" opacity="0.5"/>`;
    scene += foreground(t, 1.0);
  } else if (kind === 'wide' || kind === 'tool' || kind === 'split') {
    scene += city(t) + water(t, zoom) + neon(t) + haze(t);
    const who = shot.who;
    if (kind === 'split' || who === 'both') {
      // wider shot: brother at the shelter on the right, sister lit in a doorway on the left
      scene += `<g opacity="0.95">${figure({ x: W * 0.3, y: H * 0.755, h: 470, pal: sister, pose: 'call', flip: false, t })}</g>`;
      scene += figure({ x: W * 0.66, y: H * 0.79, h: 560, pal: brother, pose: 'reach', flip: true, t });
    } else {
      scene += figure({ x: W * 0.5, y: H * 0.83, h: 700, pal: brother, pose: kind === 'tool' ? 'reach' : 'call', flip: false, t });
    }
    scene += rain(t, true) + spray(t);
    if (kind === 'tool') {
      // the two boxes of the choice, floating in the rain
      scene += `<g opacity="${f(clamp((p - 0.15) * 5))}">${card(EP.products.A, 'A', H * 0.36)}${card(EP.products.B, 'B', H * 0.36)}</g>`;
    }
    if (kind === 'split') scene += `<rect width="${W}" height="${H}" fill="#000" opacity="0.25"/>`;
  } else if (kind === 'face') {
    // close-up: the street stays behind, out of focus, so the silhouette reads against it
    scene += `<rect width="${W}" height="${H}" fill="#050a10"/>`;
    scene += city(t) + water(t, zoom) + neon(t) + haze(t, 1.5);
    scene += `${glow(W * 0.2, H * 0.3, 420, 340, "glowM", 0.8)}` +
      `${glow(W * 0.85, H * 0.22, 400, 320, "glowC", 0.75)}`;
    scene += rain(t, true);
    const pal = shot.who === 'sister' ? sister : brother;
    scene += figure({ x: W * 0.52, y: H * 1.0, h: 1150, pal, pose: 'call', flip: shot.who === 'brother', t });
    scene += `<rect width="${W}" height="${H}" fill="url(#vign)"/>`;
  } else if (kind === 'detail') {
    scene += `<rect width="${W}" height="${H}" fill="#03070c"/>` + city(t) + water(t, zoom);
    scene += rain(t, true);
    // phone in hand, screen 3%
    scene += `<g transform="rotate(-8 ${W / 2} ${H * 0.5})">
      <rect x="${W * 0.24}" y="${H * 0.3}" width="${W * 0.52}" height="${H * 0.44}" rx="46" fill="#0a1016" stroke="#31414f" stroke-width="6"/>
      <rect x="${W * 0.28}" y="${H * 0.318}" width="${W * 0.44}" height="${H * 0.404}" rx="34" fill="#e9f6ff" opacity="0.06"/>
      <text x="${W / 2}" y="${H * 0.55}" font-family="Kanit" font-size="150" fill="#ff6b6b" text-anchor="middle">3%</text>
      <rect x="${W * 0.34}" y="${H * 0.6}" width="${W * 0.32}" height="18" rx="9" fill="#22303c"/>
      <rect x="${W * 0.34}" y="${H * 0.6}" width="${W * 0.32 * 0.03}" height="18" rx="9" fill="#ff6b6b"/>
      <text x="${W / 2}" y="${H * 0.66}" font-family="Kanit" font-size="34" fill="#9fb6c8" text-anchor="middle">โทรศัพท์ใกล้ดับ</text>
    </g>`;
  } else if (kind === 'use') {
    const pr = EP.products[shot.which];
    const accent = shot.which === 'A' ? '#39d0ff' : '#ff4d6d';
    scene += `<rect width="${W}" height="${H}" fill="#060b12"/>` + city(t) + water(t, zoom) + haze(t, 1.2) +
      `<rect width="${W}" height="${H}" fill="#000" opacity="0.6"/>`;
    const k = clamp((t - shot.t) / 0.8);
    scene += `<g opacity="${f(k)}" transform="translate(0 ${f((1 - k) * 40)})">
      <rect x="${W * 0.08}" y="${H * 0.2}" width="${W * 0.84}" height="${H * 0.34}" rx="26" fill="#0d1721" stroke="${accent}" stroke-width="3"/>
      <text x="${W / 2}" y="${H * 0.245}" font-family="Kanit" font-size="34" fill="${accent}" text-anchor="middle">${shot.which} · ${esc(pr.name)}</text>
      ${productGlyph(pr.kind, W / 2, H * 0.35, W * 0.62, 240)}
      <text x="${W / 2}" y="${H * 0.49}" font-family="Kanit" font-size="28" fill="#93a9ba" text-anchor="middle">${esc(pr.tag)} · ${esc(pr.price)}</text>
      <path d="M ${W * 0.18} ${H * 0.62} q ${W * 0.3} ${-H * 0.06} ${W * 0.64} ${H * 0.02}" fill="none" stroke="${accent}" stroke-width="3" stroke-dasharray="12 12" opacity="0.75"/>
      <circle cx="${W * 0.18}" cy="${H * 0.62}" r="10" fill="${accent}"/>
    </g>`;
  } else if (kind === 'cards') {
    scene += `<rect width="${W}" height="${H}" fill="#05090f"/>` + city(t) + water(t, zoom) + haze(t, 0.8) + `<rect width="${W}" height="${H}" fill="#000" opacity="0.5"/>`;
    const pop = easeOut(clamp(p * 3));
    scene += `<g opacity="${f(pop)}" transform="translate(0 ${f((1 - pop) * 60)})">
      <text x="${W / 2}" y="${H * 0.2}" font-family="Kanit" font-size="64" fill="#ffffff" text-anchor="middle" font-weight="600">ถ้าเลือกได้ 1 อย่าง</text>
      ${card(EP.products.A, 'A', H * 0.34)}${card(EP.products.B, 'B', H * 0.34)}
      <text x="${W / 2}" y="${H * 0.71}" font-family="Kanit" font-size="52" fill="#ffd166" text-anchor="middle">คอมเมนต์ A หรือ B</text>
    </g>`;
  } else if (kind === 'endcard') {
    scene += `<rect width="${W}" height="${H}" fill="#04070c"/>` + city(t) + water(t, zoom) + haze(t, 0.7) + `<rect width="${W}" height="${H}" fill="#000" opacity="0.7"/>`;
    scene += `<g opacity="${f(clamp(p * 4))}">
      <text x="${W / 2}" y="${H * 0.36}" font-family="Kanit" font-size="44" fill="#9fb6c8" text-anchor="middle">${esc(EP.series)} · EP.1</text>
      <text x="${W / 2}" y="${H * 0.44}" font-family="Kanit" font-size="88" fill="#ffffff" text-anchor="middle" font-weight="600">A หรือ B?</text>
      <text x="${W / 2}" y="${H * 0.52}" font-family="Kanit" font-size="46" fill="#ffd166" text-anchor="middle">คอมเมนต์แล้วเจอกันตอนหน้า</text>
      <text x="${W / 2}" y="${H * 0.66}" font-family="Kanit" font-size="34" fill="#7f93a4" text-anchor="middle">ภาพจำลอง สร้างด้วยโค้ดทั้งหมด</text>
      <text x="${W / 2}" y="${H * 0.72}" font-family="Kanit" font-size="30" fill="#5e7183" text-anchor="middle">สินค้าคัดจาก dealded.com</text>
      <text x="${W / 2}" y="${H * 0.77}" font-family="Kanit" font-size="26" fill="#4b5c6b" text-anchor="middle">วาดและทำเสียงจากโค้ดทั้งหมด</text>
    </g>`;
  }

  let out = cam(scene);
  out += lightning(t, FLASHES);
  // quick fade-in after a cut so hard cuts do not strobe
  if (recent < 1) out += `<rect width="${W}" height="${H}" fill="#000" opacity="${f((1 - recent) * 0.5)}"/>`;
  out += rain(t, false);
  if (kind !== 'insert') out += foreground(t, kind === 'wide' || kind === 'split' ? 1.25 : 0.9);
  out += `<rect width="${W}" height="${H}" fill="url(#vign)" opacity="0.62"/>`;
  // series chip, top-left
  out += `<g opacity="0.55"><rect x="34" y="60" width="250" height="52" rx="26" fill="#000" opacity="0.5"/>
    <text x="159" y="96" font-family="Kanit" font-size="26" fill="#cfe3f3" text-anchor="middle">EP.1 · ภาพจำลอง</text></g>`;
  if (!shot.hideSub) out += subtitle(shot.text);
  return wrap(out, t, {});
}

function wrap(inner, t, { hideSub }) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${defs()}${inner}</svg>`;
}

// ---------------------------------------------------------------- resvg + output
const resvgOpts = {
  font: { fontFiles: FONTS, loadSystemFonts: false, defaultFontFamily: 'Kanit' },
  fitTo: { mode: 'width', value: Math.round(W * args.scale) },
};
function png(t) {
  return new Resvg(frame(t), resvgOpts).render().asPng();
}

fs.mkdirSync(OUT, { recursive: true });

if (args.events) {
  const cues = [];
  for (const s of SHOTS) {
    if (s.kind !== 'black') cues.push({ t: s.t, k: 'whoosh' });
    if (s.kind === 'black') cues.push({ t: s.t, k: 'sting' });
    if (s.kind === 'cards') cues.push({ t: s.t, k: 'riser' }, { t: s.t + 0.55, k: 'impact' });
    if (s.kind === 'detail') cues.push({ t: s.t, k: 'battery' });
    if (s.kind === 'endcard') cues.push({ t: s.t, k: 'shimmer' });
  }
  cues.push({ t: 6.8, k: 'thunder' }, { t: 15.7, k: 'thunder' }, { t: 28.0, k: 'thunder' }, { t: 41.6, k: 'thunder' });
  fs.writeFileSync(path.join(OUT, 'events.json'), JSON.stringify({ duration: DUR, cues }, null, 1));
  console.log('events ->', path.join(OUT, 'events.json'), cues.length);
} else if (args.stills) {
  for (const t of args.stills) {
    const p = path.join(OUT, `still_${t}.png`);
    fs.writeFileSync(p, png(t));
    console.log('still', t, '->', p);
  }
} else {
  const dur = (args.to || DUR) - args.from;
  const frames = Math.round(dur * FPS);
  const outFile = args.out || path.join(OUT, 'video.mp4');
  const ffArgs = ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-'];
  if (args.audio) ffArgs.push('-i', args.audio);
  ffArgs.push('-c:v', 'libx264', '-crf', String(args.crf), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart');
  if (args.audio) ffArgs.push('-c:a', 'aac', '-b:a', '160k', '-shortest');
  ffArgs.push(outFile);
  const ff = spawn(process.env.FFMPEG || 'ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
  let i = 0;
  const started = Date.now();
  for (i = 0; i < frames; i++) {
    const buf = png(args.from + i / FPS);
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 60 === 0) process.stdout.write(`\r${i}/${frames} frames  ${((Date.now() - started) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  console.log(`\ndone ${frames} frames -> ${outFile}  ${((Date.now() - started) / 1000).toFixed(1)}s`);
}
