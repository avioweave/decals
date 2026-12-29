// Procedural textures (generated in code, zero downloads, no third-party texture licenses).
import * as THREE from 'three';

function hash(x, y, s) {
  let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

function valueNoise(x, y, seed) {
  const xi = Math.floor(x), yi = Math.floor(y);
  const xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi, seed), b = hash(xi + 1, yi, seed), c = hash(xi, yi + 1, seed), d = hash(xi + 1, yi + 1, seed);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}

function fbm(x, y, seed, oct = 4) {
  let s = 0, amp = 0.5, f = 1;
  for (let i = 0; i < oct; i++) { s += amp * valueNoise(x * f, y * f, seed + i); amp *= 0.5; f *= 2; }
  return s;
}

const cache = new Map();

function dataTex(key, size, fill, opts = {}) {
  if (cache.has(key)) return cache.get(key);
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) fill(x, y, data, (y * size + x) * 4);
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  if (opts.srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  cache.set(key, t);
  return t;
}

/**
 * Paint wear: alpha (G channel, used as alphaMap) drops in blotches and streaks; R = roughness variation.
 * `wear` 0..1 sets how much paint is gone. Repeats every 4 m (world-space UVs on decals are in meters / 4).
 */
export function wearTexture(wear = 0.45, size = 256) {
  return dataTex(`wear:${wear}:${size}`, size, (x, y, d, i) => {
    const u = x / size * 8, v = y / size * 8;
    const n = fbm(u, v, 11);
    const streak = fbm(u * 0.25, v * 6, 23);           // tire streaks along the travel direction
    const grain = hash(x, y, 5);
    const keep = n * 0.7 + streak * 0.3 + (grain - 0.5) * 0.18;
    const a = Math.max(0, Math.min(1, (keep - wear * 0.75) * 4 + 0.2));
    d[i] = 150 + grain * 80; d[i + 1] = a * 255; d[i + 2] = 255; d[i + 3] = 255;
  });
}

/** Normal map for cast iron covers: raised diamond tread ('diamond') or long slots ('slots'). */
export function ironNormalTexture(pattern = 'diamond', size = 256) {
  const h = new Float32Array(size * size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let v;
      if (pattern === 'slots') {
        const fx = (x / size * 8) % 1;
        v = fx > 0.18 && fx < 0.82 ? 1 : 0;                                // bars between slots
        v *= ((y / size * 2) % 1) > 0.06 ? 1 : 0.4;
      } else {
        const u = x / size * 12, w = y / size * 12;
        const a = Math.abs(((u + w) % 2) - 1), b = Math.abs(((u - w + 100) % 2) - 1);
        v = Math.max(0, 1 - Math.min(a, b) * 6);                            // thin raised diamond ridges
      }
      h[y * size + x] = v + (hash(x, y, 9) - 0.5) * 0.08;
    }
  }
  return dataTex(`iron:${pattern}:${size}`, size, (x, y, d, i) => {
    const at = (xx, yy) => h[((yy + size) % size) * size + ((xx + size) % size)];
    const dx = (at(x + 1, y) - at(x - 1, y)) * 2, dy = (at(x, y + 1) - at(x, y - 1)) * 2;
    const len = Math.hypot(dx, dy, 1);
    d[i] = (-dx / len * 0.5 + 0.5) * 255; d[i + 1] = (dy / len * 0.5 + 0.5) * 255; d[i + 2] = (1 / len * 0.5 + 0.5) * 255;
    d[i + 3] = 255;
  });
}

/** Rust and grime for iron (sRGB color map, multiplied with the material color). */
export function ironColorTexture(size = 128) {
  return dataTex(`ironcol:${size}`, size, (x, y, d, i) => {
    const n = fbm(x / size * 6, y / size * 6, 31);
    const rust = Math.max(0, n - 0.55) * 2.2;
    d[i] = 200 + rust * 55; d[i + 1] = 200 - rust * 30; d[i + 2] = 200 - rust * 70; d[i + 3] = 255;
  }, { srgb: true });
}

/** Asphalt ground for the demo page. */
export function asphaltTexture(size = 256) {
  return dataTex(`asphalt:${size}`, size, (x, y, d, i) => {
    const n = fbm(x / size * 16, y / size * 16, 3) * 0.6 + hash(x, y, 1) * 0.4;
    const g = 52 + n * 40;
    d[i] = g; d[i + 1] = g; d[i + 2] = g + 2; d[i + 3] = 255;
  }, { srgb: true });
}
