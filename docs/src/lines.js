// Parametric line runs (lane lines, center lines, taxiway lines) drawn along a polyline, merged per material.
import * as THREE from 'three';
import { MaterialLibrary } from './materials.js';

/** Offset a polyline [[x, z], ...] sideways by d meters (+ = to the right of travel). */
export function offsetPolyline(pts, d) {
  if (!d) return pts.map((p) => [...p]);
  const out = [];
  for (let i = 0; i < pts.length; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
    let tx = b[0] - a[0], tz = b[1] - a[1];
    const l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l;
    // travel direction (tx, tz) in x-east / z-south frame; right-hand normal = (-tz, tx)
    out.push([pts[i][0] - tz * d, pts[i][1] + tx * d]);
  }
  return out;
}

/** Split a polyline into [start, end] arclength intervals following a dash pattern (null = solid). */
export function dashIntervals(length, pattern, phase = 0) {
  if (!pattern) return [[0, length]];
  const [on, off] = pattern;
  const period = on + off;
  const res = [];
  let s = -(((phase % period) + period) % period);
  for (; s < length; s += period) {
    const a = Math.max(0, s), b = Math.min(length, s + on);
    if (b - a > 0.05) res.push([a, b]);
  }
  return res;
}

function resample(pts, a, b) {
  // points of the sub-polyline between arclengths a and b
  const out = [];
  let s = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const p = pts[i], q = pts[i + 1];
    const l = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const s1 = s + l;
    const lerp = (t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
    if (s1 >= a && s <= b) {
      if (!out.length) out.push(lerp(Math.max(0, (a - s) / (l || 1))));
      if (s1 <= b) out.push([q[0], q[1]]);
      else { out.push(lerp((b - s) / (l || 1))); break; }
    }
    s = s1;
  }
  return out;
}

function polylineLength(pts) {
  let s = 0;
  for (let i = 1; i < pts.length; i++) s += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  return s;
}

function ribbon(pts, width, heightAt, lift, pos, idx, uvs, edges, normals, thickness) {
  const half = width / 2;
  const base = pos.length / 3;
  const L = offsetPolyline(pts, -half), R = offsetPolyline(pts, half);
  const length=polylineLength(pts);
  let s = 0;
  for (let i = 0; i < pts.length; i++) {
    if (i) s += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    for (const [x, z] of [L[i], R[i]]) {
      const y = (heightAt ? heightAt(x, z) : 0) + lift;
      normals.push(0,1,0);
      pos.push(x, y + thickness, z);
    }
    edges.push(-half,s,half,length, half,s,half,length);
    uvs.push(0, s / 4, width / 4, s / 4);
  }
  for (let i = 0; i < pts.length - 1; i++) {
    const a = base + 2 * i;
    idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);       // counter-clockwise seen from above (normal +y)
  }
  // Duplicate the perimeter vertices so the vertical faces have their own normals.
  if (thickness>0) {
    function wall(a,b){
      const j=pos.length/3,dx=pos[b*3]-pos[a*3],dz=pos[b*3+2]-pos[a*3+2];
      const len=Math.hypot(dx,dz);
      if(len<1e-7)return;
      for(const dy of [-thickness,0])for(const p of [a,b]){
        pos.push(pos[3*p],pos[3*p+1]+dy,pos[3*p+2]);
        normals.push(-dz/len,0,dx/len);
        uvs.push(uvs[2*p],uvs[2*p+1]);
        edges.push(...edges.slice(4*p,4*p+4));
      }
      idx.push(j,j+1,j+2,j+2,j+1,j+3);
    }
    const end=base+2*(pts.length-1);
    wall(base,base+1);wall(end+1,end);
    for(let i=base;i<end;i+=2){wall(i+2,i);wall(i+1,i+3);}
  }
}

/**
 * runs: [{style, points: [[x, z], ...] (or [[e, n]] with frame: 'en'), offset_m, phase_m, color, material}]
 * Returns a THREE.Group with one Mesh per (material, color) and userData.stats {runs, dashes, drawCalls}.
 */
export function createLineRuns(catalog, runs, opts = {}) {
  const mats = opts.materials || new MaterialLibrary(catalog, opts.materialOptions);
  const heightAt = opts.heightAt || null;
  const lift = opts.lift ?? 0.0005;
  const buckets = new Map();
  let dashes = 0, used = 0;
  for (const run of runs) {
    const st = catalog.line_styles[run.style];
    if (!st || !run.points || run.points.length < 2) continue;
    used++;
    let pts = run.frame === 'en' ? run.points.map(([e, n]) => [e, -n]) : run.points;
    pts = offsetPolyline(pts, run.offset_m || 0);
    const color = run.color || st.color;
    const material = run.material || st.material || 'paint';
    const k = mats.key(material, color);
    if (!buckets.has(k)) buckets.set(k, { material, color, pos: [], idx: [], uvs: [], edges: [], normals: [] });
    const b = buckets.get(k);
    const n = st.lines || 1;
    for (let li = 0; li < n; li++) {
      const off = n === 1 ? 0 : (li - (n - 1) / 2) * (st.spacing_m || 0.2);
      const line = offsetPolyline(pts, off);
      const len = polylineLength(line);
      const pattern = st.pattern_lines ? st.pattern_lines[li] : st.pattern;
      for (const [a, c] of dashIntervals(len, pattern, run.phase_m || 0)) {
        const seg = resample(line, a, c);
        if (seg.length >= 2) { ribbon(seg, st.width_m, heightAt, lift, b.pos, b.idx, b.uvs, b.edges, b.normals,
          (opts.thicknessMM ?? catalog.materials[material].thickness_mm ?? 1.2)/1000); dashes++; }
      }
    }
  }
  const root = new THREE.Group();
  root.name = 'line-runs';
  for (const [k, b] of buckets) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(b.pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(b.uvs, 2));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(b.normals, 3));
    g.setAttribute('avBoundary', new THREE.Float32BufferAttribute(b.edges, 4));
    g.setIndex(b.idx);
    g.computeBoundingSphere();
    const mesh = new THREE.Mesh(g, mats.get(b.material, b.color));
    mesh.name = `lines:${k}`;
    mesh.receiveShadow = true;
    root.add(mesh);
  }
  root.userData.stats = { runs: used, dashes, drawCalls: buckets.size };
  return root;
}
