import * as THREE from 'three';
import { OrbitControls } from 'three/addons/OrbitControls.js';
import { asphaltTexture, createDecalLayer, createLineRuns, fetchCatalog, MaterialLibrary } from '../src/index.js';

const el = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
renderer.shadowMap.enabled = true;
el.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 2000);
const controls = new OrbitControls(camera, renderer.domElement);
const cat = await fetchCatalog('../catalog/catalog.json');

// ground: a 64 x 48 m slab of asphalt with a gentle roll, so decals have to follow it
const heightAt = (x, z) => 0.15 * Math.sin(x * 0.08) + 0.1 * Math.cos(z * 0.11);
const groundGeo = new THREE.PlaneGeometry(64, 48, 128, 96).rotateX(-Math.PI / 2);
const gp = groundGeo.attributes.position;
for (let i = 0; i < gp.count; i++) gp.setY(i, heightAt(gp.getX(i), gp.getZ(i)));
groundGeo.computeVertexNormals();
const tex = asphaltTexture(); tex.repeat.set(16, 12);
const groundMat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.92 });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.receiveShadow = true;
scene.add(ground);

const hemi = new THREE.HemisphereLight(0xcfe3ff, 0x3a3630, 1.0);
const sun = new THREE.DirectionalLight(0xfff2dc, 2.4);
sun.castShadow = true;
scene.add(hemi, sun);
const lamps = [];
for (const [x, z] of [[-20, -12], [0, -12], [20, -12], [-20, 12], [0, 12], [20, 12]]) {
  const l = new THREE.PointLight(0xffc887, 0, 40, 1.6);
  l.position.set(x, 7, z);
  lamps.push(l); scene.add(l);
}

// layout: every item in a grid, each with its catalog-forward axis pointing north (-z)
const refs = [];
const cols = 7, dx = 8.5, dz = 9;
cat.items.forEach((it, k) => {
  const x = (k % cols - (cols - 1) / 2) * dx;
  const z = (Math.floor(k / cols) - 1.5) * dz;
  refs.push({ catalog_id: it.id, x, z, rotation_deg: 0 });
});
refs.push({ catalog_id: 'tiedown-tee', x: 26, z: 18, rotation_deg: 30, variant: 'white' });
const runs = [
  { style: 'lane-dashed-white', points: [[-31, -21], [31, -21]] },
  { style: 'center-double-yellow', points: [[-31, -19], [31, -19]] },
  { style: 'edge-solid-white', points: [[-31, -23.2], [31, -23.2]] },
  { style: 'taxiway-centerline', points: [[-31, 21], [-10, 21], [5, 19], [31, 19]] },
  { style: 'taxiway-edge', points: [[-31, 23], [31, 23]] },
];

let opts = { wet: 0, wear: 0, hour: 14 };
let layer, lines, mats;
function rebuild() {
  if (layer) { scene.remove(layer, lines); mats.dispose(); }
  mats = new MaterialLibrary(cat, { wet: opts.wet, wear: opts.wear || null });
  layer = createDecalLayer(cat, refs, { heightAt, materials: mats });
  lines = createLineRuns(cat, runs, { heightAt, materials: mats });
  scene.add(layer, lines);
  groundMat.roughness = 0.92 - 0.6 * opts.wet;
  groundMat.color.setScalar(1 - 0.3 * opts.wet);
}

function setHour(h) {
  opts.hour = h;
  const day = Math.max(0, Math.sin(((h - 6) / 12) * Math.PI));
  const a = ((h - 6) / 12) * Math.PI;
  sun.position.set(Math.cos(a) * 60, Math.max(2, Math.sin(a) * 60), 25);
  sun.intensity = 2.6 * day;
  hemi.intensity = 0.12 + 0.95 * day;
  for (const l of lamps) l.intensity = day < 0.15 ? 220 : 0;
  scene.background = new THREE.Color().setHSL(0.6, 0.45, 0.04 + 0.5 * day);
}

// close-up views aim at the items of one category (positions come from the layout above)
function centroid(filter) {
  const rs = refs.filter((r) => filter(cat.byId.get(r.catalog_id)));
  return [rs.reduce((s, r) => s + r.x, 0) / rs.length, rs.reduce((s, r) => s + r.z, 0) / rs.length, rs.length];
}
const views = {
  overview: () => [[0, 46, 40], [0, 0, 0]],
  arrows: () => { const [x, z] = centroid((it) => it.id.startsWith('arrow')); return [[x, 12, z + 13], [x, 0, z]]; },
  words: () => { const [x, z] = centroid((it) => it.tags.includes('word')); return [[x, 10, z + 10], [x, 0, z]]; },
  airport: () => { const [x, z] = centroid((it) => it.category === 'airport'); return [[x, 10, z + 12], [x, 0, z]]; },
  utility: () => { const [x, z] = centroid((it) => it.category === 'utility'); return [[x, 6, z + 8], [x, 0, z]]; },
  lines: () => [[0, 9, -10], [0, 0, -21]],
};
function look(name) {
  const [p, t] = (views[name] || views.overview)();
  camera.position.set(...p); controls.target.set(...t); controls.update();
}

/** Pixels that change when the decals and lines are hidden: proves they are actually drawn in this view. */
function decalPixels() {
  const gl = renderer.getContext(); const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
  const read = () => { render(); const b = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; };
  const on = read();
  layer.visible = lines.visible = false;
  const off = read();
  layer.visible = lines.visible = true;
  let n = 0;
  for (let i = 0; i < on.length; i += 4) if (Math.abs(on[i] - off[i]) + Math.abs(on[i + 1] - off[i + 1]) + Math.abs(on[i + 2] - off[i + 2]) > 24) n++;
  render();
  return { changed: n, share: n / (w * h) };
}

function resize() {
  const w = el.clientWidth, h = el.clientHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(el);

let paused = false;
function render() { renderer.render(scene, camera); }
function loop() { if (!paused) { controls.update(); render(); } requestAnimationFrame(loop); }

document.getElementById('hour').oninput = (e) => setHour(+e.target.value);
document.getElementById('wet').onchange = (e) => { opts.wet = e.target.checked ? 1 : 0; rebuild(); };
document.getElementById('wear').oninput = (e) => { opts.wear = +e.target.value; rebuild(); };
document.getElementById('items').innerHTML = cat.items.map((it) =>
  `<li><code>${it.id}</code> ${it.size_m[0].toFixed(2)} x ${it.size_m[1].toFixed(2)} m${it.approximate ? ' (approx.)' : ''}</li>`).join('');

rebuild(); setHour(14); resize(); look('overview');
function info() {
  renderer.info.reset(); render();
  return { decals: layer.userData.stats, lines: lines.userData.stats,
    calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
}
document.getElementById('stats').textContent = JSON.stringify(info().decals, null, 0);
window.demo = {
  renderer, scene, camera, cat, render, look, info, decalPixels, views: Object.keys(views),
  pause() { paused = true; }, resume() { paused = false; },
  set(o) { Object.assign(opts, o); rebuild(); setHour(opts.hour); },
  gpu() { const gl = renderer.getContext(); const e = gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown'; },
};
requestAnimationFrame(loop);
