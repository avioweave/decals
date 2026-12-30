import { EdgeAtlas } from './edges.js';
// PBR material presets for catalog items and line runs.
import { applyRoadPaint } from './paint.js';
import * as THREE from 'three';
import { ironColorTexture, ironNormalTexture } from './textures.js';

/**
 * One MeshStandardMaterial per (material preset, color) pair, cached.
 * Decals lie flat on the ground: polygonOffset pulls them toward the camera (ignored by a logarithmic depth
 * buffer, so callers using logDepth should also pass a small `lift` to the layer builders).
 * opts: { wet: 0..1 (lower roughness, darker), wear: override 0..1, envMapIntensity }
 */
export class MaterialLibrary {
  constructor(catalog, opts = {}) {
    this.catalog = catalog;
    this.opts = { wet: 0, wear: null, envMapIntensity: 1, ...opts };
    this.cache = new Map();
    this.edges = new EdgeAtlas(catalog);
  }

  key(material, color) { return `${material}|${color}`; }

  get(material, color) {
    const k = this.key(material, color);
    if (!this.cache.has(k)) this.cache.set(k, this.make(material, color));
    return this.cache.get(k);
  }

  make(material, color) {
    const preset = this.catalog.materials[material];
    if (!preset) throw new Error(`unknown material preset ${material}`);
    const rgb = this.catalog.colors[color]?.srgb;
    if (!rgb) throw new Error(`unknown color ${color}`);
    const c = new THREE.Color().setRGB(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, THREE.SRGBColorSpace);
    const wet = this.opts.wet;
    const m = new THREE.MeshStandardMaterial({
      color: c,
      roughness: Math.max(0.08, preset.roughness * (1 - 0.65 * wet)),
      metalness: preset.metalness,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -4,
      envMapIntensity: this.opts.envMapIntensity,
    });
    if (wet > 0) m.color.multiplyScalar(1 - 0.25 * wet);
    const wear = this.opts.wear ?? preset.wear ?? 0;
    if (preset.kind === 'paint') {
      applyRoadPaint(m, { wear, wet, atlas:this.edges.texture, traffic:this.opts.traffic, seed: this.opts.seed,
        retro: (this.opts.retro ?? 1) * (color === 'black' ? 0 : material === 'thermoplastic' ? 1.15 : .85) });
    }
    if (preset.kind === 'metal') {
      m.normalMap = ironNormalTexture(preset.pattern || 'diamond');
      m.normalScale = new THREE.Vector2(0.8, 0.8);
      m.map = ironColorTexture();
    }
    if (preset.kind === 'plastic') m.emissive = c.clone().multiplyScalar(0.05);
    m.name = `decal:${material}:${color}`;
    m.userData.decal = { material, color, preset };
    return m;
  }

  dispose() { this.edges.texture.dispose(); for (const m of this.cache.values()) m.dispose(); this.cache.clear(); }
}
