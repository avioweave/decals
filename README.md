# AvioWeave Decals

A small, shared catalog of **reusable ground details** for browser flight and driving sims: painted road and parking
markings, airport tiedowns and hold lines, and utility covers. Each detail is a vector shape in meters with cited
real-world dimensions, a default color and a PBR material preset. A three.js runtime draws thousands of them with
one draw call per material, and a Python matcher lets a detector (AvioWeave Terrain) reuse an existing shape instead
of inventing a new one. Part of the AvioWeave family.

Status: v0.3.0, public on GitHub at `avioweave/decals`; not yet published to npm as `@avioweave/decals`. This
batch is a separate PR branched from `main`, independent of the still-open, not-yet-merged "Airport and road
markings expansion (0.2.0)" PR -- it does not depend on that PR's items.

![Every catalog item](docs/catalog.svg)

## Why a catalog

Lewis's rule: few shapes, reused widely. A painted arrow, an accessible-parking symbol or an airplane tiedown looks
the same everywhere, so it is stored once here and placed by reference `{catalog_id, position, rotation, scale,
color}`. Long lines along roads are not shapes at all: they are **line styles** (width, color, dash pattern, single or
double) drawn along a road outline.

## What is in it (49 items, 14 line styles)

| Category | Items |
|---|---|
| marking | lane-use arrows (through, left, right, through-left, through-right, U-turn, plus bowed-stalk local variants), stop line, yield triangle and 4-tooth yield line row, crosswalks (two-line, continental), STOP, ONLY, EXPRESS/LANES, NORTH/SOUTH/WEST, PED/XING, generic word block, bicycle symbol, HOV diamond, route shields (495, 66) |
| parking | ISA symbol, ISA on blue square, parking stall line |
| airport | tiedown tee, tiedown anchor with painted ring, runway holding position (Pattern A, 12 in and 6 in), runway designator numbers/letters, runway threshold stripe, touchdown zone marking bar, displaced-threshold chevron row |
| utility | 24 in manhole, water meter box, valve box, storm grate, blue hydrant marker |
| line styles | lane solid / dashed (10 ft on, 30 ft off) / dotted, edge white and yellow, center dashed / solid / double yellow, solid-dashed, wide white, taxiway centerline, taxiway edge, intersection lane-shift guide (dotted) |

Full table with sizes and the exact section each one comes from: [docs/CATALOG.md](docs/CATALOG.md). Sources and
licenses: [docs/SOURCES.md](docs/SOURCES.md). In short: US MUTCD 2009/2023 (11th Edition) and FHWA's Standard
Highway Signs book for road markings, state DOT engineering manuals (Florida TEM, Texas TMUTCD) for route-shield
sizing MUTCD leaves open, and FAA AC 150/5340-1M for airport markings (all US government works, public domain, or
state-agency published guidance). Utility covers have no national standard: their sizes are typical values,
flagged `approximate`. The bowed-stalk arrow variants and the arrow+ONLY/shield-sequence documentation entries are
flagged `non-standard`/`documentation` -- real observed layouts, not MUTCD shapes in their own right.

### Runway and touchdown zone markings (0.3.0 judgment call)

The 0.2.0 batch's README line said "runway designation numbers and runway markings are not here: AvioWeave Sim
already draws them." That is only true for Sim's current simple case: it draws a plain designator number/letter
and threshold stripes for a visual/non-precision runway, but it does **not** draw aiming points, touchdown zone
marking, full 150 ft-width stripe counts, or displaced-threshold chevrons -- the marking set a Dulles-scale
precision runway actually needs (confirmed by reading `avioweave-sim/docs/AIRPORT.md`, which lists those as "not
drawn"). Rather than leave that gap unaddressed or duplicate the geometry as one-off Sim code, this batch adds it
to decals as `runway-designator-num-*`/`runway-designator-letter-*`, `runway-threshold-stripe` and
`runway-tdzm-bar`, all tagged `experimental`: these are real, FAA-cited ground markings, decals already has the
reuse-first catalog machinery for exactly this kind of repeated painted shape, and nothing here changes what Sim
draws today -- it is additive, and Sim's own renderer can call into it later instead of re-deriving the geometry.
The full set (threshold stripe, bar) is modeled as a single catalog item with a `stretch_y` parametric rather than
the whole repeated pattern, because the real full-width composition (up to 150 ft long, or spanning 116+ ft across
both sides of the runway for a touchdown zone grouping) exceeds decals' 20 m per-item size cap -- same convention
`parking-stall-line` already uses for a long marking modeled smaller and stretched.

## Catalog format (`catalog/catalog.json`)

- Units: meters. Axes: x to the right, y forward (the direction a driver reads the marking), origin at the shape's
  bounding-box center. Paths are SVG `M/L/Z` polygons with even-odd fill, y up.
- Each item: `id`, `name`, `category`, `tags`, `size_m`, `layers` (each `{path, color, material, area_m2}`; an ISA
  on a blue square is three layers), `default_color`, `material`, `source {document, where, url}`, `approximate`,
  `dims_note`, `variants` (e.g. low-speed arrows at 0.67 scale, 6 in hold lines), `symmetry` (rotational order, used
  by the matcher), optional `parametric` (`stretch_x: "approach width"` for stop lines, crosswalks, hold lines).
- `colors` (sRGB approximations of the MUTCD / FAA colors), `materials` (paint, thermoplastic, worn paint, raised
  marker, cast iron, cast-iron grate, concrete) and `line_styles`.
- `catalog/schema.json` documents the shape; `src/catalog.js` and `avioweave_decals/catalog.py` validate it the same
  way. The catalog is generated: edit `tools/build_catalog.py`, run it, commit both (a test fails if they differ).

## three.js runtime

```js
import { fetchCatalog, createDecalLayer, createLineRuns } from './src/index.js';
const cat = await fetchCatalog('catalog/catalog.json');
const decals = createDecalLayer(cat, [
  { catalog_id: 'arrow-left', x: 12, z: -40, rotation_deg: 90 },          // x east, z = -north, bearing of +y
  { catalog_id: 'stop-bar', e: 30, n: 18, rotation_deg: 0, stretch_x: 2 }, // or {e, n}; stretch for parametric items
  { catalog_id: 'tiedown-tee', x: 5, z: 5, variant: 'white' },
], { heightAt: (x, z) => terrain.height(x, z), lift: 0.03 });
const lines = createLineRuns(cat, [{ style: 'center-double-yellow', points: [[0, 0], [0, -120]] }], { heightAt });
scene.add(decals, lines);
decals.userData.stats; // { instances, batches, drawCalls, perBatch }
```

- One `THREE.BatchedMesh` per (material, color): every arrow, word and symbol painted white shares one draw call.
- Decals sit on the ground plane fitted through three height samples, with `polygonOffset` and an optional `lift`
  (a logarithmic depth buffer ignores polygon offset, so AvioWeave Sim should pass `lift` of a few centimeters).
- `MaterialLibrary(cat, { wet, wear })`: paint gets a procedural wear mask (alpha + roughness), cast iron a procedural
  tread or grate normal map and rust; wet lowers roughness and darkens. All textures are generated in code.
- Needs three r166 or newer (`BatchedMesh.addInstance`).

## Python matcher (used by AvioWeave Terrain)

```python
from avioweave_decals import load_catalog, match, describe, cluster
cat = load_catalog()
best = match(blob_mask, 0.3, cat, candidates=["arrow-left", "arrow-through"], bearing_hint=road_bearing)[0]
# {'catalog_id': 'arrow-left', 'rotation_deg': 92.5, 'scale': 1.0, 'score': 0.81, 'margin': 0.12, 'matched': True}
```

Each candidate is rendered the way an aerial detector would see it (blurred coverage thresholded, so thin 6 in
stripes become about one pixel wide), at a few rotations (or only the road direction and its reverse) and scales, and
compared by soft IoU. A match needs a score above the threshold and a lead (`margin`) over the next shape; anything
else stays unmatched. `describe` + `cluster` group unmatched blobs from many tiles into proposals for a person to
review. Nothing is added to the catalog automatically.

What 0.3 m imagery can and cannot tell apart (from the tests and the Front Royal pilot): arrows, STOP/ONLY, the blue
ISA square and tiedown tees, yes; yield triangles (2 x 3 px), the bicycle symbol (3 x 6 px) and painted anchor rings,
no.

## Demo and tests

```sh
npm install                                  # three (dev dependency)
npm test                                     # catalog schema, every item builds, instancing counts, line runs
python3 -m venv .venv && .venv/bin/pip install numpy pillow scipy shapely
.venv/bin/python -m unittest discover -s tests   # Python validator and matcher
python3 -m http.server 18741 --bind 127.0.0.1    # then open http://127.0.0.1:18741/docs/
NODE_PATH=<dir with playwright> node test/browser-demo.mjs http://127.0.0.1:18741 out/   # screenshots + pixel checks
```

| Day | Worn paint | Night |
|---|---|---|
| ![Demo, daylight](docs/demo-overview-day.jpg) | ![Demo, worn paint close-up](docs/demo-words-worn.jpg) | ![Demo, night with street lamps](docs/demo-overview-night.jpg) |

The demo shows every item on a rolling strip of asphalt with lane lines and taxiway lines, a time-of-day slider
(street lamps at night), wet pavement and paint wear. The browser test proves the decals are drawn by hiding them and
counting the pixels that change in each view.

## License

MIT (code and catalog). The shapes follow public-domain US government specifications; see docs/SOURCES.md.
