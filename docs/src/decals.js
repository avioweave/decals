import { paintGeometry } from './edges.js';
// Catalog shapes -> flat three.js geometry, and the instanced decal layer.
import * as THREE from 'three';
import { parsePath, ringArea } from './catalog.js';
import { MaterialLibrary } from './materials.js';

const geomCache = new WeakMap();

function pointInRing(p, r) {
  let inside = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, yi] = r[i], [xj, yj] = r[j];
    if ((yi > p[1]) !== (yj > p[1]) && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** Rings (CCW outers, CW holes) -> THREE.Shape list with holes attached to their containing outer. */
export function ringsToShapes(rings) {
  // Use the smallest enclosing shell, so counters inside shield digits survive.
  const outers = rings.filter((r) => ringArea(r) > 0).sort((a, b) => ringArea(a) - ringArea(b));
  const holes = rings.filter((r) => ringArea(r) <= 0);
  const shapes = outers.map((r) => new THREE.Shape(r.map(([x, y]) => new THREE.Vector2(x, y))));
  for (const h of holes) {
    const k = outers.findIndex((o) => pointInRing(h[0], o));
    if (k >= 0) shapes[k].holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))));
  }
  return shapes;
}

/**
 * Flat geometry of one item layer in the XZ plane (y up): catalog x -> +x, catalog y (forward) -> -z.
 * UVs are world meters / 4 so the wear texture repeats every 4 m regardless of item size.
 */
export function layerGeometry(item, layerIndex = 0) {
  let perItem = geomCache.get(item);
  if (!perItem) { perItem = new Map(); geomCache.set(item, perItem); }
  if (perItem.has(layerIndex)) return perItem.get(layerIndex);
  const shapes = ringsToShapes(parsePath(item.layers[layerIndex].path));
  const g = new THREE.ShapeGeometry(shapes, 1);
  g.rotateX(-Math.PI / 2);                        // shape y -> -z, normal +y
  const pos = g.attributes.position;
  const uv = g.attributes.uv;
  for (let i = 0; i < pos.count; i++) uv.setXY(i, pos.getX(i) / 4, -pos.getZ(i) / 4);
  g.computeBoundingBox();
  g.computeBoundingSphere();
  perItem.set(layerIndex, g);
  return g;
}

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0), _n = new THREE.Vector3(), _yaw = new THREE.Quaternion();

/**
 * Instance transform for a reference. Positions: {x, z} in the scene's ground frame (x east, z = -north), or
 * {e, n}. rotation_deg = compass bearing of the item's forward (+y) axis. heightAt(x, z) gives ground height; the
 * decal is tilted to the ground plane fitted through three samples around it.
 */
export function refMatrix(item, ref, heightAt, lift = 0.02, out = new THREE.Matrix4()) {
  const x = ref.x ?? ref.e ?? 0;
  const z = ref.z ?? (ref.n != null ? -ref.n : 0);
  const variant = ref.variant ? (item.variants || []).find((v) => v.id === ref.variant) : null;
  const sc = (ref.scale ?? 1) * (variant?.scale ?? 1);
  const sx = sc * (ref.stretch_x ?? 1) * (variant?.scale_x ?? 1);
  const sy = sc * (ref.stretch_y ?? 1) * (variant?.scale_y ?? 1);
  const th = THREE.MathUtils.degToRad(ref.rotation_deg ?? 0);
  _yaw.setFromAxisAngle(_up, -th);
  let y = 0;
  _q.copy(_yaw);
  if (heightAt) {
    const r = Math.max(0.5, 0.5 * Math.max(...item.size_m) * sc);
    const h0 = heightAt(x, z), hx = heightAt(x + r, z), hz = heightAt(x, z + r);
    y = h0;
    _n.set(-(hx - h0) / r, 1, -(hz - h0) / r).normalize();
    _q.setFromUnitVectors(_up, _n).multiply(_yaw);
  }
  _p.set(x, y + lift, z);
  _s.set(sx, 1, sy);
  return out.compose(_p, _q, _s);
}

/**
 * Build an instanced decal layer: one THREE.BatchedMesh (one draw call) per (material, color) pair.
 * refs: [{catalog_id, x, z | e, n, rotation_deg, scale, variant, color}] (color overrides the layer-0 color,
 * e.g. a white tiedown). Returns a THREE.Group with userData.stats {instances, drawCalls, batches, skipped}.
 */
export function createDecalLayer(catalog, refs, opts = {}) {
  const mats = opts.materials || new MaterialLibrary(catalog, opts.materialOptions);
  const heightAt = opts.heightAt || null;
  const lift = opts.lift ?? 0.0005;
  const groups = new Map();      // matKey -> {material, color, parts: [{geom, matrix}]}
  let skipped = 0, instances = 0;
  const raised = new Map();
  for (const ref of refs) {
    const item = catalog.byId.get(ref.catalog_id);
    if (!item) { skipped++; continue; }
    const variant = ref.variant ? (item.variants || []).find((v) => v.id === ref.variant) : null;
    const m = refMatrix(item, ref, heightAt, lift, new THREE.Matrix4());
    item.layers.forEach((L, i) => {
      const color = i === 0 ? (ref.color || variant?.color || L.color) : L.color;
      const k = mats.key(L.material, color);
      if (!groups.has(k)) groups.set(k, { material: L.material, color, parts: [] });
      // later layers sit a hair higher so stacked layers (blue square, white symbol) never z-fight
      const mm = i ? m.clone().multiply(_m.makeTranslation(0, 0.00032 * i, 0)) : m;
      let geom = layerGeometry(item, i);
      const preset=catalog.materials[L.material];
      if (mats.edges && preset.kind === 'paint') {
        if (!raised.has(L)) raised.set(L,paintGeometry(geom,L,mats.edges,
          Math.max(0,opts.thicknessMM ?? preset.thickness_mm ?? 1.2)/1000));
        geom=raised.get(L);
      }
      groups.get(k).parts.push({ geom, matrix: mm });
    });
    instances++;
  }
  const root = new THREE.Group();
  root.name = 'decals';
  for (const [k, g] of groups) {
    const uniq = [...new Set(g.parts.map((p) => p.geom))];
    const vCount = uniq.reduce((s, x) => s + x.attributes.position.count, 0);
    const iCount = uniq.reduce((s, x) => s + (x.index ? x.index.count : x.attributes.position.count), 0);
    const bm = new THREE.BatchedMesh(g.parts.length, vCount, iCount, mats.get(g.material, g.color));
    const ids = new Map(uniq.map((x) => [x, bm.addGeometry(x)]));
    for (const p of g.parts) {
      const id = bm.addInstance(ids.get(p.geom));
      bm.setMatrixAt(id, p.matrix);
    }
    bm.name = `decals:${k}`;
    bm.receiveShadow = true;
    bm.computeBoundingBox();
    bm.computeBoundingSphere();
    root.add(bm);
  }
  root.userData.stats = { instances, batches: groups.size, drawCalls: groups.size, skipped,
    perBatch: Object.fromEntries([...groups].map(([k, g]) => [k, g.parts.length])) };
  root.userData.materials = mats;
  return root;
}
