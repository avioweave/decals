# AvioWeave Decals

[Paint Studio guide](docs/STUDIO.md) · [SVG library](svg/) · [Open the Paint &amp; Rubber Studio ↗](https://avioweave.github.io/decals/studio.html)


<img src="icon.svg" width="72" height="72" alt="icon" align="right">


A small, shared catalog of **reusable ground details** for browser flight and driving sims: painted road and parking
markings, airport tiedowns and hold lines, and utility covers. Each detail is a vector shape in meters with cited
real-world dimensions, a default color and a PBR material preset. A three.js runtime draws thousands of them with
one draw call per material, and a Python matcher lets a detector (AvioWeave Terrain) reuse an existing shape instead
of inventing a new one. Part of the AvioWeave family.

Status: v0.5.0, public on GitHub at `avioweave/decals`; not yet published to npm as `@avioweave/decals`.

![Every catalog item](docs/catalog.svg)

## Why a catalog

Lewis's rule: few shapes, reused widely. A painted arrow, an accessible-parking symbol or an airplane tiedown looks
the same everywhere, so it is stored once here and placed by reference `{catalog_id, position, rotation, scale,
color}`. Long lines along roads are not shapes at all: they are **line styles** (width, color, dash pattern, single or
double) drawn along a road outline.

## What is in it (139 entries including 2 placement notes, 137 SVGs, 18 line styles)

| Category | Items |
|---|---|
| marking | lane-use arrows (through, left, right, through-left, through-right, U-turn, plus bowed-stalk local variants), stop line, yield triangle and 4-tooth yield line row, crosswalks (two-line, continental), STOP, ONLY, EXPRESS/LANES, NORTH/SOUTH/WEST, PED/XING, generic word block, bicycle symbol, channelizing chevron, median/island nose hatch, two-way left-turn lane opening hatch, HOV diamond, Interstate and US route shields, Festival of Leaves oak leaf marker (local, non-standard) |
| parking | ISA symbol, ISA on blue square, parking stall line, no parking / no stopping cross-hatch zone |
| airport | tiedown tee, tiedown anchor with painted ring, runway holding position (Pattern A, 12 in and 6 in), taxiway/taxiway intersection holding position, compass calibration pad rose (12 point), hangar apron short-dash guide line, civil and hospital pads, runway designator numbers/letters, runway threshold stripe, touchdown zone marking bar, displaced-threshold chevron row |
| utility | 24 in manhole, water meter box, valve box, storm grate, blue hydrant marker |
| line styles | lane solid / dashed (10 ft on, 30 ft off) / dotted, edge white and yellow, center dashed / solid / double yellow, solid-dashed, wide white, taxiway centerline, taxiway edge, runway edge white, apron edge dashed yellow, apron boundary short dash, two-way left-turn lane yellow, intersection lane-shift guide (dotted) |

Full table with sizes and the exact section each one comes from: [docs/CATALOG.md](docs/CATALOG.md). Sources and
licenses: [docs/SOURCES.md](docs/SOURCES.md). In short: US MUTCD 2009/2023 (and 11th Edition Part 3 for the newer
road markings) and FHWA's Standard Highway Signs book for road markings, state DOT engineering manuals (Florida
TEM, Texas TMUTCD) for route-shield sizing MUTCD leaves open, and FAA AC 150/5340-1M, AC 150/5300-13B, AC 20-35C
and AC 150/5390-2D (+ EB 105A) for airport and helipad markings (all US government works, public domain, or
state-agency published guidance). Utility covers have no national standard: their sizes are typical values,
flagged `approximate`. The bowed-stalk arrow variants and the arrow+ONLY/shield-sequence documentation entries are
flagged `non-standard`/`documentation` -- real observed layouts, not MUTCD shapes in their own right. Runway
designation numbers, threshold stripes and touchdown zone marking bars (`runway-designator-*`,
`runway-threshold-stripe`, `runway-tdzm-bar`) are now in this catalog, tagged `experimental` -- see "Runway and
touchdown zone markings" below for why. This catalog does add the runway *edge* line style (a plain continuous
stripe, distinct from those designation markings) plus taxiway guidance lines, apron/hangar markings, a compass
rose, helipad markings and several MUTCD road items -- see the "Airport and road markings, 0.2.0" section below.

Taxi *guidance* lines (single curve, 2/3/4 parallel curves, X/+ crossings, a curve bending into a straight run) are
drawn, not stored as fixed shapes: reuse the existing `taxiway-centerline` line style by passing it whatever curved
or crossing point lists the real taxiway layout needs (`createLineRuns` already takes an arbitrary polyline per
run, including sharp direction changes); call it several times for parallel curves rather than adding a new shape
or style per taxiway. Likewise, a median's two converging taper lines are two ordinary `edge-solid-*`/`center-*`
line-style runs drawn non-parallel, not a new shape -- only the chevrons/hatching *between* them are catalog items.

### Airport and road markings, 0.2.0

- `hold-short-intersection`: the taxiway/taxiway intersection holding position marking (a single dashed yellow
  line), distinct from the existing `hold-short-pattern-a` (the four-line runway holding position marking).
- `compass-rose-12pt`: a tiedown-apron compass calibration pad rose, FAA AC 150/5300-13B Section 6.9 -- 12 radial
  stripes every 30 degrees (4 cardinal + 8 intermediate).

### Real FHWA font + parametric compass rose, 0.4.0

- Every pavement word/numeral marking (`word-stop`, `word-only`, route-shield digits, runway designators, etc.)
  now renders from real glyph outlines extracted from the vendored, public-domain FHWA Standard Alphabets font
  (`assets/fonts/`, Series D + E Modified; see `docs/SOURCES.md` for sourcing and checksums) instead of a
  hand-built block-letter alphabet.
- `compass_rose(**options)` in `tools/build_catalog.py` is a parametric generator (point count, tiered ring
  radii, alternating painted/bare spikes, cardinal letters, hollow/two-tone center, corner markers, oriented
  degree labels), with 5 catalog variants: `compass-rose-tiedown-apron`, `compass-rose-spike-paint-bare-16pt`,
  `compass-rose-cardinal-letters-8pt`, `compass-rose-hollow-id-apron`, `compass-rose-degree-calibration-pad`.
  The original `compass-rose-12pt` is unchanged.
- `hangar-door-dash-line` (short dashes, apron-boundary-dash-short line style) vs. `apron-edge-dashed-yellow` (long
  dashes): two distinct FAA-cited dash patterns for a hangar-front guide line and a taxi-lane/tiedown-area boundary.
- `helipad-standard` (dashed FATO ring, solid TLOF ring, yellow TDPC, white H) and `helipad-simplified`
  (legacy ring and cross). Use `helipad-hospital` for the red H on a white cross.
- `channelizing-chevron`, `median-nose-hatch`, `twltl-opening-hatch`: MUTCD 11th Edition (2023) Section 3B.25
  chevron/diagonal markings for a gore/neutral-area median, a channelizing island nose and a two-way left-turn
  lane opening (the two median patterns Lewis described on US-340/55/522 and W 14th Street, Front Royal, VA).
- `no-parking-hatch-box`: an outlined, diagonally cross-hatched no-parking/no-stopping zone (MUTCD 3B.25 para. 11).
- `oak-leaf-marker-local`: a best-effort, explicitly non-standard stylized oak leaf for Front Royal's Festival of
  Leaves wayfinding decal -- not FAA or MUTCD, flagged for replacement once a real reference photo is available.
- `runway-edge-white` line style: the plain continuous runway edge stripe (36 in on runways >=100 ft wide).

### Road and airport markings, 0.3.0

- `word-express-lanes` (two-line EXPRESS/LANES), `hov-diamond` (MUTCD 11th edition 3D.06 preferential-lane HOV diamond),
  `route-shield-495`/`route-shield-66` (pavement Interstate-style route shields, parametric by route number in
  code), `word-north`/`word-south`/`word-west` (cardinal-direction words for the shield+direction+ONLY guide
  sequence, e.g. "TO 495 NORTH ONLY" and "66 WEST ONLY"), `word-ped-xing` (two-line XING/PED crossing text in
  the real painted reading order), and `yield-line-row-4` (a 4-tooth shark's-teeth yield line row).
- `arrow-through-bowed-local`/`arrow-through-left-bowed-local`: the Nutley St 'peanut' roundabout's non-standard
  bowed-stalk arrow variants, flagged local/non-standard like the 0.2.0 oak leaf marker.
- `lane-restriction-arrow-only-combo`/`word-66-west-only-shield`: documentation-only placeholder entries that
  record the arrow+ONLY and shield+direction+ONLY sequencing conventions, so a detector/placer does not invent a
  fused shape that does not exist in the real paint.
- `intersection-lane-guide-dotted-white` line style: MUTCD 3B.08 dotted line extension for curved lane-shift
  guide boxes through an intersection -- reuses the existing fitted-outline mechanism, no new curve geometry.
- `runway-designator-num-*`/`runway-designator-letter-*`, `runway-threshold-stripe` and `runway-tdzm-bar`
  (judgment call, see "Runway and touchdown zone markings" below), plus `displaced-threshold-chevron-row`
  (blast-pad chevrons preceding a displaced threshold).

### Runway and touchdown zone markings (0.3.0 judgment call)

The 0.2.0 batch's note above said runway designation numbers and runway markings "are still not here: AvioWeave
Sim already draws them." That is only true for Sim's current simple case: it draws a plain designator
number/letter and threshold stripes for a visual/non-precision runway, but it does **not** draw aiming points,
touchdown zone marking, full 150 ft-width stripe counts, or displaced-threshold chevrons -- the marking set a
Dulles-scale precision runway actually needs (confirmed by reading `avioweave-sim/docs/AIRPORT.md`, which lists
those as "not drawn"). Rather than leave that gap unaddressed or duplicate the geometry as one-off Sim code,
this batch adds it to decals as `runway-designator-num-*`/`runway-designator-letter-*`, `runway-threshold-stripe`
and `runway-tdzm-bar`, all tagged `experimental`: these are real, FAA-cited ground markings, decals already has
the reuse-first catalog machinery for exactly this kind of repeated painted shape, and nothing here changes what
Sim draws today -- it is additive, and Sim's own renderer can call into it later instead of re-deriving the
geometry. The full set (threshold stripe, bar) is modeled as a single catalog item with a `stretch_y` parametric
rather than the whole repeated pattern, because the real full-width composition (up to 150 ft long, or spanning
116+ ft across both sides of the runway for a touchdown zone grouping) exceeds decals' 20 m per-item size cap --
same convention `parking-stall-line` already uses for a long marking modeled smaller and stretched.

### Paint & Rubber Studio, standalone SVGs, seeded rubber, 0.5.0

- [`docs/studio.html`](https://avioweave.github.io/decals/studio.html) ([guide](docs/STUDIO.md)): a dedicated
  marking editor next to the catalog-overview demo. **Paint tab** -- pick any catalog marking (or a
  live-parametric Compass/Helipad/Shield), set bearing/scale, toggle and recolor layers, choose lighting and
  viewpoint (plan view, low sun, driver at night), dial in paint age (new/light/medium/heavy or a free slider,
  with faster wear in the two tire paths), toggle reflective beads and wet pavement, and re-seed the deterministic
  wear pattern. **Rubber tab** -- seeded tire-scuff deposition by trace type (touchdown, taxi-turn, braking) and
  airport traffic tier. Both tabs export a clean SVG (paths only) or a rendered preview PNG.
- `svg/` (137 files under `airport/`, `marking/`, `parking/`, `utility/`): every catalog item as a flat,
  re-importable SVG outline (`tools/export-svg.mjs`/`npm run export:svg`), for reuse outside the three.js runtime.
- `src/rubber.js` (`tools/export-rubber.mjs`): paired-tire touchdown scuffs with early-arrival spread and fading
  runout, plus braking/taxi-turn traces, keyed off runway length and traffic tier so a given seed always
  reproduces the same wear pattern.
- `src/paint.js`/`src/materials.js`: thermoplastic markings read as raised above the asphalt, paint wears faster
  in the two wheel paths than elsewhere, and retroreflective beads catch a driver's-eye spotlight at night.
- Helipad markings split into **civil** (plain white H) and **hospital** (red H on a white cross) variants.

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
