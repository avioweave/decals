import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
import * as THREE from 'three';
import { createDecalLayer, createLineRuns, dashIntervals, layerGeometry, loadCatalog, offsetPolyline,
  parsePath, refMatrix, validateCatalog } from '../src/index.js';

const raw = JSON.parse(fs.readFileSync(new URL('../catalog/catalog.json', import.meta.url)));
const cat = loadCatalog(raw);

test('catalog validates and has the starter set', () => {
  assert.deepEqual(validateCatalog(raw), []);
  for (const id of ['arrow-through', 'arrow-left', 'arrow-right', 'arrow-through-left', 'arrow-uturn-left',
    'stop-bar', 'crosswalk-standard', 'crosswalk-continental', 'word-stop', 'word-only', 'isa-symbol',
    'parking-stall-line', 'bike-symbol', 'tiedown-tee', 'tiedown-anchor', 'hold-short-pattern-a', 'manhole-24',
    'water-meter-box', 'storm-grate']) assert.ok(cat.byId.has(id), id);
  for (const s of ['lane-dashed-white', 'center-double-yellow', 'taxiway-centerline', 'taxiway-edge']) {
    assert.ok(cat.line_styles[s], s);
  }
});

test('validator rejects broken entries', () => {
  const bad = structuredClone(raw);
  bad.items[0].layers[0].color = 'pink';
  bad.items[1].id = bad.items[2].id;
  bad.items[3].source = { document: 'x', where: 'y', url: '' };
  bad.items[3].approximate = false;
  const errs = validateCatalog(bad);
  assert.ok(errs.some((e) => e.includes('unknown color')));
  assert.ok(errs.some((e) => e.includes('duplicate id')));
  assert.ok(errs.some((e) => e.includes('needs a source url')));
});

test('every non-approximate item cites a url, every item a document', () => {
  for (const it of cat.items) {
    assert.ok(it.source.document && it.source.where, it.id);
    if (!it.approximate) assert.match(it.source.url, /^https:\/\//, it.id);
  }
});

test('committed catalog matches the generator', { skip: !fs.existsSync('.venv/bin/python') }, () => {
  const out = execFileSync('.venv/bin/python', ['tools/build_catalog.py', '--check'], { encoding: 'utf8' });
  assert.match(out, /up to date/);
});

test('every item layer builds geometry matching its size and area', () => {
  for (const it of cat.items) {
    it.layers.forEach((L, i) => {
      const g = layerGeometry(it, i);
      const tris = (g.index ? g.index.count : g.attributes.position.count) / 3;
      assert.ok(tris >= 1, `${it.id}/${i} triangles`);
      const bb = g.boundingBox;
      assert.ok(bb.max.x - bb.min.x <= it.size_m[0] + 0.01, `${it.id} width`);
      assert.ok(bb.max.z - bb.min.z <= it.size_m[1] + 0.01, `${it.id} length`);
      assert.ok(Math.abs(bb.max.y - bb.min.y) < 1e-6, `${it.id} flat`);
      // triangulated area equals the path area (holes handled)
      const p = g.attributes.position, idx = g.index.array;
      let area = 0;
      for (let t = 0; t < idx.length; t += 3) {
        const a = [p.getX(idx[t]), p.getZ(idx[t])], b = [p.getX(idx[t + 1]), p.getZ(idx[t + 1])],
          c = [p.getX(idx[t + 2]), p.getZ(idx[t + 2])];
        area += Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2;
      }
      assert.ok(Math.abs(area - L.area_m2) <= 0.03 * L.area_m2 + 0.002, `${it.id}/${i} area ${area} vs ${L.area_m2}`);
      // normals face up
      const n = g.attributes.normal;
      for (let k = 0; k < n.count; k++) assert.ok(n.getY(k) > 0.99, `${it.id} normal up`);
    });
  }
});

test('arrow forward axis maps to the compass bearing', () => {
  const it = cat.byId.get('arrow-through');
  const tip = new THREE.Vector3(0, 0, -it.size_m[1] / 2);       // item +y = scene -z
  for (const [bearing, ex, ez] of [[0, 0, -1], [90, 1, 0], [180, 0, 1], [270, -1, 0]]) {
    const m = refMatrix(it, { x: 0, z: 0, rotation_deg: bearing }, null, 0);
    const v = tip.clone().applyMatrix4(m).normalize();
    assert.ok(Math.abs(v.x - ex) < 1e-6 && Math.abs(v.z - ez) < 1e-6, `bearing ${bearing}: ${v.x},${v.z}`);
  }
});

test('instancing: one batch per material/color, instance counts add up', () => {
  const refs = [];
  for (let k = 0; k < 500; k++) {
    const it = cat.items[k % cat.items.length];
    refs.push({ catalog_id: it.id, x: (k % 25) * 6, z: Math.floor(k / 25) * 6, rotation_deg: k * 7 });
  }
  refs.push({ catalog_id: 'no-such-item', x: 0, z: 0 });
  refs.push({ catalog_id: 'tiedown-tee', x: 1, z: 1, variant: 'white' });
  const layer = createDecalLayer(cat, refs, { heightAt: (x, z) => 0.01 * x + 0.02 * z });
  const st = layer.userData.stats;
  assert.equal(st.instances, 501);
  assert.equal(st.skipped, 1);
  const keys = new Set();
  for (const it of cat.items) for (const L of it.layers) keys.add(`${L.material}|${L.color}`);
  keys.add('paint|mutcd_white');
  assert.equal(st.batches, keys.size);
  assert.equal(layer.children.length, st.batches);
  assert.ok(layer.children.every((c) => c.isBatchedMesh));
  const layerCount = refs.reduce((s, r) => s + (cat.byId.get(r.catalog_id)?.layers.length || 0), 0);
  assert.equal(Object.values(st.perBatch).reduce((a, b) => a + b, 0), layerCount);
  assert.ok(st.perBatch['paint|mutcd_white'] > 0);
});

test('decals follow a sloped ground', () => {
  const it = cat.byId.get('manhole-24');
  const m = refMatrix(it, { x: 10, z: 0, rotation_deg: 0 }, (x) => 0.1 * x, 0.02);
  const p = new THREE.Vector3().setFromMatrixPosition(m);
  assert.ok(Math.abs(p.y - 1.02) < 1e-6);
  const up = new THREE.Vector3(0, 1, 0).applyQuaternion(new THREE.Quaternion().setFromRotationMatrix(m));
  assert.ok(up.x < -0.09, 'tilted toward the slope');
});

test('line runs: dash pattern, double lines and offsets', () => {
  assert.equal(dashIntervals(120 * 0.3048, [10 * 0.3048, 30 * 0.3048]).length, 3);
  assert.deepEqual(dashIntervals(5, null), [[0, 5]]);
  const off = offsetPolyline([[0, 0], [0, -10]], 2);           // heading north, offset right = east
  assert.ok(Math.abs(off[0][0] - 2) < 1e-9);
  const runs = [
    { style: 'lane-dashed-white', points: [[0, 0], [0, -121.92]] },
    { style: 'center-double-yellow', points: [[5, 0], [5, -50], [20, -90]] },
    { style: 'taxiway-edge', points: [[30, 0], [30, -40]], offset_m: 3 },
  ];
  const g = createLineRuns(cat, runs);
  assert.equal(g.userData.stats.runs, 3);
  assert.equal(g.userData.stats.dashes, 10 + 2 + 2);   // 400 ft at 10 ft on / 30 ft off = 10 dashes
  assert.equal(g.userData.stats.drawCalls, 3);
});

test('path parser round trip', () => {
  const rings = parsePath('M0 0 L1 0 L1 1 Z M0.2 0.2 L0.2 0.4 L0.4 0.4 Z');
  assert.equal(rings.length, 2);
  assert.deepEqual(rings[0][1], [1, 0]);
});
