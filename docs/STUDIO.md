# Paint Studio

Open the standalone HTML in a WebGL 2 browser or run `python -m http.server 8000` from the repo and visit [Paint Studio](http://localhost:8000/docs/studio.html). Try 495 overhead, switch the wheel paths on and off at medium wear, then compare dry and wet headlight views. The SVG export preserves clean paint geometry. Wear, physical relief and reflections live in the renderer. Rubber exports have a transparent background. The runway inspector enlarges lateral spacing for clarity.

## Use in Three.js

Tested with Three r170 WebGLRenderer and antialiasing. Call this from your scene setup with the repo root served.

```js
import {createDecalLayer, fetchCatalog, createRubberLayer} from './src/index.js';
const cat = await fetchCatalog('./catalog/catalog.json');
const layer = createDecalLayer(cat, [
  {catalog_id:'route-shield-495', x:0, z:0, rotation_deg:0, scale:1}
], {
  thicknessMM:3, lift:0.0005,
  materialOptions:{
    seed:47, wear:'medium', wet:0, retro:1,
    traffic:[
      {from:[-.73,9], to:[-.73,-9], width:.5, strength:1},
      {from:[ .73,9], to:[ .73,-9], width:.5, strength:.45}
    ]
  }
});
scene.add(layer);
const marks = createRubberLayer({
  profile:'regional', length:1350, width:30, condition:'used', seed:27
});
scene.add(marks);
// After removing both from the scene, release their resources.
// layer.children.forEach(batch => batch.dispose());
// layer.userData.materials.dispose();
// marks.dispose();
```

- Wear accepts 0–1 or new, light, medium, heavy. At zero the coating stays intact. World-space noise and distance from the contour control receding edges, cracks and exposed pavement. Up to eight XZ wheel segments per material library accelerate damage. Width is the full footprint in meters. Strength runs from 0 to 1. The strongest overlap wins. Supply paths from your own traffic model and rebuild on changes. Traffic history is not recorded automatically.
- Relief comes from real perimeter geometry. Set thicknessMM to zero for flat decals. Small chips are shader cutouts without individual side walls. The distance atlas samples the original shape, so large changes in placement scale also scale edge wear.
- Aim Three.SpotLight headlights from near the camera at the road. Retro controls the directional return, which falls with wear and wetness. Zero disables it. This relies on Three's WebGL shader chunks. Check compatibility on renderer upgrades.
- Place rubber relative to a flat threshold at the origin, traveling down −Z. Use the parent group to translate or rotate the entire field. Set reverse for the other end. Adjust count, seed, aim in meters, pixels and rows. Use start and extent for a higher-resolution subsection. The grassRoots profile models a small paved field. Other options are regional, jet and heavy. Conditions are clean, light, used and builtUp. Road types include scuff, pivot, donut, brake, drift and burnout.
- Use tirePlan for individual wheel paths or rubberMask for a single-channel opacity field. The first row is at the near edge. The PNG exporter puts this edge at the bottom. Use the manifest dimensions to restore aspect ratios. Place masks once, without tiling.

## Generate variations

Use the Python environment from the README and Node 22 or later. Each design produces an SVG and JSON item. Give custom items distinct IDs before merging. The catalog limits individual geometry to 20 m per axis. Scale larger layouts at placement.

```sh
python tools/design.py shield out/beltway --route 495
python tools/design.py shield out/legend --route 66 --interstate
python tools/design.py rose out/rose --points 16 --bearing 12
python tools/design.py dial out/dial --points 12 --ticks 360
python tools/design.py pad out/hospital --hospital --square --feet 36
python tools/design.py pad out/civil --no-dashes --no-circle
node tools/export-rubber.mjs out/rubber
node tools/export-svg.mjs
node tools/standalone.mjs out/paint.html
```

The default 495 shield has an empty red crown. Select route-shield-495-legend for INTERSTATE. The long pavement aspect is intentional for low viewing angles. These are simulator assets. Dimensions, wear rates, light response and runway profiles are visual approximations. Use current site plans for actual construction or operations.
