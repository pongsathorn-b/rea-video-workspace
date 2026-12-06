// DJ Gor Gai (ดีเจ ก.ไก่): the channel's resident DJ, a voxel rooster. Shared by every film:
//   import { makeGorGai, poseGorGai, makeDecks, animateDecks, GORGAI } from '../../characters/gorgai.js';
// Everything is boxes + canvas textures, made by code. pose/animate functions are pure functions of t.
// Character bible: codefilm/characters/README.md
import * as THREE from 'three';

export const GORGAI = {
  name: 'DJ Gor Gai', th: 'ดีเจ ก.ไก่',
  palette: {
    feather: '#fdfaf3', featherShade: '#efe8d8', comb: '#e8423a', beak: '#ffb52e', jacket: '#ff4fa3', stripe: '#ffffff',
    phones: '#20c4b4', gold: '#ffd23f', tail1: '#1fb5a3', tail2: '#2c3c94', tail3: '#1b1726', shades: '#ffcf4a',
  },
};
const P = GORGAI.palette;
const lerp = (a, b, k) => a + (b - a) * k;

const MATS = new Map();
const mat = (c) => { if (!MATS.has(c)) MATS.set(c, new THREE.MeshLambertMaterial({ color: c })); return MATS.get(c); };
function box(parent, w, h, d, m, x = 0, y = 0, z = 0, shadow = true) {
  const me = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), typeof m === 'string' ? mat(m) : m);
  me.position.set(x, y, z); me.castShadow = shadow; me.receiveShadow = true; parent.add(me); return me;
}
const grp = (parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
  return t;
}
// the ก pendant / logo: a gold plate with ก cut out in dark (Kanit must be loaded by the page)
export function gorTex(size = 64, bg = P.gold, fg = '#3a2410') {
  return canvasTex(size, size, (g, w, h) => {
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    g.fillStyle = fg; g.font = `600 ${Math.round(h * 0.86)}px Kanit`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('ก', w / 2, h * 0.47);
  });
}
const jacketTex = () => canvasTex(32, 32, (g, w, h) => {            // pink track jacket, faint pixel texture
  g.fillStyle = P.jacket; g.fillRect(0, 0, w, h); g.fillStyle = '#f0469a';
  for (let y = 0; y < h; y += 4) g.fillRect(0, y, w, 1);
});

// ------------------------------------------------------------------ the rooster
export function makeGorGai(parent, { scale = 1 } = {}) {
  const R = {};
  const root = grp(parent); root.scale.setScalar(scale); R.root = root;
  const legH = 0.5;
  // legs + three-toed feet
  R.legL = grp(root, -0.2, legH, 0); R.legR = grp(root, 0.2, legH, 0);
  for (const L of [R.legL, R.legR]) {
    box(L, 0.1, legH, 0.1, P.beak, 0, -legH / 2, 0);
    for (const a of [-0.45, 0, 0.45]) { const toe = box(L, 0.07, 0.05, 0.24, P.beak, Math.sin(a) * 0.1, -legH + 0.025, 0.1); toe.rotation.y = a; }
    box(L, 0.06, 0.05, 0.12, P.beak, 0, -legH + 0.025, -0.08);
  }
  R.hips = grp(root, 0, legH, 0);
  R.body = grp(R.hips, 0, 0, 0);                                // scaled for the "feathers puff up" gag
  box(R.body, 0.98, 0.42, 0.86, P.featherShade, 0, 0.21, 0);    // belly
  const jm = new THREE.MeshLambertMaterial({ map: jacketTex() });
  box(R.body, 1.0, 0.62, 0.86, jm, 0, 0.62, -0.02);             // track jacket (open at the front)
  box(R.body, 0.4, 0.62, 0.05, P.feather, 0, 0.62, 0.42, false); // chest feathers showing through the open zip
  for (const sx of [-0.22, 0.22]) box(R.body, 0.035, 0.62, 0.05, P.stripe, sx, 0.62, 0.43, false); // zip edges
  box(R.body, 1.02, 0.12, 0.88, P.jacket, 0, 0.36, -0.02);      // waistband
  box(R.body, 0.78, 0.36, 0.16, P.feather, 0, 0.18, 0.47);       // round chicken breast under the jacket
  box(R.body, 0.7, 0.14, 0.6, P.jacket, 0, 0.96, -0.02);        // collar
  // gold chain + ก pendant
  for (const [x, y, rz] of [[-0.14, 0.86, -0.75], [0.14, 0.86, 0.75], [-0.06, 0.74, -0.25], [0.06, 0.74, 0.25]]) {
    const c = box(R.body, 0.05, 0.16, 0.03, P.gold, x, y, 0.455, false); c.rotation.z = rz;
  }
  R.pendant = grp(R.body, 0, 0.6, 0.47);
  box(R.pendant, 0.2, 0.2, 0.04, new THREE.MeshLambertMaterial({ map: gorTex() }), 0, 0, 0, false);
  // tail: three sweeping feathers (the silhouette from behind)
  R.tail = grp(R.body, 0, 0.62, -0.42);
  [[P.tail1, 0.95, -0.2, 0.0, 0], [P.tail2, 0.85, -0.45, 0.2, -0.3], [P.tail3, 0.8, -0.45, -0.2, 0.3], [P.tail2, 0.6, -0.8, 0.08, -0.1]].forEach(([c, len, rx, x, rz]) => {
    const f = grp(R.tail, x, 0, 0); f.rotation.set(rx, 0, rz); box(f, 0.16, len, 0.08, c, 0, len / 2, 0);
  });
  // wings = arms: pink sleeve with a white stripe, cream feather "fingers" at the tip
  R.wingL = grp(R.body, -0.56, 0.86, 0); R.wingR = grp(R.body, 0.56, 0.86, 0);
  for (const [W, s] of [[R.wingL, -1], [R.wingR, 1]]) {
    box(W, 0.22, 0.5, 0.3, jm, 0, -0.25, 0);
    box(W, 0.03, 0.5, 0.3, P.stripe, s * 0.115, -0.25, 0, false);
    const tip = grp(W, 0, -0.52, 0); W.userData.tip = tip;
    for (let i = 0; i < 3; i++) box(tip, 0.18, 0.2 + i * 0.03, 0.08, i === 1 ? P.feather : P.featherShade, 0, -0.1 - i * 0.015, (i - 1) * 0.085);
  }
  R.tipL = R.wingL.userData.tip; R.tipR = R.wingR.userData.tip;
  // head
  R.neck = grp(R.body, 0, 0.98, 0.04);
  R.head = grp(R.neck, 0, 0, 0);
  const hs = 0.62;
  box(R.head, hs, 0.6, 0.6, P.feather, 0, 0.32, 0);
  R.comb = grp(R.head, 0, 0.62, 0);                              // the red mohawk comb: the logo silhouette
  [[0.22, 0.2, 0.16], [0.32, 0.03, 0.2], [0.26, -0.15, 0.16], [0.16, -0.29, 0.12]].forEach(([h, z, w]) => box(R.comb, 0.14, h, w, P.comb, 0, h / 2, z));
  // beak: the lower half is the jaw (it opens to talk)
  box(R.head, 0.24, 0.1, 0.22, P.beak, 0, 0.3, 0.38);
  R.jaw = grp(R.head, 0, 0.25, 0.28);
  box(R.jaw, 0.2, 0.07, 0.18, '#f29a1c', 0, -0.035, 0.1);
  R.wattle = box(R.jaw, 0.1, 0.16, 0.06, P.comb, 0, -0.12, 0.06);
  // eyes + brows (for the faces) and gold shades parked on the forehead
  R.eyes = []; R.brows = [];
  for (const sx of [-0.16, 0.16]) {
    const e = grp(R.head, sx, 0.44, 0.305);
    box(e, 0.13, 0.13, 0.02, '#ffffff', 0, 0, 0, false);
    const pupil = box(e, 0.065, 0.08, 0.02, '#1d1726', 0, -0.01, 0.012, false); e.userData.pupil = pupil;
    R.eyes.push(e);
    const b = box(R.head, 0.16, 0.035, 0.02, '#3a2a22', sx, 0.55, 0.31, false); R.brows.push(b);
  }
  R.shades = grp(R.head, 0, 0.62, 0.31);                         // parked on the forehead; poseGorGai slides them down to wear them
  box(R.shades, 0.6, 0.04, 0.03, '#3a2a22', 0, 0.04, 0.0, false);
  for (const sx of [-0.15, 0.15]) box(R.shades, 0.23, 0.13, 0.03, P.shades, sx, -0.02, 0.01, false);
  // headphones over the comb, cups on the sides
  for (const sx of [-1, 1]) {
    box(R.head, 0.08, 0.26, 0.26, P.phones, sx * 0.35, 0.36, 0);
    box(R.head, 0.03, 0.18, 0.18, P.jacket, sx * 0.4, 0.36, 0, false);
    box(R.head, 0.06, 0.3, 0.07, P.phones, sx * 0.33, 0.6, -0.2);
  }
  box(R.head, 0.5, 0.06, 0.07, P.phones, 0, 0.77, -0.2);          // band sits behind the comb
  return R;
}

// ------------------------------------------------------------------ poses
// o: { beat (beats since the song's first downbeat), groove 0..1.5, mouth 0..1, pose, face, shades 0..1, look [x,y] }
// poses: idle | scratch | point | hype | shrug | fail      faces: happy | smug | shock | fail | laugh
export function poseGorGai(R, o) {
  const bt = o.beat ?? 0, ph = bt - Math.floor(bt), g = o.groove ?? 1;
  const bounce = Math.pow(Math.sin(Math.PI * ph), 2);
  // reset
  R.hips.position.y = 0.5 - 0.05 * g * bounce; R.hips.rotation.set(0, 0, 0.04 * g * Math.sin(Math.PI * bt));
  R.body.scale.set(1, 1, 1); R.body.position.set(0, 0, 0);
  R.legL.rotation.set(0.08 * g * bounce, 0, 0); R.legR.rotation.set(-0.08 * g * bounce, 0, 0);
  R.tail.rotation.set(0.12 * g * bounce, 0.1 * Math.sin(Math.PI * bt), 0);
  // the chicken head-bob: the head thrusts forward on every beat (signature move)
  R.head.position.set(0, -0.03 * g * bounce, 0.09 * g * Math.pow(Math.max(0, Math.cos(Math.PI * ph)), 6) - 0.02);
  R.head.rotation.set(0.1 * g * bounce - 0.03, 0, 0.05 * g * Math.sin(Math.PI * bt / 2));
  R.comb.rotation.set(-0.15 * g * bounce, 0, 0);
  const swing = 0.15 * g * bounce;
  R.wingL.rotation.set(-0.12 - swing, 0, -0.18); R.wingR.rotation.set(-0.12 - swing, 0, 0.18);
  R.tipL.rotation.set(0, 0, 0); R.tipR.rotation.set(0, 0, 0);
  R.jaw.rotation.x = 0.55 * (o.mouth ?? 0);
  const sh = o.shades ?? 0; R.shades.position.set(0, lerp(0.64, 0.45, sh), lerp(0.31, 0.325, sh)); R.shades.rotation.x = lerp(-0.35, 0, sh);
  R.eyes.forEach((e) => (e.visible = sh < 0.5));
  const pose = o.pose ?? 'idle';
  if (pose === 'scratch') {         // right wing on the record (back and forth on 16ths), left wing holds a headphone cup
    const s = Math.sin(Math.PI * 2 * bt * 2);
    R.wingR.rotation.set(-1.1 - 0.12 * s, 0.25 * s, 0.35); R.tipR.rotation.set(-0.5, 0, 0);
    R.wingL.rotation.set(-0.2, 0, -2.55); R.tipL.rotation.set(0.6, 0, 0);
    R.head.rotation.z += 0.18; R.head.rotation.x += 0.12;
  } else if (pose === 'point') {    // "your turn": right wing straight at the camera, tip fanned
    R.wingR.rotation.set(-1.55 - 0.08 * bounce, 0.25, 0.05); R.tipR.rotation.set(-0.15, 0, 0);
    R.wingL.rotation.set(-0.2, 0, -0.55); R.head.rotation.x -= 0.08;
  } else if (pose === 'hype') {     // both wings up, swapping height on each beat
    const up = Math.floor(bt) % 2;
    R.wingL.rotation.set(-0.2, 0, -2.6 - 0.3 * (up ? bounce : 0)); R.wingR.rotation.set(-0.2, 0, 2.6 + 0.3 * (up ? 0 : bounce));
  } else if (pose === 'shrug') {    // "Thai is easy, innit?"
    R.wingL.rotation.set(-0.3, 0, -1.15); R.wingR.rotation.set(-0.3, 0, 1.15);
    R.tipL.rotation.set(0, 0, -0.6); R.tipR.rotation.set(0, 0, 0.6); R.head.rotation.z = 0.18;
  } else if (pose === 'fail') {     // tongue-tied: feathers puff up, wings droop, comb flops
    const k = o.failK ?? 1;
    R.body.scale.set(1 + 0.12 * k, 1 + 0.08 * k, 1 + 0.12 * k);
    R.wingL.rotation.set(0.15, 0, -0.55 * k); R.wingR.rotation.set(0.15, 0, 0.55 * k);
    R.comb.rotation.set(0, 0, -0.5 * k); R.head.rotation.set(0.2, 0, -0.12);
  }
  // faces
  const face = o.face ?? 'happy';
  const lk = o.look ?? [0, 0];
  R.eyes.forEach((e, i) => {
    e.scale.set(1, 1, 1); e.rotation.set(0, 0, 0); e.userData.pupil.position.set(0.02 * lk[0], -0.01 + 0.02 * lk[1], 0.012); e.userData.pupil.scale.set(1, 1, 1);
    const s = i ? 1 : -1;
    R.brows[i].position.y = 0.55; R.brows[i].rotation.z = 0;
    if (face === 'smug') { e.scale.y = 0.55; R.brows[i].rotation.z = s * 0.12; R.brows[i].position.y = 0.52; }
    if (face === 'shock') { e.scale.set(1.25, 1.35, 1); e.userData.pupil.scale.set(0.7, 0.7, 1); R.brows[i].position.y = 0.6; }
    if (face === 'fail') { e.scale.y = 0.25; e.rotation.z = s * 0.35; R.brows[i].rotation.z = -s * 0.3; }
    if (face === 'laugh') { e.scale.y = 0.2; R.brows[i].position.y = 0.58; }
    if (face === 'happy') { const blink = ((bt * 0.37 + 0.2) % 3.3) < 0.08; if (blink) e.scale.y = 0.15; }
  });
  if (face === 'shock') R.comb.rotation.x -= 0.25;
  if (face === 'laugh') R.jaw.rotation.x = Math.max(R.jaw.rotation.x, 0.35 + 0.2 * Math.abs(Math.sin(Math.PI * bt * 4)));
}

// ------------------------------------------------------------------ the decks: his booth, in every clip
export function makeDecks(parent) {
  const D = {}; const root = grp(parent); D.root = root;
  const led = canvasTex(256, 64, (g, w, h) => {                  // front panel: pixel LED "ก.ไก่ ON THE DECKS"
    g.fillStyle = '#15101f'; g.fillRect(0, 0, w, h);
    g.fillStyle = P.gold; g.fillRect(8, 8, 48, 48); g.fillStyle = '#3a2410'; g.font = '600 46px Kanit'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('ก', 32, 30);
    g.textAlign = 'left'; g.fillStyle = P.jacket; g.font = '600 26px Kanit'; g.fillText('GOR GAI', 68, 22);
    g.fillStyle = P.phones; g.font = '500 17px Kanit'; g.fillText('ON THE DECKS', 70, 46);
    g.fillStyle = 'rgba(0,0,0,.35)'; for (let y = 0; y < h; y += 3) g.fillRect(0, y, w, 1);
  });
  box(root, 2.1, 0.92, 0.8, '#211a2e', 0, 0.46, 0);
  const front = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 0.48), new THREE.MeshBasicMaterial({ map: led }));
  front.position.set(0, 0.55, 0.405); root.add(front); D.front = front;
  box(root, 2.16, 0.06, 0.86, '#3b3150', 0, 0.95, 0);
  D.platters = [];
  const vinylTop = canvasTex(64, 64, (g, w, h) => {
    g.fillStyle = '#121016'; g.fillRect(0, 0, w, h); g.strokeStyle = '#2a2632';
    for (let r = 10; r < 32; r += 4) { g.beginPath(); g.arc(32, 32, r, 0, 7); g.stroke(); }
    g.fillStyle = P.jacket; g.beginPath(); g.arc(32, 32, 9, 0, 7); g.fill();
    g.fillStyle = '#fff'; g.fillRect(31, 24, 2, 5);
  });
  for (const x of [-0.62, 0.62]) {
    box(root, 0.7, 0.06, 0.62, '#4a4060', x, 1.0, 0);
    const v = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.03, 24), [mat('#121016'), new THREE.MeshLambertMaterial({ map: vinylTop }), mat('#121016')]);
    v.position.set(x, 1.045, 0); v.castShadow = true; root.add(v); D.platters.push(v);
    const arm = box(root, 0.03, 0.03, 0.34, '#cfd3d8', x + 0.27, 1.07, -0.05); arm.rotation.y = 0.35;
  }
  box(root, 0.36, 0.08, 0.5, '#2e2640', 0, 1.0, 0);               // mixer
  D.faders = [];
  for (let i = 0; i < 3; i++) { box(root, 0.02, 0.01, 0.2, '#15101f', -0.1 + i * 0.1, 1.045, 0.05, false); D.faders.push(box(root, 0.05, 0.03, 0.04, i === 1 ? P.jacket : P.phones, -0.1 + i * 0.1, 1.055, 0.05, false)); }
  // jasmine garland (พวงมาลัย) hanging off the front corner, like on a Bangkok taxi mirror
  for (let i = 0; i < 14; i++) {
    const a = (i / 13) * Math.PI;
    box(root, 0.06, 0.06, 0.06, i % 4 === 3 ? '#ff5d8f' : '#fbf7ea', 0.72 + Math.cos(a) * 0.22, 0.86 - Math.sin(a) * 0.3, 0.43, false);
  }
  box(root, 0.09, 0.1, 0.08, '#e8423a', 0.72, 0.46, 0.43, false); box(root, 0.04, 0.16, 0.04, '#ffd23f', 0.72, 0.34, 0.43, false);
  return D;
}
export function animateDecks(D, t, beat = 0, level = 1) {
  D.platters.forEach((p, i) => (p.rotation.y = -t * 3.6 * (i ? 1 : 1.03)));
  const ph = beat - Math.floor(beat);
  D.front.material.color.setScalar(0.75 + 0.25 * level * Math.exp(-5 * ph));   // LED panel pulses on the beat
  D.faders.forEach((f, i) => (f.position.z = 0.05 + 0.07 * Math.sin(beat * Math.PI / 2 + i)));
}
