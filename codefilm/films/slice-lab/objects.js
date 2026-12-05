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

export const OBJECTS = {
  watermelon: {
    name: 'Watermelon', bounds: [[-1.2, -0.76, -0.76], [1.2, 0.76, 0.76]],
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
    name: 'Kiwi', bounds: [[-1.0, -0.66, -0.66], [1.0, 0.66, 0.66]],
    sdf: (x, y, z) => sd.ellipsoid(x, y, z, 0.95, 0.62, 0.62),
    look: { roughness: 0.85 },
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(0.52, 0.38, 0.22) * (0.72 + 0.45 * fbm(p * 40.0)); }
      vec3 fleshColor(vec3 p) {
        vec3 q = p / vec3(0.95, 0.62, 0.62); float e = length(q);
        float rad = length(q.yz) / max(sqrt(max(1.0 - q.x * q.x, 0.0)), 0.05);
        vec3 c = mix(vec3(0.96, 0.94, 0.78), vec3(0.47, 0.74, 0.16), smoothstep(0.2, 0.3, rad));
        float ang = atan(q.z, q.y);
        c *= 1.0 + 0.12 * sin(ang * 34.0) * smoothstep(0.3, 0.9, rad);
        if (rad > 0.3 && rad < 0.42 && sin(ang * 26.0) > 0.55) c = vec3(0.08, 0.06, 0.04);
        return mix(c, vec3(0.45, 0.32, 0.18), smoothstep(0.965, 0.985, e));
      }`,
  },
  cheese: {
    name: 'Swiss cheese', bounds: [[-1.15, -0.05, -0.8], [1.15, 0.8, 0.8]],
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
    name: 'Layer cake', bounds: [[-1.0, -0.05, -1.0], [1.0, 0.85, 1.0]],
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
    name: 'Soap bar', bounds: [[-1.1, -0.05, -0.65], [1.1, 0.7, 0.65]],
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
    name: 'Pillar candle', bounds: [[-0.62, -0.05, -0.62], [0.62, 1.5, 0.62]],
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
    name: 'Wood log', bounds: [[-1.2, -0.6, -0.6], [1.2, 0.6, 0.6]],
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
    name: 'Granite stone', bounds: [[-1.45, -0.85, -1.05], [1.45, 0.85, 1.05]],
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
    name: 'Jelly', bounds: [[-0.95, -0.05, -0.95], [0.95, 0.85, 0.95]],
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
    name: 'Chocolate bar', bounds: [[-1.2, -0.05, -0.62], [1.2, 0.26, 0.62]],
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
    name: 'Boiled egg', bounds: [[-1.0, -0.7, -0.7], [1.0, 0.7, 0.7]],
    sdf(x, y, z) { const s = 1 + 0.13 * (x / 0.92); return sd.ellipsoid(x, y / s, z / s, 0.92, 0.62, 0.62) * min(s, 1); },
    look: { roughness: 0.25, clearcoat: 0.6 },
    glsl: `
      vec3 skinColor(vec3 p) { return vec3(0.97, 0.96, 0.92) * (0.97 + 0.04 * vnoise(p * 15.0)); }
      vec3 fleshColor(vec3 p) {
        float d = length(p - vec3(-0.06, 0.0, 0.0));
        vec3 yolk = mix(vec3(0.99, 0.7, 0.14), vec3(0.96, 0.8, 0.32), smoothstep(0.18, 0.33, d));
        return d < 0.33 ? yolk : vec3(0.99, 0.99, 0.96);
      }`,
  },
  planet: {
    name: 'Planet Earth', bounds: [[-0.85, -0.85, -0.85], [0.85, 0.85, 0.85]],
    sdf: (x, y, z) => hypot(x, y, z) - 0.8,
    look: { roughness: 0.55, clearcoat: 0.3 },
    glsl: `
      vec3 skinColor(vec3 p) {
        vec3 n = normalize(p);
        vec3 ocean = mix(vec3(0.06, 0.22, 0.52), vec3(0.12, 0.4, 0.7), fbm(n * 5.0));
        vec3 ground = mix(vec3(0.25, 0.5, 0.18), vec3(0.62, 0.52, 0.3), smoothstep(0.55, 0.7, fbm(n * 4.0 + 1.0)));
        vec3 c = fbm(n * 2.2 + 3.0) > 0.52 ? ground : ocean;
        if (abs(n.y) > 0.93 + 0.03 * fbm(n * 8.0)) c = vec3(0.95, 0.97, 1.0);
        return mix(c, vec3(1.0), smoothstep(0.6, 0.75, fbm(n * 3.5 + 9.0)) * 0.7);
      }
      vec3 fleshColor(vec3 p) {
        float r = length(p) / 0.8;
        if (r > 0.95) return vec3(0.45, 0.33, 0.22);                                      // crust
        if (r > 0.55) return mix(vec3(0.98, 0.5, 0.14), vec3(0.72, 0.18, 0.07), smoothstep(0.55, 0.95, r));   // mantle
        if (r > 0.3) return vec3(1.0, 0.74, 0.22);                                        // outer core
        return vec3(1.0, 0.96, 0.72);                                                     // inner core
      }`,
  },
  saturn: {
    name: 'Saturn', bounds: [[-1.45, -0.8, -1.45], [1.45, 0.8, 1.45]],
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
      vec3 skinColor(vec3 p) {
        if (length(p) > 0.7) return ringColor(p);
        float b = sin(p.y * 16.0 + fbm(p * 3.0) * 2.0);
        return mix(vec3(0.88, 0.78, 0.56), vec3(0.72, 0.56, 0.36), smoothstep(-0.3, 0.8, b));
      }
      vec3 fleshColor(vec3 p) {
        if (length(p) > 0.7) return ringColor(p);
        float t = length(p) / 0.6;
        return mix(vec3(1.0, 0.88, 0.5), vec3(0.85, 0.52, 0.28), t) * (t < 0.3 ? 1.15 : 1.0);
      }`,
  },
  crystal: {
    name: 'Quartz crystal', bounds: [[-1.25, -0.42, -0.42], [1.25, 0.42, 0.42]],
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
};
