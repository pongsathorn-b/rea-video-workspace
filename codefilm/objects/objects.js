// Object library for the slice lab. Every object is three things, all code:
//   sdf(x, y, z)  signed distance in JS (negative inside): gives the surface (marching cubes) and which cubes exist
//   glsl          vec3 skinColor(vec3 p) and vec3 fleshColor(vec3 p) in sRGB, p in the object's own space
//   look          material settings (roughness, clearcoat, transparency, ...)
// Axes: X = long axis (the knife slices across it), Y = up, Z = depth. Any shape works as long as it is solid.

// ------------------------------------------------------------------ JS helpers
const { abs, hypot, max, min, sqrt, floor, round, cos, sin, atan2 } = Math;
const clamp = (v, a, b) => max(a, min(b, v));
export const sd = {
  sphere: (x, y, z, r) => hypot(x, y, z) - r,
  ellipsoid(x, y, z, a, b, c) {
    const k0 = hypot(x / a, y / b, z / c), k1 = hypot(x / (a * a), y / (b * b), z / (c * c));
    return k1 === 0 ? -min(a, b, c) : (k0 * (k0 - 1)) / k1;
  },
  roundBox(x, y, z, bx, by, bz, r) {
    const qx = abs(x) - bx + r, qy = abs(y) - by + r, qz = abs(z) - bz + r;
    return hypot(max(qx, 0), max(qy, 0), max(qz, 0)) + min(max(qx, qy, qz), 0) - r;
  },
  cylY(x, y, z, r, h) {            // capped cylinder around Y, centred, half height h
    const dx = hypot(x, z) - r, dy = abs(y) - h;
    return min(max(dx, dy), 0) + hypot(max(dx, 0), max(dy, 0));
  },
  cylX(x, y, z, r, h) { return sd.cylY(y, x, z, r, h); },
  hexagon(px, py, r) {             // 2D hexagon, flat sides at +-py, apothem r (iq)
    const kx = -0.866025404, ky = 0.5, kz = 0.577350269;
    px = abs(px); py = abs(py);
    const d = 2 * min(kx * px + ky * py, 0);
    px -= d * kx; py -= d * ky;
    px -= clamp(px, -kz * r, kz * r); py -= r;
    return hypot(px, py) * Math.sign(py);
  },
};
// 3D value noise (deterministic)
const h3 = (x, y, z) => { const s = sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - floor(s); };
export function noise3(x, y, z) {
  const ix = floor(x), iy = floor(y), iz = floor(z);
  let fx = x - ix, fy = y - iy, fz = z - iz;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  const L = (a, b, t) => a + (b - a) * t;
  return L(L(L(h3(ix, iy, iz), h3(ix + 1, iy, iz), fx), L(h3(ix, iy + 1, iz), h3(ix + 1, iy + 1, iz), fx), fy),
           L(L(h3(ix, iy, iz + 1), h3(ix + 1, iy, iz + 1), fx), L(h3(ix, iy + 1, iz + 1), h3(ix + 1, iy + 1, iz + 1), fx), fy), fz);
}
function rngSeq(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// ------------------------------------------------------------------ GLSL helpers (available to every object)
export const GLSL_LIB = `
  float hash13(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float vnoise(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash13(i), hash13(i + vec3(1,0,0)), f.x), mix(hash13(i + vec3(0,1,0)), hash13(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash13(i + vec3(0,0,1)), hash13(i + vec3(1,0,1)), f.x), mix(hash13(i + vec3(0,1,1)), hash13(i + vec3(1,1,1)), f.x), f.y), f.z);
  }
  float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * vnoise(p); p *= 2.03; a *= 0.5; } return s; }
`;

// cheese holes, fixed by seed
const HOLES = (() => {
  const r = rngSeq(11), out = [];
  while (out.length < 16) {
    const x = -1.0 + r() * 1.9, y = 0.08 + r() * 0.6, z = (r() - 0.5) * 1.3, rad = 0.06 + r() * 0.1;
    if (abs(z) < 0.75 * (1.1 - x) / 2.2 + rad * 0.6) out.push([x, y, z, rad]);
  }
  return out;
})();
const SAT_T = 0.3;   // Saturn ring tilt (radians, about X)

// planets: a sphere (optionally oblate, optionally cratered); colours use tq(p) = p with the axis tilted away from the camera
const TILT = 0.6;
function craterField(seed, count, a0, a1, depth) {
  const r = rngSeq(seed), list = [];
  for (let i = 0; i < count; i++) {
    const u = r() * 2 - 1, th = r() * Math.PI * 2, s = sqrt(1 - u * u);
    const a = a0 + (a1 - a0) * Math.pow(r(), 2.2);
    list.push([s * cos(th), u, s * sin(th), a, a * depth]);
  }
  return (nx, ny, nz) => {      // radial offset (negative = dug in) at unit direction n
    let h = 0;
    for (const [cx, cy, cz, a, d] of list) {
      const ang = Math.acos(clamp(nx * cx + ny * cy + nz * cz, -1, 1));
      if (ang > a * 1.6) continue;
      const t = ang / a;
      h += t < 1 ? -d * (1 - t * t) + d * 0.3 * Math.exp(-((t - 1) ** 2) / 0.04) : d * 0.3 * Math.exp(-((t - 1) ** 2) / 0.04);
    }
    return h;
  };
}
function planet(name, R, opt, glsl) {
  const ob = opt.oblate || 1, cr = opt.craters ? craterField(...opt.craters) : null;
  return {
    name, sound: opt.sound, bounds: [[-R - 0.06, -R - 0.06, -R - 0.06], [R + 0.06, R + 0.06, R + 0.06]], slices: 32,
    sdf(x, y, z) {
      if (ob !== 1) return sd.ellipsoid(x, y, z, R, R * ob, R);
      const L = hypot(x, y, z);
      if (!cr || L < 0.6 * R || L > 1.2 * R) return L - R;
      // tilt the crater pattern the same way as the colours (rotation about X)
      const nx = x / L, ny = (y * cos(TILT) - z * sin(TILT)) / L, nz = (y * sin(TILT) + z * cos(TILT)) / L;
      return (L - R - R * cr(nx, ny, nz)) * 0.9;
    },
    look: { roughness: 0.84, clearcoat: 0, ...(opt.look || {}) },
    bump: opt.bump ?? 0.34,
    glsl: `vec3 tq(vec3 p) { float c = cos(${TILT}), s = sin(${TILT}); return vec3(p.x, p.y * c - p.z * s, p.y * s + p.z * c); }\n` + glsl,
  };
}

export const OBJECTS = {
  watermelon: {
    sound: 'juicy', name: 'Watermelon', bounds: [[-1.2, -0.76, -0.76], [1.2, 0.76, 0.76]],
    sdf: (x, y, z) => sd.ellipsoid(x, y, z, 1.15, 0.72, 0.72),
    look: { roughness: 0.42, clearcoat: 0.3 },
    glsl: `
      vec3 skinColor(vec3 p) {
        float a = atan(p.z, p.y);
        float s = sin(a * 9.0 + sin(p.x * 2.5) * 0.8 + fbm(p * 6.0) * 2.0);
        vec3 c = mix(vec3(0.12, 0.31, 0.11), vec3(0.45, 0.66, 0.27), smoothstep(0.35, 0.75, s) * 0.85);
        return c * (0.85 + 0.3 * fbm(p * 20.0));
      }
      vec3 fleshColor(vec3 p) {
        float e = length(p / vec3(1.15, 0.72, 0.72));
        vec3 c = mix(vec3(0.91, 0.2, 0.25), vec3(0.97, 0.52, 0.5), smoothstep(0.78, 0.9, e));
        c = mix(c, vec3(0.9, 0.93, 0.74), smoothstep(0.89, 0.92, e));
        c = mix(c, vec3(0.2, 0.42, 0.16), smoothstep(0.955, 0.975, e));
        c *= 0.93 + 0.14 * vnoise(p * 30.0);
        vec3 g = floor(p / 0.14), f = fract(p / 0.14) - 0.5;
        if (e > 0.38 && e < 0.8 && hash13(g) < 0.35 && length(f * vec3(1.0, 1.8, 1.8)) < 0.2) c = vec3(0.12, 0.07, 0.05);
        return c;
      }`,
  },
  kiwi: {
    sound: 'juicy', name: 'Kiwi', bounds: [[-1.0, -0.66, -0.66], [1.0, 0.66, 0.66]],
    sdf: (x, y, z) => sd.ellipsoid(x, y, z, 0.95, 0.62, 0.62) + 0.008 * (noise3(x * 24, y * 24, z * 24) - 0.5),
    look: { roughness: 0.92, clearcoat: 0 }, bump: 0.48,
    glsl: `
      vec3 skinColor(vec3 p) {
        vec3 base = mix(vec3(0.46, 0.31, 0.17), vec3(0.62, 0.45, 0.25), fbm(p * 18.0));
        float fuzz = 0.78 + 0.38 * vnoise(p * 90.0);
        if (abs(p.x) > 0.91 && length(p.yz) < 0.14) return vec3(0.32, 0.22, 0.12);
        return base * fuzz;
      }
      vec3 fleshColor(vec3 p) {
        vec3 q = p / vec3(0.95, 0.62, 0.62); float e = length(q);
        float rad = length(q.yz) / max(sqrt(max(1.0 - q.x * q.x, 0.0)), 0.05);
        vec3 c = mix(vec3(0.96, 0.94, 0.78), vec3(0.47, 0.74, 0.16), smoothstep(0.2, 0.3, rad));
        float ang = atan(q.z, q.y);
        c *= 1.0 + 0.12 * sin(ang * 34.0) * smoothstep(0.3, 0.9, rad);
        if (rad > 0.3 && rad < 0.44 && sin(ang * 26.0) > 0.52) c = vec3(0.08, 0.06, 0.04);
        return mix(c, vec3(0.45, 0.32, 0.18), smoothstep(0.96, 0.985, e));
      }`,
  },
  cheese: {
    sound: 'soft', name: 'Swiss cheese', bounds: [[-1.15, -0.05, -0.8], [1.15, 0.8, 0.8]],
    sdf(x, y, z) {
      let d = sd.roundBox(x, y - 0.375, z, 1.1, 0.375, 0.75, 0.03);
      d = max(d, (abs(z) - 0.75 * (1.1 - x) / 2.2) * 0.947);
      for (const [hx, hy, hz, r] of HOLES) d = max(d, -(hypot(x - hx, y - hy, z - hz) - r));
      return d;
    },
    look: { roughness: 0.55 },
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(0.95, 0.74, 0.28) * (0.9 + 0.15 * fbm(p * 12.0)); }
      vec3 fleshColor(vec3 p) { return vec3(0.99, 0.86, 0.44) * (0.95 + 0.08 * fbm(p * 8.0)); }`,
  },
  cake: {
    sound: 'fluffy', name: 'Layer cake', bounds: [[-1.0, -0.05, -1.0], [1.0, 0.85, 1.0]],
    sdf: (x, y, z) => sd.cylY(x, y - 0.4, z, 0.89, 0.34) - 0.06,
    look: { roughness: 0.7 },
    glsl: `
      vec3 fleshColor(vec3 p) {
        float r = length(p.xz), y = p.y;
        vec3 sponge = vec3(0.93, 0.78, 0.5), choco = vec3(0.42, 0.24, 0.14);
        vec3 c; float porous = 0.0;
        if (y < 0.24) { c = choco; porous = 1.0; }
        else if (y < 0.29) c = vec3(0.75, 0.12, 0.2);
        else if (y < 0.5) { c = sponge; porous = 1.0; }
        else if (y < 0.55) c = vec3(1.0, 0.96, 0.88);
        else { c = choco; porous = 1.0; }
        c *= 1.0 - porous * (0.12 - 0.22 * vnoise(p * 45.0));
        if (r > 0.88 || y > 0.73) c = vec3(0.98, 0.93, 0.86);
        if (y > 0.77) c = vec3(0.97, 0.7, 0.79);
        return c;
      }
      vec3 skinColor(vec3 p) {
        vec3 c = mix(vec3(0.98, 0.93, 0.86), vec3(0.97, 0.7, 0.79), smoothstep(0.74, 0.79, p.y));
        float a = atan(p.z, p.x);
        if (p.y > 0.77 && length(p.xz) > 0.76 && sin(a * 24.0) > 0.3) c = vec3(0.99, 0.98, 0.97);
        return c * (0.96 + 0.05 * vnoise(p * 30.0));
      }`,
  },
  soap: {
    sound: 'soft', name: 'Soap bar', bounds: [[-1.1, -0.05, -0.65], [1.1, 0.7, 0.65]],
    sdf: (x, y, z) => sd.roundBox(x, y - 0.32, z, 1.05, 0.32, 0.6, 0.2),
    look: { roughness: 0.3, clearcoat: 0.5 },
    glsl: `
      vec3 fleshColor(vec3 p) {
        float v = sin(p.x * 5.0 + fbm(p * 2.5) * 7.0);
        return mix(vec3(0.76, 0.6, 0.9), vec3(0.97, 0.95, 1.0), smoothstep(0.85, 0.98, v));
      }
      vec3 skinColor(vec3 p) { return mix(fleshColor(p), vec3(0.85, 0.75, 0.95), 0.5); }`,
  },
  candle: {
    sound: 'wax', name: 'Pillar candle', bounds: [[-0.62, -0.05, -0.62], [0.62, 1.5, 0.62]],
    sdf(x, y, z) {
      let d = sd.cylY(x, y - 0.625, z, 0.5, 0.575) - 0.05;
      d = max(d, -(hypot(x, y - 1.66, z) - 0.45));                     // melted dip on top
      return min(d, sd.cylY(x, y - 1.3, z, 0.022, 0.13));              // wick
    },
    look: { roughness: 0.38, clearcoat: 0.3 },
    glsl: `
      vec3 fleshColor(vec3 p) {
        float r = length(p.xz);
        if (r < 0.026) return vec3(0.15, 0.12, 0.1);
        return mix(vec3(0.95, 0.42, 0.42), vec3(0.8, 0.13, 0.16), smoothstep(0.08, 0.5, r));
      }
      vec3 skinColor(vec3 p) {
        if (p.y > 1.19 && length(p.xz) < 0.04) return vec3(0.1, 0.08, 0.07);
        return vec3(0.8, 0.13, 0.16) * (0.92 + 0.1 * vnoise(p * 10.0));
      }`,
  },
  wood: {
    sound: 'wood', name: 'Wood log', bounds: [[-1.2, -0.6, -0.6], [1.2, 0.6, 0.6]],
    sdf: (x, y, z) => sd.cylX(x, y, z, 0.5, 1.12) - 0.02 + 0.012 * (noise3(x * 2, y * 9, z * 9) - 0.5),
    look: { roughness: 0.85 },
    glsl: `
      vec3 fleshColor(vec3 p) {
        float r = length(p.yz) + 0.015 * vnoise(p * vec3(1.0, 8.0, 8.0));
        vec3 c = mix(vec3(0.86, 0.66, 0.42), vec3(0.64, 0.42, 0.22), smoothstep(0.7, 0.95, fract(r * 22.0)));
        c = mix(c, vec3(0.66, 0.38, 0.22), 1.0 - smoothstep(0.12, 0.2, r));
        c *= 0.93 + 0.1 * vnoise(vec3(p.x * 30.0, p.y * 3.0, p.z * 3.0));
        if (r > 0.47) c = vec3(0.3, 0.2, 0.13);
        return c;
      }
      vec3 skinColor(vec3 p) {
        if (abs(p.x) > 1.11) return fleshColor(p);      // end grain
        float a = atan(p.z, p.y);
        float groove = smoothstep(0.45, 0.6, fbm(vec3(p.x * 0.8, a * 6.0, 1.7)));
        return mix(vec3(0.36, 0.25, 0.16), vec3(0.16, 0.11, 0.07), groove) * (0.85 + 0.3 * fbm(vec3(p.x * 1.5, a * 3.0, 0.0)));
      }`,
  },
  stone: {
    sound: 'stone', name: 'Granite stone', bounds: [[-1.45, -0.85, -1.05], [1.45, 0.85, 1.05]],
    sdf: (x, y, z) => sd.ellipsoid(x, y, z, 1.25, 0.62, 0.85) + 0.11 * (noise3(x * 2.2, y * 2.2, z * 2.2) - 0.5) + 0.04 * (noise3(x * 5 + 3, y * 5, z * 5) - 0.5),
    look: { roughness: 0.8 },
    glsl: `
      vec3 skinColor(vec3 p) {
        vec3 c = mix(vec3(0.45, 0.44, 0.42), vec3(0.62, 0.6, 0.56), fbm(p * 3.0));
        return mix(c, vec3(0.6, 0.62, 0.4), smoothstep(0.62, 0.7, fbm(p * 5.0 + 7.0)) * 0.6);
      }
      vec3 fleshColor(vec3 p) {
        float h = hash13(floor(p * 55.0 + 2.0 * fbm(p * 4.0)));
        vec3 c = vec3(0.6, 0.59, 0.57);
        if (h < 0.12) c = vec3(0.2, 0.2, 0.21); else if (h < 0.24) c = vec3(0.8, 0.68, 0.64); else if (h < 0.4) c = vec3(0.8, 0.8, 0.78);
        if (abs(p.y * 0.8 + p.x * 0.3 + 0.1 * fbm(p * 3.0)) < 0.035) c = vec3(0.95, 0.95, 0.97);    // quartz vein
        return c * (0.9 + 0.1 * vnoise(p * 10.0));
      }`,
  },
  jelly: {
    sound: 'jelly', name: 'Jelly', bounds: [[-0.95, -0.05, -0.95], [0.95, 0.85, 0.95]],
    sdf(x, y, z) {
      const a = atan2(z, x), r = (0.82 + 0.06 * cos(10 * a)) * (1 - 0.22 * clamp(y / 0.8, 0, 1));
      return max((hypot(x, z) - r) * 0.85, -y, y - 0.8);
    },
    look: { roughness: 0.06, clearcoat: 1, transmission: 1, thickness: 1.2, ior: 1.36, attenuationColor: '#e0182c', attenuationDistance: 0.35 },
    capLook: { roughness: 0.15, clearcoat: 1 },
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(1.0, 0.75, 0.78); }
      vec3 fleshColor(vec3 p) {
        vec3 c = vec3(0.86, 0.1, 0.18);
        float h = hash13(floor(p * 6.0)); vec3 f = fract(p * 6.0) - 0.5;
        if (h < 0.3 && length(f) < 0.3) c = h < 0.06 ? vec3(1.0, 0.6, 0.1) : vec3(0.4, 0.75, 0.2);   // fruit pieces
        return c;
      }`,
  },
  chocolate: {
    sound: 'snap', name: 'Chocolate bar', bounds: [[-1.2, -0.05, -0.62], [1.2, 0.26, 0.62]],
    sdf(x, y, z) {
      const base = sd.roundBox(x, y - 0.04, z, 1.15, 0.04, 0.55, 0.02);
      const cx = -0.95 + clamp(round((x + 0.95) / 0.38), 0, 5) * 0.38, cz = -0.36 + clamp(round((z + 0.36) / 0.36), 0, 2) * 0.36;
      return min(base, sd.roundBox(x - cx, y - 0.145, z - cz, 0.165, 0.065, 0.155, 0.035));
    },
    look: { roughness: 0.32, clearcoat: 0.4 },
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(0.36, 0.2, 0.11) * (0.95 + 0.08 * vnoise(p * 20.0)); }
      vec3 fleshColor(vec3 p) {
        float cx = -0.95 + clamp(floor((p.x + 0.95) / 0.38 + 0.5), 0.0, 5.0) * 0.38;
        float cz = -0.36 + clamp(floor((p.z + 0.36) / 0.36 + 0.5), 0.0, 2.0) * 0.36;
        vec3 q = abs(p - vec3(cx, 0.145, cz));
        if (q.x < 0.11 && q.z < 0.1 && q.y < 0.04 && p.y > 0.1) return vec3(0.86, 0.53, 0.17);   // caramel core
        return vec3(0.38, 0.21, 0.11);
      }`,
  },
  egg: {
    sound: 'soft', name: 'Boiled egg', bounds: [[-1.0, -0.7, -0.7], [1.0, 0.7, 0.7]],
    sdf(x, y, z) { const s = 1 + 0.13 * (x / 0.92); return sd.ellipsoid(x, y / s, z / s, 0.92, 0.62, 0.62) * min(s, 1); },
    look: { roughness: 0.42, clearcoat: 0.2 }, bump: 0.12,
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(0.94, 0.87, 0.76) * (0.96 + 0.05 * vnoise(p * 35.0)); }
      vec3 fleshColor(vec3 p) {
        float d = length(p - vec3(-0.04, 0.0, 0.0));
        vec3 yolk = mix(vec3(0.99, 0.66, 0.08), vec3(0.98, 0.82, 0.22), smoothstep(0.2, 0.39, d));
        return d < 0.39 ? yolk * (0.95 + 0.08 * vnoise(p * 40.0)) : vec3(0.99, 0.99, 0.96);
      }`,
  },
  // ---------------------------------------------------------------- planets: surface on the outside, real layers inside
  earth: planet('Earth', 0.8, { sound: 'rocky_planet' }, `
      vec3 skinColor(vec3 p) {
        vec3 n = normalize(tq(p));
        vec3 ocean = mix(vec3(0.05, 0.2, 0.5), vec3(0.12, 0.4, 0.7), fbm(n * 5.0));
        vec3 ground = mix(vec3(0.25, 0.5, 0.18), vec3(0.62, 0.52, 0.3), smoothstep(0.55, 0.7, fbm(n * 4.0 + 1.0)));
        vec3 w = n * 2.0 + vec3(fbm(n * 3.0 + 5.0), fbm(n * 3.0 + 9.0), fbm(n * 3.0 + 13.0)) * 1.4;   // warped: no blocky coasts
        vec3 c = mix(ocean, ground, smoothstep(0.5, 0.53, fbm(w + 3.0)));
        if (abs(n.y) > 0.93 + 0.03 * fbm(n * 8.0)) c = vec3(0.95, 0.97, 1.0);
        return mix(c, vec3(1.0), smoothstep(0.6, 0.75, fbm(n * 3.5 + 9.0)) * 0.7);
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.93) return vec3(0.45, 0.33, 0.22);                                                        // crust
        if (r > 0.55) return mix(vec3(0.98, 0.5, 0.14), vec3(0.72, 0.18, 0.07), smoothstep(0.55, 0.93, r));  // mantle
        if (r > 0.3) return vec3(1.0, 0.74, 0.22);                                                           // outer core
        return vec3(1.0, 0.96, 0.72);                                                                        // inner core
      }`),
  mars: planet('Mars', 0.8, { sound: 'rocky_planet', craters: [7, 26, 0.05, 0.22, 0.09] }, `
      vec3 skinColor(vec3 p) {
        vec3 n = normalize(tq(p));
        vec3 c = mix(vec3(0.78, 0.4, 0.21), vec3(0.88, 0.58, 0.36), fbm(n * 6.0));
        c = mix(c, vec3(0.5, 0.27, 0.16), smoothstep(0.5, 0.68, fbm(n * 2.0 + fbm(n * 5.0) * 1.2 + 4.0)) * 0.7);   // dark plains
        c *= 0.9 + 0.15 * vnoise(n * 40.0);
        if (n.y > 0.95 + 0.02 * fbm(n * 9.0)) c = vec3(0.97, 0.95, 0.92);                         // polar cap
        return c;
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.92) return vec3(0.55, 0.3, 0.18) * (0.9 + 0.2 * vnoise(p * 30.0));             // crust
        if (r > 0.5) return mix(vec3(0.62, 0.22, 0.1), vec3(0.88, 0.45, 0.2), smoothstep(0.92, 0.5, r));   // mantle
        return mix(vec3(1.0, 0.88, 0.5), vec3(0.95, 0.66, 0.3), r / 0.5);                         // iron core
      }`),
  jupiter: planet('Jupiter', 0.8, { sound: 'gas_giant', oblate: 0.94 }, `
      vec3 bands(vec3 p) {
        vec3 q = normalize(tq(p));
        float w = fbm(vec3(q.x * 3.0, q.y * 14.0, q.z * 3.0));
        float t = sin(q.y * 30.0 + w * 3.5);
        vec3 c = mix(vec3(0.9, 0.85, 0.74), vec3(0.74, 0.58, 0.44), smoothstep(-0.6, 0.9, t));
        c = mix(c, vec3(0.85, 0.62, 0.42), smoothstep(0.5, 0.9, sin(q.y * 9.0 + 1.0)) * 0.4);
        float lon = atan(q.z, q.x);
        vec2 e = vec2((lon - 1.05) / 0.32, (q.y + 0.32) / 0.11);                                  // the big storm
        float d = length(e);
        if (d < 1.0) c = mix(c, mix(vec3(0.76, 0.42, 0.3), vec3(0.86, 0.6, 0.46), fbm(vec3(e * 3.0, d * 4.0))), smoothstep(1.0, 0.6, d));
        return c;
      }
      vec3 skinColor(vec3 p) { return bands(p); }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.95) return bands(p);                                                             // cloud tops
        if (r > 0.72) return mix(vec3(0.83, 0.7, 0.52), vec3(0.97, 0.92, 0.8), smoothstep(0.72, 0.95, r));   // molecular hydrogen
        if (r > 0.2) return mix(vec3(0.42, 0.5, 0.66), vec3(0.62, 0.7, 0.82), smoothstep(0.2, 0.72, r)) * (0.95 + 0.1 * vnoise(p * 20.0));   // metallic hydrogen
        return vec3(0.6, 0.36, 0.22);                                                              // rocky core
      }`),
  saturn: {
    sound: 'gas_giant', name: 'Saturn', bounds: [[-1.45, -0.8, -1.45], [1.45, 0.8, 1.45]], cellPad: 0.5,
    sdf(x, y, z) {
      const planet = sd.ellipsoid(x, y, z, 0.62, 0.57, 0.62);
      const qy = y * cos(SAT_T) - z * sin(SAT_T), qz = y * sin(SAT_T) + z * cos(SAT_T);
      const rad = hypot(x, qz);
      const ring = max(max(rad - 1.38, 0.82 - rad), abs(qy) - 0.035);
      return min(planet, ring);
    },
    look: { roughness: 0.6 },
    glsl: `
      vec3 ringColor(vec3 p) {
        float qz = p.y * sin(${SAT_T}) + p.z * cos(${SAT_T});
        float rad = length(vec2(p.x, qz));
        vec3 c = mix(vec3(0.84, 0.76, 0.6), vec3(0.58, 0.5, 0.38), (0.5 + 0.5 * sin(rad * 60.0)) * 0.6);
        if (rad > 1.12 && rad < 1.17) c *= 0.35;           // Cassini division
        return c;
      }
      vec3 bands(vec3 p) {
        float qy = p.y * cos(${SAT_T}) - p.z * sin(${SAT_T});
        float b = sin(qy * 18.0 + fbm(p * 3.0) * 2.0);
        return mix(vec3(0.92, 0.83, 0.6), vec3(0.76, 0.6, 0.38), smoothstep(-0.3, 0.8, b));
      }
      vec3 skinColor(vec3 p) { return length(p) > 0.7 ? ringColor(p) : bands(p); }
      vec3 fleshColor(vec3 p) {
        if (length(p) > 0.7) return ringColor(p);
        float r = length(p) / 0.6;
        if (r > 0.95) return bands(p);
        if (r > 0.6) return mix(vec3(0.9, 0.8, 0.58), vec3(0.98, 0.93, 0.78), smoothstep(0.6, 0.95, r));
        if (r > 0.22) return mix(vec3(0.5, 0.56, 0.68), vec3(0.66, 0.72, 0.8), smoothstep(0.22, 0.6, r));
        return vec3(0.62, 0.4, 0.24);
      }`,
  },
  neptune: planet('Neptune', 0.8, { sound: 'ice_giant' }, `
      vec3 skinColor(vec3 p) {
        vec3 q = normalize(tq(p));
        vec3 c = mix(vec3(0.16, 0.3, 0.8), vec3(0.3, 0.5, 0.95), 0.5 + 0.5 * sin(q.y * 14.0 + fbm(q * 3.0) * 2.0));
        float streak = smoothstep(0.62, 0.72, fbm(vec3(q.x * 2.0, q.y * 22.0, q.z * 2.0)));
        c = mix(c, vec3(0.92, 0.96, 1.0), streak * 0.8);
        vec2 e = vec2((atan(q.z, q.x) - 0.8) / 0.28, (q.y + 0.25) / 0.12);
        return mix(c, vec3(0.08, 0.14, 0.42), smoothstep(1.0, 0.7, length(e)));                     // dark storm
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.97) return skinColor(p);
        if (r > 0.82) return mix(vec3(0.3, 0.5, 0.92), vec3(0.42, 0.62, 0.98), smoothstep(0.82, 0.97, r));   // hydrogen-helium atmosphere
        if (r > 0.3) return mix(vec3(0.3, 0.68, 0.78), vec3(0.6, 0.88, 0.92), smoothstep(0.3, 0.82, r));     // water-ammonia ice mantle
        return vec3(0.55, 0.4, 0.3);                                                                          // rocky core
      }`),
  moon: planet('The Moon', 0.8, { sound: 'stone', craters: [3, 48, 0.05, 0.32, 0.13] }, `
      vec3 skinColor(vec3 p) {
        vec3 n = normalize(tq(p));
        vec3 c = mix(vec3(0.6, 0.6, 0.58), vec3(0.74, 0.73, 0.7), fbm(n * 7.0));
        c = mix(c, vec3(0.36, 0.36, 0.37), smoothstep(0.53, 0.6, fbm(n * 2.3 + 2.0)) * 0.9);    // maria
        return c * (0.88 + 0.18 * vnoise(n * 60.0));
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.92) return vec3(0.66, 0.65, 0.62) * (0.9 + 0.15 * vnoise(p * 40.0));          // crust
        if (r > 0.25) return mix(vec3(0.62, 0.48, 0.36), vec3(0.4, 0.38, 0.36), smoothstep(0.25, 0.92, r));   // mantle
        return vec3(0.98, 0.62, 0.25);                                                             // small iron core
      }`),
  crystal: {
    sound: 'glass', name: 'Amethyst crystal', bounds: [[-1.25, -0.42, -0.42], [1.25, 0.42, 0.42]],
    sdf(x, y, z) {      // hexagonal prism along X with pointed terminations
      const half = 0.8, tip = 0.4, R0 = 0.36;
      const r = R0 * clamp((half + tip - abs(x)) / tip, 0, 1);
      return max(sd.hexagon(z, y, r) * 0.9, abs(x) - (half + tip));
    },
    look: { roughness: 0.03, clearcoat: 1, transmission: 1, thickness: 0.6, ior: 1.54, dispersion: 4, attenuationColor: '#9a52d6', attenuationDistance: 0.6, iridescence: 0.4, flatShading: true, envMapIntensity: 2.5 },
    capLook: { roughness: 0.25, clearcoat: 1 },
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(1.0); }
      vec3 fleshColor(vec3 p) {     // amethyst: violet zoning toward the faces, milky centre, a few fractures
        float r = length(p.yz) / 0.36;
        vec3 c = mix(vec3(0.9, 0.78, 0.92), vec3(0.6, 0.22, 0.6), smoothstep(0.15, 0.95, r + 0.1 * fbm(p * 6.0)));
        return c * (0.92 + 0.12 * smoothstep(0.7, 0.75, fbm(p * 9.0 + 3.0)));
      }`,
  },
  // ---------------------------------------------------------------- more of the solar system
  venus: planet('Venus', 0.8, { sound: 'rocky_planet' }, `
      vec3 skinColor(vec3 p) {     // sulfuric-acid cloud deck: pale yellow with sideways chevrons
        vec3 q = normalize(tq(p));
        float w = fbm(vec3(q.x * 2.0, q.y * 7.0, q.z * 2.0) + fbm(q * 3.0) * 1.5);
        vec3 c = mix(vec3(0.93, 0.84, 0.62), vec3(0.8, 0.64, 0.4), smoothstep(0.35, 0.7, w));
        return c * (0.94 + 0.08 * vnoise(q * 30.0));
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.95) return vec3(0.36, 0.3, 0.26) * (0.9 + 0.15 * vnoise(p * 30.0));             // basalt crust
        if (r > 0.52) return mix(vec3(0.96, 0.45, 0.15), vec3(0.7, 0.2, 0.08), smoothstep(0.52, 0.95, r));   // mantle
        return mix(vec3(1.0, 0.9, 0.55), vec3(1.0, 0.7, 0.25), r / 0.52);                         // iron core
      }`),
  mercury: planet('Mercury', 0.8, { sound: 'rocky_planet', craters: [12, 60, 0.04, 0.24, 0.12] }, `
      vec3 skinColor(vec3 p) {
        vec3 n = normalize(tq(p));
        vec3 c = mix(vec3(0.46, 0.43, 0.4), vec3(0.62, 0.58, 0.53), fbm(n * 6.0));
        c = mix(c, vec3(0.78, 0.76, 0.72), smoothstep(0.66, 0.74, fbm(n * 9.0 + 4.0)) * 0.6);   // bright rays
        return c * (0.88 + 0.18 * vnoise(n * 50.0));
      }
      vec3 fleshColor(vec3 p) {     // a thin rocky shell around a huge iron core (85% of the radius)
        float r = length(p) / 0.8;
        if (r > 0.96) return vec3(0.52, 0.49, 0.45) * (0.9 + 0.15 * vnoise(p * 40.0));          // crust
        if (r > 0.85) return vec3(0.5, 0.28, 0.2) * (0.92 + 0.12 * vnoise(p * 25.0));           // mantle
        if (r > 0.4) return mix(vec3(1.0, 0.62, 0.2), vec3(0.85, 0.4, 0.12), smoothstep(0.4, 0.85, r));   // liquid outer core
        return vec3(1.0, 0.9, 0.62);                                                               // solid inner core
      }`),
  uranus: planet('Uranus', 0.8, { sound: 'ice_giant' }, `
      vec3 skinColor(vec3 p) {     // pale cyan; its bands run pole to pole because the planet lies on its side
        vec3 q = normalize(tq(p));
        float b = sin(q.x * 10.0 + fbm(q * 2.5) * 1.5);
        vec3 c = mix(vec3(0.62, 0.86, 0.9), vec3(0.72, 0.92, 0.94), 0.5 + 0.5 * b);
        return mix(c, vec3(0.86, 0.97, 0.98), smoothstep(0.85, 0.97, q.x) * 0.7);
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.97) return skinColor(p);
        if (r > 0.8) return mix(vec3(0.5, 0.8, 0.88), vec3(0.62, 0.88, 0.92), smoothstep(0.8, 0.97, r));    // hydrogen-helium-methane
        if (r > 0.25) return mix(vec3(0.18, 0.55, 0.6), vec3(0.38, 0.74, 0.74), smoothstep(0.25, 0.8, r));  // water-ammonia ice mantle
        return vec3(0.5, 0.38, 0.3);                                                                          // rocky core
      }`),
  pluto: planet('Pluto', 0.8, { sound: 'ice_giant', craters: [5, 18, 0.05, 0.18, 0.08] }, `
      vec3 skinColor(vec3 p) {
        vec3 q = normalize(tq(p));
        vec3 c = mix(vec3(0.78, 0.66, 0.54), vec3(0.88, 0.8, 0.7), fbm(q * 5.0));
        c = mix(c, vec3(0.42, 0.24, 0.16), smoothstep(0.55, 0.62, fbm(q * 2.0 + 6.0)) * smoothstep(0.2, -0.3, q.y) * 0.9);   // dark red belt
        vec2 h = vec2((atan(q.z, q.x) - 0.9) / 0.42, (q.y - 0.12) / 0.42) * 1.25 + vec2(0.0, 0.25);
        float heart = pow(dot(h, h) - 1.0, 3.0) - h.x * h.x * h.y * h.y * h.y;               // the nitrogen-ice "heart"
        return mix(c, vec3(0.97, 0.95, 0.92), smoothstep(0.02, -0.02, heart + 0.05 * (fbm(q * 9.0) - 0.5)));
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.96) return vec3(0.92, 0.88, 0.84);                                               // nitrogen and methane ice
        if (r > 0.78) return mix(vec3(0.72, 0.84, 0.92), vec3(0.86, 0.92, 0.96), smoothstep(0.78, 0.96, r));   // water-ice shell
        if (r > 0.7) return vec3(0.2, 0.42, 0.7);                                                  // possible ocean
        return mix(vec3(0.42, 0.32, 0.26), vec3(0.55, 0.42, 0.32), r / 0.7);                       // rocky core
      }`),
  sun: planet('The Sun', 0.8, { sound: 'gas_giant', look: { roughness: 1, glow: 0.75 } }, `
      vec3 skinColor(vec3 p) {     // photosphere: granulation and a few sunspots
        vec3 q = normalize(tq(p));
        float g = vnoise(q * 45.0) * 0.6 + fbm(q * 12.0) * 0.4;
        vec3 c = mix(vec3(1.0, 0.5, 0.06), vec3(1.0, 0.82, 0.3), g);
        float spot = smoothstep(0.72, 0.78, fbm(q * 4.0 + 11.0)) * smoothstep(0.55, 0.2, abs(q.y));
        return mix(c, vec3(0.35, 0.12, 0.04), spot);
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.97) return skinColor(p);
        if (r > 0.7) {                                                                               // convection zone: boiling cells
          float cell = vnoise(p * 14.0 + vec3(0.0, r * 6.0, 0.0));
          return mix(vec3(0.95, 0.28, 0.05), vec3(1.0, 0.55, 0.12), cell);
        }
        if (r > 0.25) return mix(vec3(1.0, 0.86, 0.4), vec3(1.0, 0.56, 0.12), smoothstep(0.25, 0.7, r));   // radiative zone
        return mix(vec3(1.0, 1.0, 0.92), vec3(1.0, 0.92, 0.6), r / 0.25);                          // core: fusion
      }`),
  io: planet('Io', 0.8, { sound: 'rocky_planet' }, `
      vec3 skinColor(vec3 p) {     // sulfur plains, red and black volcano rings, white frost
        vec3 q = normalize(tq(p));
        vec3 c = mix(vec3(0.92, 0.82, 0.38), vec3(0.85, 0.66, 0.3), fbm(q * 5.0));
        c = mix(c, vec3(0.95, 0.94, 0.86), smoothstep(0.6, 0.68, fbm(q * 3.0 + 2.0)) * 0.7);
        vec3 g = floor(q * 4.0); vec3 f = fract(q * 4.0) - 0.5;
        float h = hash13(g), d = length(f + (vec3(hash13(g + 3.0), hash13(g + 7.0), hash13(g + 9.0)) - 0.5) * 0.4);
        if (h < 0.55) { c = mix(c, vec3(0.75, 0.3, 0.15), smoothstep(0.32, 0.22, d) * 0.8); c = mix(c, vec3(0.12, 0.08, 0.06), smoothstep(0.1, 0.06, d)); }
        return c;
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.94) return vec3(0.82, 0.74, 0.42) * (0.9 + 0.15 * vnoise(p * 30.0));            // sulfur-silicate crust
        if (r > 0.52) return mix(vec3(1.0, 0.5, 0.1), vec3(0.85, 0.22, 0.06), smoothstep(0.52, 0.94, r) + 0.2 * (vnoise(p * 12.0) - 0.5));   // partly molten mantle
        return vec3(0.66, 0.6, 0.55);                                                              // iron core
      }`),
  europa: planet('Europa', 0.8, { sound: 'ice_giant' }, `
      vec3 skinColor(vec3 p) {     // white-beige ice crossed by long reddish cracks
        vec3 q = normalize(tq(p));
        vec3 c = mix(vec3(0.9, 0.87, 0.8), vec3(0.8, 0.74, 0.64), fbm(q * 4.0));
        float lines = 0.0;
        for (int i = 0; i < 3; i++) {
          float f = fbm(q * (2.0 + float(i)) + float(i) * 5.0);
          lines = max(lines, smoothstep(0.012, 0.0, abs(f - 0.5)));
        }
        return mix(c, vec3(0.55, 0.32, 0.2), lines * 0.85);
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.93) return vec3(0.88, 0.92, 0.96) * (0.95 + 0.06 * vnoise(p * 30.0));           // ice shell
        if (r > 0.84) return mix(vec3(0.05, 0.22, 0.55), vec3(0.12, 0.38, 0.72), smoothstep(0.84, 0.93, r));   // salty ocean
        if (r > 0.4) return vec3(0.5, 0.38, 0.28) * (0.9 + 0.15 * vnoise(p * 15.0));              // rocky mantle
        return vec3(0.75, 0.68, 0.6);                                                              // iron core
      }`),
  titan: planet('Titan', 0.8, { sound: 'ice_giant' }, `
      vec3 skinColor(vec3 p) {     // thick orange haze
        vec3 q = normalize(tq(p));
        vec3 c = mix(vec3(0.85, 0.56, 0.22), vec3(0.95, 0.72, 0.36), 0.5 + 0.5 * sin(q.y * 6.0 + fbm(q * 2.0)));
        return mix(c, vec3(0.6, 0.42, 0.2), smoothstep(0.6, 0.7, fbm(q * 3.0 + 4.0)) * 0.3);
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.95) return skinColor(p);                                                          // haze
        if (r > 0.86) return vec3(0.82, 0.8, 0.74);                                                // ice crust
        if (r > 0.76) return vec3(0.1, 0.3, 0.6);                                                  // subsurface ocean
        if (r > 0.55) return vec3(0.6, 0.76, 0.86);                                                // high-pressure ice
        return vec3(0.46, 0.36, 0.28) * (0.9 + 0.15 * vnoise(p * 15.0));                           // rock
      }`),
  ganymede: planet('Ganymede', 0.8, { sound: 'ice_giant', craters: [9, 30, 0.04, 0.16, 0.07] }, `
      vec3 skinColor(vec3 p) {     // dark old regions and bright grooved terrain
        vec3 q = normalize(tq(p));
        float dark = smoothstep(0.48, 0.56, fbm(q * 2.2 + 3.0));
        vec3 c = mix(vec3(0.72, 0.68, 0.62), vec3(0.4, 0.36, 0.32), dark);
        c *= 0.92 + 0.1 * sin(dot(q, vec3(40.0, 13.0, 27.0)) + fbm(q * 6.0) * 4.0) * (1.0 - dark);
        return c * (0.9 + 0.12 * vnoise(q * 50.0));
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.9) return vec3(0.78, 0.8, 0.82) * (0.94 + 0.08 * vnoise(p * 30.0));            // ice crust
        if (r > 0.82) return vec3(0.12, 0.34, 0.64);                                               // ocean
        if (r > 0.6) return vec3(0.62, 0.74, 0.84);                                                // deep ice
        if (r > 0.3) return vec3(0.5, 0.38, 0.28) * (0.9 + 0.15 * vnoise(p * 15.0));              // rocky mantle
        return vec3(1.0, 0.72, 0.3);                                                               // iron core
      }`),
  // ---------------------------------------------------------------- more fruit
  orange: {
    sound: 'juicy', name: 'Orange', bounds: [[-0.84, -0.84, -0.84], [0.84, 0.84, 0.84]],
    sdf: (x, y, z) => hypot(x, y, z * 1.04) - 0.78 + 0.008 * (noise3(x * 28, y * 28, z * 28) - 0.5),
    look: { roughness: 0.55, clearcoat: 0.25 },
    glsl: `
      vec3 skinColor(vec3 p) {
        if (p.z > 0.72 && length(p.xy) < 0.06) return vec3(0.35, 0.4, 0.12);                       // stem end (toward the camera)
        return vec3(1.0, 0.52, 0.05) * (0.88 + 0.16 * vnoise(p * 70.0));
      }
      vec3 fleshColor(vec3 p) {     // segments around the Z axis, so the lengthwise cuts show the classic star
        float r = length(p) / 0.78, rxy = length(p.xy);
        if (r > 0.95) return vec3(1.0, 0.52, 0.05);                                                 // peel
        if (r > 0.88 || rxy < 0.07) return vec3(0.99, 0.95, 0.84);                                  // pith
        float a = atan(p.y, p.x) / 6.2832 * 11.0 + 0.5;
        if (abs(fract(a) - 0.5) > 0.465) return vec3(0.99, 0.88, 0.68);                             // segment walls
        float v = vnoise(vec3(rxy * 30.0, p.z * 12.0, a * 6.0));                                    // juice sacs
        return mix(vec3(1.0, 0.56, 0.08), vec3(1.0, 0.72, 0.2), v);
      }`,
  },
  avocado: {
    sound: 'soft', name: 'Avocado', bounds: [[-1.05, -0.85, -0.85], [1.05, 0.85, 0.85]],
    sdf(x, y, z) { const s = 1 - 0.3 * x; return sd.ellipsoid(x, y / s, z / s, 1.0, 0.58, 0.58) * min(s, 1) + 0.006 * (noise3(x * 20, y * 20, z * 20) - 0.5); },
    look: { roughness: 0.75 },
    glsl: `
      vec3 skinColor(vec3 p) { return mix(vec3(0.1, 0.15, 0.06), vec3(0.24, 0.3, 0.1), fbm(p * 25.0)); }
      vec3 fleshColor(vec3 p) {
        float d = length(p - vec3(-0.25, 0.0, 0.0));
        if (d < 0.36) return d < 0.33 ? vec3(0.9, 0.8, 0.6) : vec3(0.5, 0.3, 0.16);                // seed and its brown coat
        float s = 1.0 - 0.3 * p.x;
        float e = length(vec3(p.x, p.y / s, p.z / s) / vec3(1.0, 0.58, 0.58));
        if (e > 0.965) return vec3(0.12, 0.16, 0.06);                                               // skin
        vec3 c = mix(vec3(0.94, 0.92, 0.55), vec3(0.62, 0.78, 0.25), smoothstep(0.55, 0.85, e));
        return mix(c, vec3(0.3, 0.5, 0.1), smoothstep(0.88, 0.95, e));
      }`,
  },
  dragonfruit: {
    sound: 'juicy', name: 'Dragon fruit', bounds: [[-1.1, -0.7, -0.7], [1.1, 0.7, 0.7]],
    sdf: (x, y, z) => sd.ellipsoid(x, y, z, 1.05, 0.64, 0.64),
    look: { roughness: 0.4, clearcoat: 0.4 },
    glsl: `
      vec3 skinColor(vec3 p) {      // magenta skin with green-tipped scales
        float a = atan(p.z, p.y) * 1.6, u = p.x * 2.6 + 0.5 * floor(a);
        vec2 f = vec2(fract(u) - 0.5, fract(a) - 0.5);
        float scale = smoothstep(0.32, 0.18, length(f * vec2(1.0, 1.6)));
        vec3 c = vec3(0.86, 0.12, 0.45) * (0.9 + 0.1 * vnoise(p * 20.0));
        return mix(c, mix(vec3(0.95, 0.25, 0.5), vec3(0.55, 0.75, 0.2), smoothstep(0.0, 0.25, f.x)), scale);
      }
      vec3 fleshColor(vec3 p) {
        float e = length(p / vec3(1.05, 0.64, 0.64));
        if (e > 0.95) return vec3(0.86, 0.12, 0.45);                                                // skin
        if (e > 0.91) return vec3(0.98, 0.72, 0.82);                                                // pink rind
        vec3 g = floor(p / 0.065), f = fract(p / 0.065) - 0.5 - 0.6 * (vec3(hash13(g + 1.7), hash13(g + 5.3), hash13(g + 9.1)) - 0.5);
        if (hash13(g) < 0.6 && length(f) < 0.3) return vec3(0.05, 0.04, 0.04);                     // tiny black seeds
        return vec3(0.97, 0.96, 0.93);
      }`,
  },
  // ---------------------------------------------------------------- more gems
  potato: {
    sound: 'juicy', name: 'Potato', bounds: [[-1.12, -0.7, -0.78], [1.12, 0.7, 0.78]],
    sdf(x, y, z) {      // a lumpy oval with a few shallow eyes
      const lump = 0.05 * (noise3(x * 2.2 + 3, y * 2.2, z * 2.2 + 1) - 0.5) + 0.012 * (noise3(x * 9, y * 9, z * 9) - 0.5);
      return sd.ellipsoid(x, y, z, 1.0, 0.56, 0.66) + lump;
    },
    look: { roughness: 0.85 },
    glsl: `
      vec3 skinColor(vec3 p) {      // russet: dusty brown, darker speckles and eyes
        vec3 c = mix(vec3(0.55, 0.38, 0.22), vec3(0.7, 0.53, 0.33), fbm(p * 6.0));
        c *= 0.85 + 0.2 * vnoise(p * 45.0);
        c = mix(c, vec3(0.32, 0.21, 0.12), smoothstep(0.72, 0.8, vnoise(p * 70.0)) * 0.8);   // speckles
        c = mix(c, vec3(0.28, 0.18, 0.1), smoothstep(0.82, 0.9, vnoise(p * 9.0 + 4.0)));    // eyes
        return c;
      }
      vec3 fleshColor(vec3 p) {
        float e = length(p / vec3(1.0, 0.56, 0.66));
        if (e > 0.965) return vec3(0.6, 0.43, 0.25);                                         // skin
        vec3 c = mix(vec3(0.98, 0.93, 0.7), vec3(0.95, 0.86, 0.56), smoothstep(0.2, 0.8, e));  // pale centre, yellower outside
        c = mix(c, vec3(0.9, 0.82, 0.5), smoothstep(0.035, 0.0, abs(e - 0.86)) * 0.6);        // the vascular ring under the skin
        return c * (0.97 + 0.05 * vnoise(p * 30.0));
      }`,
  },
  geode: {
    sound: 'stone', name: 'Geode', bounds: [[-1.15, -0.9, -1.0], [1.15, 0.9, 1.0]],
    sdf(x, y, z) {     // a lumpy rock with a crystal-lined hollow inside
      const outer = sd.ellipsoid(x, y, z, 1.02, 0.78, 0.88) + 0.1 * (noise3(x * 2.5, y * 2.5, z * 2.5) - 0.5);
      const cave = sd.ellipsoid(x, y, z, 0.6, 0.4, 0.48) + 0.06 * (noise3(x * 14, y * 14, z * 14) - 0.5);
      return max(outer, -cave) * 0.85;
    },
    look: { roughness: 0.8 },
    glsl: `
      float caveE(vec3 p) { return length(p / vec3(0.6, 0.4, 0.48)); }
      vec3 amethyst(vec3 p) {
        float h = hash13(floor(p * 28.0));
        return mix(vec3(0.42, 0.16, 0.58), vec3(0.86, 0.72, 0.96), h * h) * (0.85 + 0.3 * vnoise(p * 60.0));
      }
      vec3 skinColor(vec3 p) {
        if (caveE(p) < 1.2) return amethyst(p);                                                     // the hollow's crystal lining
        return mix(vec3(0.5, 0.45, 0.4), vec3(0.66, 0.6, 0.52), fbm(p * 4.0)) * (0.85 + 0.25 * vnoise(p * 30.0));
      }
      vec3 fleshColor(vec3 p) {
        float e = caveE(p) + 0.04 * fbm(p * 8.0);
        if (e < 1.2) return amethyst(p);                                                            // crystals
        if (e < 1.42) return mix(vec3(0.62, 0.7, 0.8), vec3(0.95, 0.96, 0.98), 0.5 + 0.5 * sin(e * 90.0));   // agate bands
        return mix(vec3(0.5, 0.46, 0.42), vec3(0.62, 0.57, 0.5), fbm(p * 6.0));                     // rock shell
      }`,
  },
  diamond: {
    sound: 'glass', name: 'Diamond', bounds: [[-0.86, -0.06, -0.86], [0.86, 0.97, 0.86]],
    sdf(x, y, z) {     // round brilliant, resting on its table: table at y=0, girdle at 0.21-0.25, culet at 0.9 (about 41 degree pavilion)
      const a = atan2(z, x), r = hypot(x, z);
      const facet = (n, off) => { const w = (2 * Math.PI) / n; return r * cos(((((a + off) % w) + w) % w) - w / 2); };
      const rc = facet(16, 0), rp = facet(8, Math.PI / 8);
      const crown = (rc - 0.8) * 0.549 + (0.21 - y) * 0.836;       // table-down crown, from the girdle (0.8, 0.21) to the table (0.45, 0)
      const pav = (rp - 0.8) * 0.631 + (y - 0.25) * 0.776;          // pavilion up to the point
      return max(-y, crown, pav, rc - 0.8);
    },
    look: { roughness: 0.0, clearcoat: 1, transmission: 1, thickness: 0.9, ior: 2.42, dispersion: 8, attenuationColor: '#f4f8ff', attenuationDistance: 3, flatShading: true, envMapIntensity: 3.2 },
    capLook: { roughness: 0.2, clearcoat: 1 },
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(1.0); }
      vec3 fleshColor(vec3 p) {     // clear stone: cool grey-blue with bright internal reflections and a little "fire"
        float f = fract(dot(p, vec3(3.1, 4.7, 2.3)) + fbm(p * 3.0));
        vec3 c = mix(vec3(0.62, 0.72, 0.84), vec3(0.9, 0.95, 1.0), smoothstep(0.35, 0.65, fbm(p * 5.0)));
        c = mix(c, vec3(1.0), smoothstep(0.9, 0.97, f));
        vec3 fire = 0.5 + 0.5 * cos(6.2832 * (f * 2.0 + vec3(0.0, 0.33, 0.67)));
        return mix(c, fire, 0.18 * smoothstep(0.75, 0.85, f) * smoothstep(1.0, 0.9, f));
      }`,
  },
  // ---------------------------------------------------------------- viral high-retention objects (1M-view archetypes)
  onion: {
    sound: 'crisp', name: 'Onion', reaction: 'cry', bounds: [[-0.95, -0.82, -0.95], [0.95, 1.15, 0.95]],
    sdf(x, y, z) {
      const body = sd.ellipsoid(x, y - 0.02, z, 0.84, 0.72, 0.84);
      const t = clamp((y - 0.52) / 0.52, 0, 1);
      const neck = sd.cylY(x, y - 0.8, z, 0.24 * (1 - 0.65 * t) + 0.04, 0.28);
      return min(body, neck) - 0.004 * sin(atan2(z, x) * 32);
    },
    look: { roughness: 0.56, clearcoat: 0.16 }, bump: 0.22,
    glsl: `
      vec3 skinColor(vec3 p) {
        float a = atan(p.z, p.x);
        float vein = 0.5 + 0.5 * sin(a * 52.0 + fbm(p * 6.0) * 2.2);
        vec3 c = mix(vec3(0.68, 0.42, 0.17), vec3(0.84, 0.6, 0.28), smoothstep(0.25, 0.85, vein) * 0.65 + 0.2 * fbm(p * 4.0));
        c *= 0.92 + 0.14 * vnoise(vec3(a * 16.0, p.y * 6.0, 2.0));
        if (p.y > 0.72) c = mix(c, vec3(0.56, 0.36, 0.16), smoothstep(0.72, 0.98, p.y));
        if (p.y < -0.64 && length(p.xz) < 0.18) c = vec3(0.32, 0.2, 0.1);
        return c;
      }
      vec3 fleshColor(vec3 p) {
        float r = length(vec3(p.x, (p.y - 0.02) * 1.12, p.z));
        if (r > 0.81) return vec3(0.72, 0.42, 0.15);
        float ring = fract(r * 13.5);
        vec3 inner = mix(vec3(0.96, 0.95, 0.88), vec3(0.84, 0.76, 0.64), smoothstep(0.82, 0.96, ring));
        inner = mix(inner, vec3(0.88, 0.94, 0.62), smoothstep(0.24, 0.05, r));
        return inner * (0.96 + 0.06 * vnoise(p * 25.0));
      }`,
  },
  pomegranate: {
    sound: 'juicy', name: 'Pomegranate', bounds: [[-0.95, -0.82, -0.95], [0.95, 1.05, 0.95]],
    sdf(x, y, z) {
      const a = atan2(z, x);
      const body = sd.ellipsoid(x, y, z, 0.85, 0.76, 0.85) + 0.025 * cos(5 * a) * (1 - abs(y) / 0.85);
      const crown = max(sd.cylY(x, y - 0.82, z, 0.22 + 0.05 * cos(6 * a), 0.16), -(hypot(x, z) - 0.11));
      return min(body, crown) * 0.9;
    },
    look: { roughness: 0.45, clearcoat: 0.22 }, bump: 0.28,
    glsl: `
      vec3 skinColor(vec3 p) {
        vec3 c = mix(vec3(0.68, 0.07, 0.11), vec3(0.88, 0.24, 0.18), fbm(p * 5.0));
        c = mix(c, vec3(0.92, 0.62, 0.28), smoothstep(0.64, 0.78, fbm(p * 3.0 + 4.0)) * 0.55);
        if (p.y > 0.76) c *= 0.7;
        return c * (0.9 + 0.15 * vnoise(p * 40.0));
      }
      vec3 fleshColor(vec3 p) {
        float e = length(p / vec3(0.85, 0.76, 0.85));
        if (e > 0.93) return vec3(0.75, 0.1, 0.13);
        if (e > 0.84) return vec3(0.95, 0.86, 0.62);
        float a = atan(p.z, p.x);
        float wall = abs(sin(a * 2.5));
        if (wall < 0.08 || length(p.xz) < 0.08) return vec3(0.96, 0.88, 0.65);
        vec3 g = floor(p * 13.0), f = fract(p * 13.0) - 0.5;
        float d = length(f);
        if (d < 0.42) return mix(vec3(0.86, 0.04, 0.14), vec3(0.45, 0.01, 0.06), smoothstep(0.15, 0.42, d)) * (0.85 + 0.35 * hash13(g));
        return vec3(0.94, 0.82, 0.58);
      }`,
  },
  mango: {
    sound: 'juicy', name: 'Mango', bounds: [[-1.12, -0.72, -0.66], [1.12, 0.72, 0.66]],
    sdf(x, y, z) {
      const curve = 0.12 * x * x;
      return sd.ellipsoid(x, y - curve, z, 1.04, 0.62, 0.56);
    },
    look: { roughness: 0.36, clearcoat: 0.35 }, bump: 0.12,
    glsl: `
      vec3 skinColor(vec3 p) {
        float t = clamp((p.x + 1.0) / 2.0 + 0.15 * (fbm(p * 3.0) - 0.5), 0.0, 1.0);
        vec3 c = mix(vec3(0.88, 0.16, 0.12), vec3(0.98, 0.68, 0.08), smoothstep(0.15, 0.72, t));
        c = mix(c, vec3(0.32, 0.62, 0.18), smoothstep(0.76, 0.96, t));
        return c * (0.94 + 0.1 * vnoise(p * 55.0));
      }
      vec3 fleshColor(vec3 p) {
        float e = length(vec3(p.x / 1.04, (p.y - 0.12 * p.x * p.x) / 0.62, p.z / 0.56));
        if (e > 0.95) return skinColor(p);
        float pit = length(vec3(p.x / 0.56, (p.y - 0.1 * p.x * p.x) / 0.28, p.z / 0.13));
        if (pit < 1.0) return vec3(0.92, 0.85, 0.66) * (0.9 + 0.15 * vnoise(p * 30.0));
        return mix(vec3(1.0, 0.74, 0.06), vec3(1.0, 0.56, 0.04), smoothstep(0.3, 0.9, e)) * (0.95 + 0.08 * vnoise(p * 35.0));
      }`,
  },
  apple: {
    sound: 'crisp', name: 'Apple', bounds: [[-0.92, -0.84, -0.92], [0.92, 1.04, 0.92]],
    sdf(x, y, z) {
      const r = hypot(x, z), dimple = 0.22 * Math.exp(-r * r * 7.5);
      const body = sd.ellipsoid(x, y + (y > 0 ? dimple : -dimple * 0.45), z, 0.84, 0.78, 0.84) * 0.85;
      const stem = sd.cylY(x - 0.04 * max(0, y - 0.65), y - 0.82, z, 0.038, 0.18);
      return min(body, stem);
    },
    look: { roughness: 0.24, clearcoat: 0.65 }, bump: 0.08,
    glsl: `
      vec3 skinColor(vec3 p) {
        if (p.y > 0.66 && length(p.xz) < 0.09) return vec3(0.36, 0.22, 0.11);
        float a = atan(p.z, p.x);
        float stripe = 0.5 + 0.5 * sin(a * 16.0 + fbm(p * 4.0) * 4.0);
        vec3 c = mix(vec3(0.76, 0.06, 0.09), vec3(0.94, 0.26, 0.12), stripe * 0.6);
        c = mix(c, vec3(0.95, 0.82, 0.28), smoothstep(0.55, 0.75, fbm(p * 2.5 + 3.0)) * 0.55);
        return c * (0.95 + 0.08 * vnoise(p * 65.0));
      }
      vec3 fleshColor(vec3 p) {
        float e = length(p / vec3(0.84, 0.78, 0.84));
        if (e > 0.96) return vec3(0.8, 0.08, 0.1);
        if (length(p.xz) < 0.14 && abs(p.y) < 0.24) {
          float seed = length(vec3(abs(p.x) - 0.06, p.y * 0.6, abs(p.z) - 0.04));
          if (seed < 0.045) return vec3(0.24, 0.12, 0.06);
          return vec3(0.92, 0.88, 0.72);
        }
        return vec3(0.98, 0.96, 0.84) * (0.96 + 0.05 * vnoise(p * 25.0));
      }`,
  },
  pumpkin: {
    sound: 'crisp', name: 'Pumpkin', bounds: [[-1.12, -0.78, -1.12], [1.12, 1.02, 1.12]],
    sdf(x, y, z) {
      const a = atan2(z, x), rib = 0.065 * abs(cos(a * 6));
      const body = (sd.ellipsoid(x, y, z, 0.98, 0.72, 0.98) - rib) * 0.88;
      const stem = sd.cylY(x - 0.08 * max(0, y - 0.65), y - 0.82, z, 0.09, 0.18);
      return min(body, stem);
    },
    look: { roughness: 0.52, clearcoat: 0.15 }, bump: 0.28,
    glsl: `
      vec3 skinColor(vec3 p) {
        if (p.y > 0.68 && length(p.xz) < 0.18) return vec3(0.28, 0.36, 0.14) * (0.85 + 0.25 * fbm(p * 18.0));
        float a = atan(p.z, p.x);
        float crease = smoothstep(0.0, 0.25, abs(cos(a * 6.0)));
        return mix(vec3(0.72, 0.26, 0.03), vec3(0.96, 0.48, 0.06), crease) * (0.9 + 0.15 * fbm(p * 10.0));
      }
      vec3 fleshColor(vec3 p) {
        float e = length(p / vec3(0.98, 0.72, 0.98));
        if (e > 0.95) return vec3(0.88, 0.4, 0.04);
        if (e < 0.58) {
          vec3 g = floor(p * 11.0), f = fract(p * 11.0) - 0.5;
          if (hash13(g) < 0.35 && length(f * vec3(1.0, 1.6, 1.0)) < 0.32) return vec3(0.95, 0.9, 0.72);
          return vec3(0.82, 0.36, 0.06) * (0.85 + 0.2 * fbm(p * 16.0));
        }
        return vec3(0.98, 0.58, 0.12) * (0.94 + 0.08 * vnoise(p * 28.0));
      }`,
  },
  donut: {
    sound: 'fluffy', name: 'Glazed donut', bounds: [[-1.12, -0.45, -1.12], [1.12, 0.48, 1.12]],
    sdf(x, y, z) {
      const q = hypot(x, z) - 0.66;
      return hypot(q, y) - 0.36 + 0.01 * (noise3(x * 8, y * 8, z * 8) - 0.5);
    },
    look: { roughness: 0.32, clearcoat: 0.55 }, bump: 0.18,
    glsl: `
      vec3 skinColor(vec3 p) {
        float drip = 0.02 + 0.09 * sin(atan(p.z, p.x) * 9.0 + fbm(p * 5.0) * 2.0);
        if (p.y > drip) {
          vec3 g = floor(p * 16.0), f = fract(p * 16.0) - 0.5;
          float h = hash13(g);
          if (h < 0.24 && length(f.xz) < 0.22) {
            if (h < 0.06) return vec3(0.2, 0.82, 0.98);
            if (h < 0.12) return vec3(1.0, 0.88, 0.12);
            if (h < 0.18) return vec3(0.32, 0.92, 0.36);
            return vec3(1.0, 0.98, 0.96);
          }
          return vec3(0.98, 0.42, 0.68);
        }
        return mix(vec3(0.84, 0.56, 0.26), vec3(0.94, 0.76, 0.46), smoothstep(0.06, -0.04, abs(p.y))) * (0.92 + 0.12 * vnoise(p * 30.0));
      }
      vec3 fleshColor(vec3 p) {
        return vec3(0.96, 0.82, 0.52) * (0.88 + 0.22 * vnoise(p * 48.0));
      }`,
  },
  burger: {
    sound: 'soft', name: 'Cheeseburger', bounds: [[-1.02, -0.05, -1.02], [1.02, 1.18, 1.02]],
    sdf(x, y, z) {
      const r = hypot(x, z);
      const bot = sd.cylY(x, y - 0.14, z, 0.84, 0.14) - 0.03;
      const patty = sd.cylY(x, y - 0.4, z, 0.88, 0.13) + 0.015 * (noise3(x * 12, y * 12, z * 12) - 0.5);
      const cheese = sd.roundBox(x, y - 0.56, z, 0.88, 0.04, 0.88, 0.02);
      const lettuce = sd.cylY(x, y - 0.66, z, 0.9 + 0.05 * sin(atan2(z, x) * 10), 0.06);
      const top = max(sd.ellipsoid(x, y - 0.72, z, 0.88, 0.42, 0.88), 0.72 - y);
      return min(bot, patty, cheese, lettuce, top);
    },
    look: { roughness: 0.65, clearcoat: 0.1 }, bump: 0.32,
    glsl: `
      vec3 layerCol(vec3 p, bool surf) {
        if (p.y < 0.28) return surf ? vec3(0.84, 0.56, 0.24) : vec3(0.96, 0.85, 0.62);
        if (p.y < 0.53) return vec3(0.36, 0.18, 0.11) * (0.82 + 0.3 * fbm(p * 28.0));
        if (p.y < 0.61) return vec3(0.99, 0.74, 0.08);
        if (p.y < 0.72) return vec3(0.32, 0.74, 0.18) * (0.88 + 0.2 * vnoise(p * 25.0));
        if (surf && p.y > 0.86) {
          vec3 g = floor(p * 14.0), f = fract(p * 14.0) - 0.5;
          if (hash13(g) < 0.22 && length(f.xz) < 0.2) return vec3(0.98, 0.94, 0.8);
        }
        return surf ? vec3(0.84, 0.52, 0.18) : vec3(0.97, 0.88, 0.66) * (0.92 + 0.12 * vnoise(p * 40.0));
      }
      vec3 skinColor(vec3 p) { return layerCol(p, true); }
      vec3 fleshColor(vec3 p) { return layerCol(p, false); }`,
  },
  bedrock: {
    sound: 'stone', name: 'Bedrock block', unbreakable: true, bounds: [[-0.86, -0.04, -0.86], [0.86, 1.56, 0.86]],
    sdf: (x, y, z) => sd.roundBox(x, y - 0.76, z, 0.76, 0.76, 0.76, 0.03),
    look: { roughness: 0.88, clearcoat: 0, flatShading: true }, bump: 0.55,
    glsl: `
      vec3 pixelStone(vec3 p) {
        vec3 cell = floor(p * 10.5);
        float h = hash13(cell);
        float c = h < 0.22 ? 0.08 : (h < 0.48 ? 0.2 : (h < 0.78 ? 0.34 : 0.48));
        return vec3(c, c * 0.99, c * 1.03) * (0.9 + 0.18 * vnoise(p * 42.0));
      }
      vec3 skinColor(vec3 p) { return pixelStone(p); }
      vec3 fleshColor(vec3 p) {
        float core = length(p - vec3(0.0, 0.76, 0.0));
        vec3 base = pixelStone(p * 1.2);
        return mix(base, vec3(0.18, 0.92, 1.0), smoothstep(0.28, 0.12, core) * 0.35);
      }`,
  },
  meteorite: {
    sound: 'rocky_planet', name: 'Meteorite', reaction: 'starry', bounds: [[-1.25, -0.85, -1.05], [1.25, 0.85, 1.05]],
    sdf(x, y, z) {
      const pit = 0.08 * (noise3(x * 3.8 + 1, y * 3.8, z * 3.8 + 2) - 0.5) + 0.035 * (noise3(x * 11, y * 11, z * 11) - 0.5);
      return sd.ellipsoid(x, y, z, 1.08, 0.68, 0.84) + pit;
    },
    look: { roughness: 0.78, clearcoat: 0.08 }, bump: 0.5,
    glsl: `
      vec3 skinColor(vec3 p) {
        vec3 c = mix(vec3(0.11, 0.1, 0.12), vec3(0.26, 0.22, 0.2), fbm(p * 5.0));
        return mix(c, vec3(0.46, 0.25, 0.12), smoothstep(0.62, 0.75, fbm(p * 9.0 + 3.0)) * 0.55);
      }
      vec3 fleshColor(vec3 p) {
        float w = abs(sin((p.x + p.y) * 28.0)) * abs(sin((p.y - p.z) * 24.0));
        vec3 iron = mix(vec3(0.56, 0.58, 0.62), vec3(0.84, 0.86, 0.9), smoothstep(0.2, 0.8, w));
        vec3 g = floor(p * 7.5), f = fract(p * 7.5) - 0.5;
        if (hash13(g) < 0.36 && length(f) < 0.34) return mix(vec3(0.95, 0.68, 0.08), vec3(0.58, 0.86, 0.12), hash13(g + 5.0));
        return iron;
      }`,
  },
  gold_bar: {
    sound: 'stone', name: '24K Gold bar', reaction: 'starry', bounds: [[-1.22, -0.04, -0.68], [1.22, 0.58, 0.68]],
    sdf(x, y, z) {
      const t = clamp(y / 0.5, 0, 1);
      return sd.roundBox(x, y - 0.25, z, 1.12 - 0.16 * t, 0.25, 0.56 - 0.1 * t, 0.04);
    },
    look: { roughness: 0.18, clearcoat: 0.75, envMapIntensity: 2.2 }, bump: 0.05,
    glsl: `
      vec3 goldCol(vec3 p) { return mix(vec3(0.92, 0.68, 0.12), vec3(1.0, 0.88, 0.34), 0.5 + 0.5 * vnoise(p * 12.0)); }
      vec3 skinColor(vec3 p) { return goldCol(p); }
      vec3 fleshColor(vec3 p) { return goldCol(p * 1.5) * 1.04; }`,
  },
  rubiks_cube: {
    sound: 'snap', name: "Rubik's cube", bounds: [[-0.86, -0.04, -0.86], [0.86, 1.56, 0.86]],
    sdf: (x, y, z) => sd.roundBox(x, y - 0.76, z, 0.76, 0.76, 0.76, 0.05),
    look: { roughness: 0.22, clearcoat: 0.7 }, bump: 0.06,
    glsl: `
      vec3 skinColor(vec3 p) {
        vec3 q = p - vec3(0.0, 0.76, 0.0), a = abs(q);
        vec3 g = abs(fract((q + 0.76) / 0.5066) - 0.5);
        if (max(g.x, max(g.y, g.z)) > 0.44) return vec3(0.06, 0.06, 0.07);
        if (a.y >= a.x && a.y >= a.z) return q.y > 0.0 ? vec3(0.98, 0.98, 0.98) : vec3(0.98, 0.86, 0.08);
        if (a.x >= a.y && a.x >= a.z) return q.x > 0.0 ? vec3(0.92, 0.14, 0.12) : vec3(0.98, 0.48, 0.06);
        return q.z > 0.0 ? vec3(0.1, 0.42, 0.92) : vec3(0.12, 0.72, 0.26);
      }
      vec3 fleshColor(vec3 p) {
        vec3 q = p - vec3(0.0, 0.76, 0.0);
        if (length(q) < 0.34) return vec3(0.92, 0.92, 0.94);
        if (min(abs(q.x), min(abs(q.y), abs(q.z))) < 0.06) return vec3(0.75, 0.77, 0.8);
        return vec3(0.14, 0.14, 0.16);
      }`,
  },
  nokia: {
    sound: 'stone', name: 'Retro brick phone', unbreakable: true, bounds: [[-1.12, -0.04, -0.58], [1.12, 0.38, 0.58]],
    sdf: (x, y, z) => sd.roundBox(x, y - 0.18, z, 1.04, 0.17, 0.46, 0.08),
    look: { roughness: 0.35, clearcoat: 0.4 }, bump: 0.08,
    glsl: `
      vec3 skinColor(vec3 p) {
        if (p.y > 0.31) {
          if (p.x > 0.12 && p.x < 0.72 && abs(p.z) < 0.28) return vec3(0.56, 0.68, 0.44);
          if (p.x > -0.82 && p.x < -0.02 && abs(p.z) < 0.32) {
            vec2 k = abs(fract(vec2(p.x * 5.0, p.z * 4.5)) - 0.5);
            return max(k.x, k.y) < 0.34 ? vec3(0.84, 0.87, 0.92) : vec3(0.16, 0.22, 0.38);
          }
        }
        return vec3(0.14, 0.21, 0.38) * (0.95 + 0.06 * vnoise(p * 30.0));
      }
      vec3 fleshColor(vec3 p) {
        if (abs(p.y - 0.18) < 0.045) {
          float trace = smoothstep(0.42, 0.48, abs(fract(p.x * 16.0) - 0.5)) + smoothstep(0.42, 0.48, abs(fract(p.z * 16.0) - 0.5));
          return mix(vec3(0.08, 0.46, 0.2), vec3(0.92, 0.74, 0.22), clamp(trace, 0.0, 1.0));
        }
        return vec3(0.22, 0.25, 0.32);
      }`,
  },
  red_cabbage: {
    sound: 'crisp', name: 'Red cabbage', bounds: [[-1.02, -0.88, -1.02], [1.02, 0.92, 1.02]],
    sdf(x, y, z) {
      const a = atan2(z, x);
      const leaf = 0.032 * sin(a * 7 + y * 3.5) + 0.018 * (noise3(x * 5, y * 5, z * 5) - 0.5);
      return sd.ellipsoid(x, y, z, 0.9, 0.78, 0.9) + leaf;
    },
    look: { roughness: 0.48, clearcoat: 0.22 }, bump: 0.3,
    glsl: `
      vec3 skinColor(vec3 p) {
        float vein = smoothstep(0.62, 0.88, fbm(p * 8.0 + vec3(0.0, p.y * 3.0, 0.0)));
        float rib = smoothstep(0.84, 0.96, abs(sin(atan(p.z, p.x) * 7.0 + p.y * 2.5)));
        vec3 base = mix(vec3(0.32, 0.06, 0.38), vec3(0.56, 0.14, 0.56), fbm(p * 4.5));
        base = mix(base, vec3(0.86, 0.78, 0.88), clamp(rib * 0.45 + vein * 0.22, 0.0, 0.65));
        if (p.y < -0.66 && length(p.xz) < 0.22) return vec3(0.92, 0.88, 0.82);
        return base;
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p.xy + vec2(0.0, 0.12));
        float a = atan(p.y + 0.12, p.x);
        float swirl = sin(r * 26.0 + a * 2.0 + fbm(p * 6.0) * 3.4);
        float w = smoothstep(0.28, 0.72, swirl);
        vec3 purple = mix(vec3(0.36, 0.07, 0.42), vec3(0.62, 0.16, 0.62), fbm(p * 9.0));
        vec3 whiteVein = vec3(0.95, 0.91, 0.95);
        vec3 col = mix(purple, whiteVein, w * 0.82);
        if (p.y < -0.25 && abs(p.x) < 0.16) col = mix(col, vec3(0.94, 0.92, 0.88), smoothstep(-0.25, -0.58, p.y));
        return col;
      }`,
  },
  butter: {
    sound: 'soft', name: 'Butter block', bounds: [[-1.18, -0.04, -0.64], [1.18, 0.68, 0.64]],
    sdf: (x, y, z) => sd.roundBox(x, y - 0.32, z, 1.06, 0.31, 0.52, 0.045),
    look: { roughness: 0.34, clearcoat: 0.38 }, bump: 0.05,
    glsl: `
      vec3 butterCol(vec3 p) {
        return mix(vec3(0.98, 0.88, 0.46), vec3(1.0, 0.94, 0.64), 0.5 + 0.5 * vnoise(p * 10.0));
      }
      vec3 skinColor(vec3 p) { return butterCol(p) * (0.97 + 0.05 * vnoise(p * 28.0)); }
      vec3 fleshColor(vec3 p) { return butterCol(p * 1.3) * 1.03; }`,
  },
  wagyu: {
    sound: 'soft', name: 'Wagyu A5 steak', reaction: 'starry', bounds: [[-1.22, -0.04, -0.86], [1.22, 0.52, 0.86]],
    sdf(x, y, z) {
      const lobe1 = sd.ellipsoid(x + 0.28, y - 0.24, z, 0.82, 0.24, 0.68);
      const lobe2 = sd.ellipsoid(x - 0.48, y - 0.24, z - 0.06, 0.62, 0.24, 0.52);
      const flat = max(min(lobe1, lobe2) - 0.04, max(y - 0.44, -y));
      return flat + 0.012 * (noise3(x * 7, y * 7, z * 7) - 0.5);
    },
    look: { roughness: 0.36, clearcoat: 0.48 }, bump: 0.16,
    glsl: `
      vec3 marbleMeat(vec3 p, bool surf) {
        vec3 q = p * vec3(4.2, 6.0, 4.2);
        float w1 = abs(sin(q.x * 3.1 + fbm(q * 2.2) * 5.2));
        float w2 = abs(sin(q.z * 3.6 + fbm(q * 2.5 + 4.1) * 5.0));
        float vein = smoothstep(0.18, 0.02, min(w1, w2));
        float fatCap = smoothstep(0.68, 0.84, length(vec2(p.x * 0.68, p.z * 1.05)));
        vec3 meat = surf
          ? mix(vec3(0.68, 0.14, 0.16), vec3(0.84, 0.22, 0.24), fbm(p * 9.0))
          : mix(vec3(0.76, 0.16, 0.19), vec3(0.9, 0.28, 0.3), fbm(p * 11.0));
        vec3 fat = vec3(0.98, 0.94, 0.89);
        return mix(meat, fat, clamp(vein * 0.88 + fatCap * 0.72, 0.0, 0.96));
      }
      vec3 skinColor(vec3 p) { return marbleMeat(p, true); }
      vec3 fleshColor(vec3 p) { return marbleMeat(p, false); }`,
  },
  mille_crepe: {
    sound: 'soft', name: 'Matcha mille-crepe', bounds: [[-0.96, -0.04, -0.96], [0.96, 1.04, 0.96]],
    sdf(x, y, z) {
      const ripple = 0.014 * sin(y * 58.0);
      return sd.cylY(x, y - 0.48, z, 0.84 + ripple, 0.48) - 0.02;
    },
    look: { roughness: 0.72, clearcoat: 0.04 }, bump: 0.24,
    glsl: `
      vec3 crepeLayers(vec3 p, bool surf) {
        if (surf && p.y > 0.93) {
          return mix(vec3(0.24, 0.48, 0.14), vec3(0.36, 0.62, 0.2), fbm(p * 24.0));
        }
        float band = fract(p.y * 19.0);
        vec3 crepe = vec3(0.38, 0.56, 0.22);
        vec3 cream = vec3(0.86, 0.94, 0.74);
        vec3 col = mix(crepe, cream, smoothstep(0.26, 0.42, band) * (1.0 - smoothstep(0.84, 0.96, band)));
        return col * (0.94 + 0.1 * vnoise(p * 36.0));
      }
      vec3 skinColor(vec3 p) { return crepeLayers(p, true); }
      vec3 fleshColor(vec3 p) { return crepeLayers(p, false); }`,
  },
  honeycomb: {
    sound: 'juicy', name: 'Fresh honeycomb', reaction: 'starry', bounds: [[-1.08, -0.04, -0.82], [1.08, 0.62, 0.82]],
    sdf: (x, y, z) => sd.roundBox(x, y - 0.28, z, 0.96, 0.27, 0.7, 0.05),
    look: { roughness: 0.24, clearcoat: 0.82 }, bump: 0.26,
    glsl: `
      float hexDist(vec2 p) {
        p = abs(p);
        return max(dot(p, normalize(vec2(1.0, 1.73205))), p.x);
      }
      float hexGrid(vec2 uv) {
        vec2 r = vec2(1.0, 1.73205), h = r * 0.5;
        vec2 a = mod(uv, r) - h, b = mod(uv - h, r) - h;
        vec2 gv = dot(a, a) < dot(b, b) ? a : b;
        return 0.5 - hexDist(gv);
      }
      vec3 combCol(vec3 p) {
        float d = hexGrid(p.xz * 7.2);
        float wall = 1.0 - smoothstep(0.05, 0.11, d);
        vec3 honey = mix(vec3(0.92, 0.54, 0.04), vec3(1.0, 0.78, 0.14), smoothstep(0.08, 0.42, d));
        vec3 wax = vec3(0.98, 0.86, 0.42);
        return mix(honey, wax, wall * 0.85) * (0.94 + 0.1 * vnoise(p * 24.0));
      }
      vec3 skinColor(vec3 p) { return combCol(p); }
      vec3 fleshColor(vec3 p) { return combCol(p) * 1.06; }`,
  },
  tanghulu: {
    sound: 'crisp', name: 'Tanghulu', bounds: [[-1.12, -0.04, -0.68], [1.12, 0.94, 0.68]],
    sdf(x, y, z) {
      const b1 = sd.ellipsoid(x + 0.54, y - 0.44, z, 0.42, 0.44, 0.42);
      const b2 = sd.ellipsoid(x, y - 0.46, z, 0.44, 0.46, 0.44);
      const b3 = sd.ellipsoid(x - 0.54, y - 0.44, z, 0.42, 0.44, 0.42);
      const glaze = min(b1, b2, b3) - 0.025;
      return glaze;
    },
    look: { roughness: 0.08, clearcoat: 1.0, envMapIntensity: 1.8 }, bump: 0.04,
    glsl: `
      vec3 skinColor(vec3 p) {
        vec3 g = floor(p * 22.0), f = fract(p * 22.0) - 0.5;
        vec3 berry = mix(vec3(0.84, 0.05, 0.1), vec3(0.98, 0.16, 0.18), 0.5 + 0.5 * vnoise(p * 12.0));
        if (hash13(g) < 0.22 && length(f) < 0.2) berry = vec3(0.98, 0.86, 0.34);
        return mix(berry, vec3(1.0, 0.96, 0.94), 0.14);
      }
      vec3 fleshColor(vec3 p) {
        float d1 = length(p - vec3(-0.54, 0.44, 0.0));
        float d2 = length(p - vec3(0.0, 0.46, 0.0));
        float d3 = length(p - vec3(0.54, 0.44, 0.0));
        float r = min(d1, min(d2, d3));
        if (r > 0.41) return vec3(0.98, 0.94, 0.86);
        if (r < 0.14) return vec3(0.99, 0.84, 0.82);
        return mix(vec3(0.94, 0.14, 0.18), vec3(0.99, 0.44, 0.46), smoothstep(0.36, 0.14, r));
      }`,
  },
};
OBJECTS.planet = OBJECTS.earth;   // old name
