// The block world: terrain heightmap, trees, clouds and the castle blueprint, with the time every castle block is placed.
// Pure data (no three.js): every block is an integer cell (x, y, z) that fills [x, x+1] x [y, y+1] x [z, z+1].
// x = east, y = up, z = south (the lake is south and west of the castle; most shots look north across it).

export const G = 20;          // castle floor level (top of the cliff plateau)
export const EXT = 140;       // terrain covers [-EXT, EXT) in x and z
export const BOTTOM = -9;     // lowest terrain block

// ---------------------------------------------------------------- materials (atlas tile index, glow at night)
export const MAT = {
  grassTop: 0, grassSide: 1, dirt: 2, rock: 3, sand: 4, stone: 5, darkStone: 6, slate: 7, window: 8,
  plank: 9, log: 10, leaves: 11, red: 12, green: 13, blue: 14, yellow: 15, lantern: 16, path: 17, clock: 18, gravel: 19,
};
export const TILES = 20;
export const GLOWS = new Set([MAT.window, MAT.lantern, MAT.clock]);

// ---------------------------------------------------------------- deterministic noise
function hash(x, z, s = 0) {
  let h = (x * 374761393 + z * 668265263 + s * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
export const hash3 = (x, y, z) => hash(x * 31 + y * 7919, z, 17);
function vnoise(x, z, s) {
  const xi = Math.floor(x), zi = Math.floor(z), fx = x - xi, fz = z - zi;
  const u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz);
  const a = hash(xi, zi, s), b = hash(xi + 1, zi, s), c = hash(xi, zi + 1, s), d = hash(xi + 1, zi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export function fbm(x, z, s = 1) { return 0.55 * vnoise(x, z, s) + 0.3 * vnoise(x * 2.1, z * 2.1, s + 1) + 0.15 * vnoise(x * 4.3, z * 4.3, s + 2); }

// ---------------------------------------------------------------- terrain
// A cliff plateau (the castle) standing in a lake, mainland forest to the north and east, low hills on the far shore.
const plateauV = (x, z) => Math.pow(Math.abs(x + 8) / 50, 2.6) + Math.pow(Math.abs(z + 5) / 34, 2.6) - 0.22 * (fbm(x * 0.07, z * 0.07, 4) - 0.5);
export function isPlateau(x, z) { return plateauV(x, z) < 1.1; }
const bridgeRock = (x, z) => x >= 55 && x <= 74 && Math.abs(z) <= 9 + 3 * fbm(x * 0.2, 3, 9);

function baseHeight(x, z) {
  let h = Math.round(-7 + 2.5 * fbm(x * 0.05, z * 0.05, 2));                     // lake bottom
  const r = Math.hypot(x, z);
  if (r > 112) h = Math.max(h, Math.round(Math.min(15, -5 + (r - 112) * 0.7 + 7 * fbm(x * 0.04, z * 0.04, 3))));
  const dn = (-44 + 7 * fbm(x * 0.03, 1, 5)) - z, de = x - (56 + 6 * fbm(1, z * 0.03, 6));      // into the mainland
  const dm = Math.max(dn, de);
  if (dm > 0 && z < 70) h = Math.max(h, Math.round(Math.min(G - 3 + 9 * (fbm(x * 0.035, z * 0.035, 7) - 0.4), 1 + dm * 0.9)));
  if (bridgeRock(x, z)) h = Math.max(h, G);
  const pv = plateauV(x, z);
  if (pv < 0.92) h = Math.max(h, G);
  else if (pv < 1.2) h = Math.max(h, Math.round(G - (pv - 0.92) / 0.26 * (G + 8) + 8 * (fbm(x * 0.17, z * 0.17, 8) - 0.5)));   // rugged stepped cliff
  return h;
}

// ---------------------------------------------------------------- blueprint helpers
const blocks = new Map();       // "x,y,z" -> { x, y, z, m, stage }
const key = (x, y, z) => x + ',' + y + ',' + z;
function set(x, y, z, m, stage) { blocks.set(key(x, y, z), { x, y, z, m, stage }); }
function del(x, y, z) { blocks.delete(key(x, y, z)); }
export function blockAt(x, y, z) { return blocks.get(key(x, y, z)); }

function box(x0, x1, y0, y1, z0, z1, m, st) { for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) set(x, y, z, m, st); }
// a hollow rectangular building: floor, walls (dark base course), windows from a predicate, crenels optional
function hall(x0, x1, z0, z1, y0, y1, st, win = () => false, crenel = false) {
  box(x0, x1, y0, y0, z0, z1, MAT.darkStone, st);
  for (let y = y0 + 1; y <= y1; y++) for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
    const edgeX = x === x0 || x === x1, edgeZ = z === z0 || z === z1;
    if (!edgeX && !edgeZ) continue;
    const corner = edgeX && edgeZ;
    let m = y <= y0 + 1 ? MAT.darkStone : MAT.stone;
    if (!corner && y > y0 + 1 && win(x, y, z, edgeX)) m = MAT.window;
    set(x, y, z, m, st);
  }
  if (crenel) for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++)
    if ((x === x0 || x === x1 || z === z0 || z === z1) && (x + z) % 2 === 0) set(x, y1 + 1, z, MAT.stone, st);
}
const cells = (cx, cz, r, inner) => {      // cells of a disc (inner >= 0: only the ring r-inner < d <= r)
  const out = [];
  for (let x = Math.floor(cx - r - 1); x <= Math.ceil(cx + r + 1); x++) for (let z = Math.floor(cz - r - 1); z <= Math.ceil(cz + r + 1); z++) {
    const d = Math.hypot(x + 0.5 - cx, z + 0.5 - cz);
    if (d <= r && (inner < 0 || d > r - inner)) out.push([x, z, Math.atan2(z + 0.5 - cz, x + 0.5 - cx)]);
  }
  return out;
};
// a round tower: floor, ring wall with slit windows every `wEvery` blocks up, a cornice ring, then a stepped cone + flag
function tower(cx, cz, r, y0, y1, { roofH = Math.round(r * 2.6), flag = null, wEvery = 6, stage = 'tower', cornice = true } = {}) {
  for (const [x, z] of cells(cx, cz, r, -1)) set(x, y0, z, MAT.darkStone, stage);
  for (let y = y0 + 1; y <= y1; y++) for (const [x, z, a] of cells(cx, cz, r, 1.35)) {
    let m = y <= y0 + 2 ? MAT.darkStone : MAT.stone;
    const ring = (y - y0) % wEvery;
    if (y > y0 + 3 && y < y1 - 1 && (ring === 3 || ring === 4) && Math.abs(Math.sin(a * 2 + 0.4)) > 0.86) m = MAT.window;
    set(x, y, z, m, stage);
  }
  if (cornice) for (const [x, z] of cells(cx, cz, r + 1, 1.3)) set(x, y1, z, MAT.darkStone, stage);
  cone(cx, cz, r + (cornice ? 0.9 : 0.4), y1 + 1, roofH, flag);
}
function cone(cx, cz, r, y0, h, flag) {
  for (let k = 0; k < h; k++) {
    const rk = Math.max(0.6, r * (1 - k / h));
    for (const [x, z] of cells(cx, cz, rk, 1.45)) set(x, y0 + k, z, MAT.slate, 'roof');
  }
  const tx = Math.floor(cx), tz = Math.floor(cz);
  for (let k = 0; k < 3; k++) set(tx, y0 + h + k, tz, MAT.darkStone, 'roof');
  if (flag !== null) for (let k = 0; k < 2; k++) for (let j = 1; j <= 3; j++) set(tx + j, y0 + h + 1 + k, tz, flag, 'detail');
}
// a pitched roof over [x0, x1] x [z0, z1], ridge along `axis`, gable ends filled with stone
function gable(x0, x1, z0, z1, y0, axis = 'x') {
  const [a0, a1, b0, b1] = axis === 'x' ? [x0, x1, z0, z1] : [z0, z1, x0, x1];
  for (let k = 0; b0 + k <= b1 - k; k++) for (let a = a0; a <= a1; a++) for (let b = b0 + k; b <= b1 - k; b++) {
    const edge = b === b0 + k || b === b1 - k, end = a === a0 || a === a1;
    if (!edge && !end) continue;
    const m = end && !edge ? MAT.stone : MAT.slate;
    if (axis === 'x') set(a, y0 + k, b, m, 'roof'); else set(b, y0 + k, a, m, 'roof');
  }
}

// ---------------------------------------------------------------- the castle
// The great hall: long, tall windows, buttresses, a steep roof
hall(-14, 14, -6, 6, G, G + 14, 'body', (x, y, z, ex) => !ex ? (x % 4 === 0 && y >= G + 4 && y <= G + 11) : (Math.abs(z) <= 1 && y >= G + 5 && y <= G + 12));
for (let x = -12; x <= 12; x += 4) for (const z of [-7, 7]) for (let y = G; y <= G + 10; y++) set(x + 2, y, z, MAT.darkStone, 'body');
gable(-15, 15, -7, 7, G + 15, 'x');
// the keep: a big block of rooms east of the hall
hall(15, 29, -12, 10, G, G + 20, 'body', (x, y, z, ex) => (y - G) % 4 >= 2 && ((ex ? z : x) % 3 === 0));
gable(14, 30, -13, 11, G + 21, 'z');
// west courtyard: a U of lower ranges, with a low crenellated wall on the lake side
hall(-46, -36, -24, 4, G, G + 12, 'body', (x, y, z, ex) => !ex && false || (ex && (y - G) % 4 >= 2 && z % 3 === 0));
gable(-47, -35, -25, 5, G + 13, 'z');
hall(-35, -15, -24, -16, G, G + 12, 'body', (x, y, z, ex) => !ex && (y - G) % 4 >= 2 && x % 3 === 0);
gable(-36, -14, -25, -15, G + 13, 'x');
for (let x = -35; x <= -15; x++) for (let z = -15; z <= 4; z++) set(x, G, z, MAT.path, 'body');
hall(-35, -15, 5, 6, G, G + 4, 'body', () => false, true);
// clock tower on the north range
hall(-24, -18, -32, -26, G, G + 30, 'tower', (x, y, z, ex) => y > G + 4 && y < G + 22 && (y - G) % 6 >= 3 && (ex ? z === -29 : x === -21));
for (let y = G + 24; y <= G + 28; y++) for (let x = -23; x <= -19; x++) set(x, y, -25, (y === G + 26 || x === -21) ? MAT.clock : MAT.darkStone, 'detail');
for (let k = 0; k < 7; k++) box(-25 + k, -17 - k, G + 31 + k, G + 31 + k, -33 + k, -25 - k, MAT.slate, 'roof');
for (let k = 0; k < 3; k++) set(-21, G + 38 + k, -29, MAT.darkStone, 'roof');
// towers: the great one, the tall thin observatory, and a ring of smaller ones
tower(22, -19, 5.6, G, G + 38, { flag: MAT.red, roofH: 17 });
tower(-30, 14, 3.6, G, G + 48, { flag: MAT.blue, roofH: 13, cornice: false });
for (const [x, z] of cells(-30, 14, 5.2, 1.4)) { set(x, G + 42, z, MAT.darkStone, 'tower'); if ((x + z) % 2 === 0) set(x, G + 43, z, MAT.darkStone, 'tower'); }
tower(-46, -26, 4.2, G, G + 26, { flag: MAT.green });
tower(-46, 6, 3.6, G, G + 20);
tower(-15, -8, 3.2, G, G + 24);
tower(-15, 8, 3.2, G, G + 22);
tower(31, 12, 3.8, G, G + 28, { flag: MAT.yellow });
tower(6, -14, 3.6, G, G + 30);
tower(31, -13, 3.2, G, G + 25);
// slim corner turrets with tall needle roofs (the storybook skyline)
for (const [x, z, y0, y1] of [[15.5, -11.5, G + 14, G + 26], [15.5, 10.5, G + 14, G + 25], [-13.5, -5.5, G + 10, G + 21], [13.5, 5.5, G + 10, G + 20],
  [-36.5, 4.5, G + 8, G + 17], [-15.5, -23.5, G + 8, G + 19], [-46.5, -11, G + 9, G + 18]])
  tower(x, z, 1.9, y0, y1, { roofH: 8, cornice: false, wEvery: 99 });
for (let k = 0; k < 5; k++) set(0, G + 23 + k, 0, k < 4 ? MAT.darkStone : MAT.lantern, 'roof');     // a little spirelet on the hall ridge
// covered wooden bridge east over the ravine, stone piers
for (let x = 30; x <= 62; x++) for (let z = -2; z <= 2; z++) {
  set(x, G, z, MAT.plank, 'detail');
  if (Math.abs(z) === 2) { set(x, G + 1, z, MAT.plank, 'detail'); if (x % 4 === 0) for (let y = G + 2; y <= G + 4; y++) set(x, y, z, MAT.log, 'detail'); }
}
for (let k = 0; k < 4; k++) for (let x = 30; x <= 62; x++) { set(x, G + 5 + k, -3 + k, MAT.slate, 'detail'); set(x, G + 5 + k, 3 - k, MAT.slate, 'detail'); }
for (const px of [38, 46, 54]) for (let y = baseHeight(px, 0); y < G; y++) for (let z = -2; z <= 2; z++) for (let x = px - 1; x <= px + 1; x++) set(x, y, z, MAT.darkStone, 'detail');
// lanterns along the courtyard wall and the bridge
for (let x = -33; x <= -17; x += 4) set(x, G + 5, 6, MAT.lantern, 'detail');
for (let x = 34; x <= 62; x += 8) for (const z of [-3, 3]) set(x, G + 3, z, MAT.lantern, 'detail');
// a keeper's hut at the forest edge, past the bridge
{
  const hx = 70, hz = 14, hy = baseHeight(hx, hz);
  for (let x = hx - 3; x <= hx + 3; x++) for (let z = hz - 3; z <= hz + 3; z++) for (let y = hy; y <= hy + 3; y++) {
    const e = Math.abs(x - hx) === 3 || Math.abs(z - hz) === 3;
    if (y === hy || e) set(x, y, z, (Math.abs(x - hx) === 3 && Math.abs(z - hz) === 3) ? MAT.log : (y === hy + 2 && e && (x === hx || z === hz) ? MAT.window : MAT.plank), 'detail');
  }
  for (let k = 0; k < 4; k++) for (let x = hx - 4 + k; x <= hx + 4 - k; x++) for (let z = hz - 4 + k; z <= hz + 4 - k; z++)
    if (Math.abs(x - hx) === 4 - k || Math.abs(z - hz) === 4 - k) set(x, hy + 4 + k, z, MAT.slate, 'detail');
  for (let y = hy; y <= hy + 9; y++) set(hx + 2, y, hz - 2, MAT.rock, 'detail');
}
// the hall's long windows get a sill below and the hall's own floor is dark stone (already); clear the spot under the bridge deck in the keep wall
for (let z = -1; z <= 1; z++) for (let y = G + 1; y <= G + 3; y++) del(29, y, z);

// ---------------------------------------------------------------- final terrain: soft grass mounds on the plateau, away from the buildings
const foot = new Set();
for (const b of blocks.values()) if (b.y >= G - 1) for (let dx = -3; dx <= 3; dx++) for (let dz = -3; dz <= 3; dz++) foot.add((b.x + dx) + ',' + (b.z + dz));
export function height(x, z) {
  const h = baseHeight(x, z);
  if (h !== G || plateauV(x, z) >= 0.92 || foot.has(x + ',' + z)) return h;
  return G + Math.max(0, Math.round(4 * (fbm(x * 0.045, z * 0.045, 12) - 0.45)));
}

// ---------------------------------------------------------------- build schedule
// plan (first layer of everything) -> walls -> towers -> roofs -> details; inside a stage, layer by layer with a little jitter.
export const STAGES = [
  { name: 'plan', t0: 1.2, t1: 6.0 },
  { name: 'body', t0: 6.0, t1: 12.4 },
  { name: 'tower', t0: 12.0, t1: 18.4 },
  { name: 'roof', t0: 18.0, t1: 24.4 },
  { name: 'detail', t0: 23.6, t1: 28.6 },
];
export const CASTLE = [...blocks.values()];
for (const b of CASTLE) if (b.y === G && (b.stage === 'body' || b.stage === 'tower')) b.stage = 'plan';
for (const st of STAGES) {
  const list = CASTLE.filter((b) => b.stage === st.name);
  if (st.name === 'plan') list.forEach((b) => (b.k = Math.hypot(b.x + 8, b.z + 4) + 6 * hash3(b.x, b.y, b.z)));     // drawn outward from the middle
  else list.forEach((b) => (b.k = b.y + 1.6 * hash3(b.x, b.y, b.z) + (st.name === 'detail' ? (b.x > 25 ? -2 : 4) : 0)));
  list.sort((a, b) => a.k - b.k);
  list.forEach((b, i) => (b.t = st.t0 + (st.t1 - st.t0) * (i / list.length)));
}

// ---------------------------------------------------------------- trees (static, on the mainland and the far shore)
export const TREES = [];
for (let gx = -EXT + 4; gx < EXT - 4; gx += 6) for (let gz = -EXT + 4; gz < EXT - 4; gz += 6) {
  const x = gx + Math.floor(hash(gx, gz, 21) * 4), z = gz + Math.floor(hash(gx, gz, 22) * 4);
  const h = height(x, z);
  if (h < 3 || isPlateau(x, z) || hash(gx, gz, 23) > 0.72) continue;
  if (Math.abs(z) < 6 && x > 50 && x < 80) continue;                 // keep the bridge landing clear
  if (Math.abs(x - 70) < 7 && Math.abs(z - 14) < 7) continue;         // and the hut
  if (h < height(x + 1, z) - 1 || h < height(x - 1, z) - 1 || h < height(x, z + 1) - 1 || h < height(x, z - 1) - 1) continue;
  TREES.push({ x, z, y: h, trunk: 4 + Math.floor(hash(x, z, 24) * 3), r: 2 + Math.floor(hash(x, z, 25) * 2) });
}

// ---------------------------------------------------------------- clouds (flat block clouds, drift east)
export const CLOUDS = [];
for (let x = -36; x < 36; x++) for (let z = -36; z < 36; z++) if (fbm(x * 0.16, z * 0.16, 31) > 0.6) CLOUDS.push([x, z]);
export const CLOUD = { y: 96, cell: 10, thick: 4 };
