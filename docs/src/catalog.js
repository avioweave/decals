// Catalog loading, validation and path parsing (mirrors avioweave_decals/catalog.py).

export const CATEGORIES = ['marking', 'parking', 'airport', 'utility'];
const ID_RE = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const PATH_RE = /^(M-?[0-9.]+ -?[0-9.]+( L-?[0-9.]+ -?[0-9.]+)+ Z ?)+$/;

/** SVG path (M/L/Z only) -> array of rings, each an array of [x, y] in meters. */
export function parsePath(d) {
  return d.split('Z').map((s) => s.trim()).filter(Boolean).map((part) => {
    const n = part.match(/-?[0-9.]+(?:e-?[0-9]+)?/g).map(Number);
    const ring = [];
    for (let i = 0; i + 1 < n.length; i += 2) ring.push([n[i], n[i + 1]]);
    return ring;
  });
}

export function ringArea(r) {
  let a = 0;
  for (let i = 0; i < r.length; i++) {
    const [x0, y0] = r[i]; const [x1, y1] = r[(i + 1) % r.length];
    a += x0 * y1 - x1 * y0;
  }
  return a / 2;
}

/** Returns a list of problems; an empty list means the catalog is valid. */
export function validateCatalog(cat) {
  const errs = [];
  for (const k of ['catalog', 'version', 'units', 'colors', 'materials', 'line_styles', 'items']) {
    if (!(k in cat)) errs.push(`missing top-level key ${k}`);
  }
  if (errs.length) return errs;
  if (cat.units !== 'meters') errs.push('units must be meters');
  const seen = new Set();
  for (const it of cat.items) {
    const id = it.id ?? '?';
    if (!ID_RE.test(id)) errs.push(`${id}: bad id`);
    if (seen.has(id)) errs.push(`${id}: duplicate id`);
    seen.add(id);
    for (const k of ['name', 'category', 'size_m', 'source', 'default_color', 'material', 'layers', 'approximate']) {
      if (!(k in it)) errs.push(`${id}: missing ${k}`);
    }
    if (!CATEGORIES.includes(it.category)) errs.push(`${id}: unknown category ${it.category}`);
    const src = it.source || {};
    if (!src.document || !src.where) errs.push(`${id}: source needs document and where`);
    if (!src.url && !it.approximate) errs.push(`${id}: a non-approximate item needs a source url`);
    const [w, h] = it.size_m || [0, 0];
    if (!(w >= 0.05 && w <= 20 && h >= 0.05 && h <= 20)) errs.push(`${id}: size_m out of range`);
    if (!it.layers?.length) errs.push(`${id}: no layers`);
    if (![0, 1, 2, 4].includes(it.symmetry ?? 1)) errs.push(`${id}: symmetry must be 0, 1, 2 or 4`);
    for (const L of it.layers || []) {
      if (!cat.colors[L.color]) errs.push(`${id}: unknown color ${L.color}`);
      if (!cat.materials[L.material]) errs.push(`${id}: unknown material ${L.material}`);
      if (!PATH_RE.test((L.path || '') + ' ')) { errs.push(`${id}: path must be M/L/Z polygons`); continue; }
      const rings = parsePath(L.path);
      const xs = rings.flat().map((p) => p[0]); const ys = rings.flat().map((p) => p[1]);
      if (Math.max(...xs) - Math.min(...xs) > w + 0.005 || Math.max(...ys) - Math.min(...ys) > h + 0.005) {
        errs.push(`${id}: layer exceeds size_m`);
      }
      const area = Math.abs(rings.reduce((s, r) => s + ringArea(r), 0));
      if (Math.abs(area - L.area_m2) > 0.02 * Math.max(area, 0.01)) errs.push(`${id}: area_m2 mismatch`);
    }
  }
  for (const [k, ls] of Object.entries(cat.line_styles)) {
    if (!cat.colors[ls.color]) errs.push(`line style ${k}: unknown color`);
    if (!(ls.width_m >= 0.05 && ls.width_m <= 1.0)) errs.push(`line style ${k}: width out of range`);
    if (!ls.source) errs.push(`line style ${k}: missing source`);
  }
  return errs;
}

/** Validate and index a parsed catalog.json. Throws on an invalid catalog. */
export function loadCatalog(json) {
  const errs = validateCatalog(json);
  if (errs.length) throw new Error('invalid catalog: ' + errs.slice(0, 5).join('; '));
  const byId = new Map(json.items.map((it) => [it.id, it]));
  return { ...json, byId };
}

/** Fetch and load a catalog in the browser. */
export async function fetchCatalog(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`catalog fetch failed: ${r.status}`);
  return loadCatalog(await r.json());
}
