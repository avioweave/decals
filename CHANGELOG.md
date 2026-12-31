# Changelog

## 0.5.0

Paint & Rubber Studio, standalone SVG library, seeded tire rubber, and an AvioWeave icon set:

- **Paint & Rubber Studio** (`docs/studio.html`, `docs/STUDIO.md`): a dedicated marking editor separate from the
  catalog-overview demo. Paint tab: pick any catalog marking (or a live-parametric Compass/Helipad/Shield), set
  bearing and scale, toggle/recolor layers, choose lighting and viewpoint (plan view, low sun, driver at night),
  dial in paint age (new/light/medium/heavy preset or a free slider) with an option to accelerate wear in the two
  tire paths, toggle reflective beads and wet pavement, and re-seed the deterministic wear pattern. Rubber tab:
  seeded tire-scuff deposition by trace type (touchdown, taxi-turn, braking) and airport traffic tier, with runway
  length and opposite-threshold controls. Both tabs export a clean SVG (paths only, no lighting/damage baked in)
  or a rendered preview PNG.
- **Standalone SVG library** (`svg/`, 137 files across `airport/`, `marking/`, `parking/`, `utility/`): every
  catalog item as a flat, re-importable SVG outline (`tools/export-svg.mjs`), for use outside the three.js runtime
  (print references, other engines, quick visual review without a scene).
- **Seeded tire rubber deposition** (`src/rubber.js`, `tools/export-rubber.mjs`): paired-tire touchdown scuffs with
  early-arrival spread and fading runout, braking/taxi-turn traces, keyed off runway length and traffic tier so the
  same seed always reproduces the same wear pattern.
- **Raised paint, wheel-path erosion, spotlight retroreflection** (`src/paint.js`, `src/materials.js`): thermoplastic
  markings now read as raised above the asphalt, paint wears faster in the two wheel paths than elsewhere, and
  retroreflective beads catch a driver's-eye spotlight at night.
- **AvioWeave icon set** (`icon.svg`, README header, demo favicons): a shared icon dropped into the README and
  both demo pages' `<link rel="icon">`.
- Helipad markings split into **civil** (plain white H) and **hospital** (red H on a white cross) variants, matching
  the FAA AC 150/5390-2D + EB 105A citations already in `docs/SOURCES.md`.
- Catalog, runtime `VERSION` export and Python package all bumped to 0.5.0; `tools/build_catalog.py` regenerated
  `catalog/catalog.json`, `docs/catalog/catalog.json`, `docs/CATALOG.md`, `docs/catalog.svg` and the `docs/src/`
  mirror from source — no catalog items changed shape, only the version stamp.

## 0.4.0

Real FHWA Standard Alphabet font + parametric compass rose generator:

- **Real FHWA letterforms, not a schematic alphabet.** Vendored the public-domain "Highway Gothic Family
  FHWA" font (Barry Stock, built from FHWA's own DXF vector data for the Standard Alphabets for Highway
  Signs and Pavement Markings; confirmed public domain via the FHWA document's ROSAP "Right Statement:
  Public Domain" record and the font's own `info.txt` license file) -- `assets/fonts/HighwayGothicFamilyD.otf`
  (word markings) and `assets/fonts/HighwayGothicFamilyEMod.otf` (route-shield/compass-rose numerals), with
  SHA-256 checksums in `docs/SOURCES.md`. `tools/fhwa_font.py` extracts real glyph outlines via `fontTools`
  (CFF cubic-Bezier contours -> shapely polygons, nonzero-winding hole detection). `word()`/`word_lines()` in
  `tools/build_catalog.py` now render every pavement word/numeral marking (STOP, ONLY, EXPRESS LANES,
  NORTH/SOUTH/WEST, PED XING, route-shield digits, runway designators) from these real outlines, replacing
  the old hand-built block-letter alphabet and 7-segment digit treatment. The old "known simplification"
  disclosure in `docs/SOURCES.md` is replaced with the real font's sourcing.
- **Parametric `compass_rose(**options)` generator**, replacing one fixed design with a documented options
  schema: point count (4/8/16/32 via primary/ordinal/secondary tiers), per-tier start/tip radii (tiered ring
  structure), alternating painted/bare-pavement spikes, cardinal-letter mode (none/north/all), center style
  (solid/hollow-with-ID/two-tone), corner markers (square/diamond), and oriented 3-digit heading labels at
  each spike tip (real FHWA pavement numeral font). The original fixed-shape code is kept unchanged as
  `_compass_rose_legacy_12pt()`, so `compass-rose-12pt` never changed. Five catalog items exercise the new
  generator: `compass-rose-tiedown-apron`, `compass-rose-spike-paint-bare-16pt`,
  `compass-rose-cardinal-letters-8pt`, `compass-rose-hollow-id-apron`, `compass-rose-degree-calibration-pad`.

## Unreleased

Post-0.3.0 verification fixes:

- **Fixed the published demo's blank 3D viewport.** `docs/demo.js` imported the runtime and catalog data via
  paths that reached outside `docs/` (`../src/index.js`, `../catalog/catalog.json`). That works when a local
  server happens to serve the repo root (as `test/browser-demo.mjs` does), but GitHub Pages' actual deploy for
  this repo publishes only the `/docs` folder (legacy build, no Actions build step), so both imports 404 in
  production, the top-level module import throws before the renderer is ever appended to the DOM, and the page
  showed only the control panel with zero `<canvas>` elements and no visible error. Fix: `tools/build_catalog.py`
  now also mirrors `src/*.js` into `docs/src/` and `catalog/catalog.json` into `docs/catalog/catalog.json` (kept
  in sync by the same `--check`), and `docs/demo.js` imports from those local, in-`docs/` copies instead.
- **Corrected `route-shield-495`/`route-shield-66` to the real FHWA M1-1 "Interstate Route" shield proportions
  and colors.** They were previously a freehand badge (an even one-third red band, no border/dividing-line
  stroke). `route_shield()` now uses the published ratios from FHWA's Standard Highway Signs Publication, 2024
  Edition Release 5 (sign M1-1): the red/blue dividing line at 13/48 (~27.1%, not one-third) of the overall
  height, and a white border/dividing-line stroke at 1/48 (~2.1%) of the overall height, per the sheet's own
  "LEGEND, BORDER -- WHITE; UPPER SECTION -- RED; LOWER SECTION -- BLUE" color callout. See `docs/SOURCES.md` for
  the full citation and what is still a simplification (the exact cut-corner keystone spline).
- Documented honestly in `docs/SOURCES.md` that the pavement word-lettering font (`word()`/`word_lines()`) is our
  own simplified block alphabet, not the FHWA "Standard Alphabets for Highway Signs and Pavement Markings"
  (Series D/E) that MUTCD 3B.11/3B.20 actually calls for -- this was already true but not previously called out
  as a named gap against that specific standard.

## 0.3.0 (2026-12-30)

Second road/airport markings batch: express lanes, HOV, route shields, Dulles-scale touchdown zone markings,
Nutley St 'peanut' roundabout (private review pass; see PR for every citation). Rebased onto the 0.2.0 "Airport
and road markings expansion" batch below (both touch the generated catalog; this batch adds its items on top).

- Road: `word-express-lanes` (two-line EXPRESS/LANES), `hov-diamond` (MUTCD 3D.01 HOV diamond), `route-shield-495`
  and `route-shield-66` (pavement Interstate-style route shields, parametric by route number in code),
  `word-north`/`word-south`/`word-west` (cardinal-direction words for the shield+direction+ONLY guide sequence),
  `yield-line-row-4` (4-tooth shark's-teeth yield line row), `arrow-through-bowed-local` and
  `arrow-through-left-bowed-local` (the Nutley St 'peanut' roundabout's non-standard bowed-stalk arrow variants,
  flagged local/non-standard like the 0.2.0 oak leaf marker), `word-ped-xing` (two-line XING/PED pedestrian
  crossing text, in the real painted reading order), `lane-restriction-arrow-only-combo` and
  `word-66-west-only-shield` (documentation-only placeholder entries recording the arrow+ONLY and
  shield+direction+ONLY sequencing conventions so a detector/placer does not invent fused shapes).
- New line style: `intersection-lane-guide-dotted-white` (MUTCD 3B.08 dotted line extension, for the curved
  lane-shift guide boxes at intersections -- reuses the same "drawn along a fitted outline" mechanism every line
  style here already has; no new curve-geometry support was needed).
- Airport (judgment call, documented fully in docs/SOURCES.md "Runway and touchdown zone markings"): added
  `runway-designator-num-*` / `runway-designator-letter-*` (runway heading numerals and L/C/R parallel-runway
  letters), `runway-threshold-stripe` and `runway-tdzm-bar` (single-stripe/single-bar catalog items, stretched
  and repeated by the placer per FAA AC 150/5340-1M Table 2-2/2-3/2-4, since the full-width composition would
  exceed decals' 20 m per-item size cap), and `displaced-threshold-chevron-row` (blast-pad chevrons). All tagged
  `experimental`: AvioWeave Sim draws only a simpler threshold+designator for visual/non-precision runways today
  and does not yet draw touchdown zone markings, aiming points or displaced-threshold chevrons; these items are
  additive, do not change what Sim currently draws, and are offered for Sim to eventually call into instead of
  duplicating the geometry.
- New color `shield_red` for the route-shield band.
- `word()`/`letter()` extended with digits (schematic 7-segment numerals, `digit()`), more letters (A, C, D, E,
  G, H, I, R, U, V, W, X) and a new `word_lines()` helper for stacked multi-line pavement word messages.
- Schema/version: catalog bumped to 0.3.0; no schema field changes were needed (every new line style here fits
  within the width_m range already in main, raised to 1.0 m by the 0.2.0 batch below).

## 0.2.0 (2026-12-30)

Airport and road markings expansion (private review pass; see PR for every citation).

- Airport: taxiway/taxiway intersection holding position marking (`hold-short-intersection`), compass calibration
  pad rose (`compass-rose-12pt`), hangar apron short-dash guide line (`hangar-door-dash-line`), helipad marking in
  FAA-standard and simplified-civilian variants (`helipad-standard`, `helipad-simplified`).
- New line styles: `runway-edge-white` (36 in continuous runway edge stripe), `apron-edge-dashed-yellow` (15 ft
  dash taxi-lane/tiedown boundary), `apron-boundary-dash-short` (3 ft dash hangar-front boundary), `twltl-yellow`
  (two-way left-turn lane broken+solid yellow pair).
- Road markings: `channelizing-chevron`, `median-nose-hatch`, `twltl-opening-hatch` (MUTCD 11th Ed. 2023 Section
  3B.25 chevron/diagonal markings), `no-parking-hatch-box` (cross-hatched no-parking zone), and
  `oak-leaf-marker-local` (a best-effort, explicitly non-standard Front Royal, VA Festival of Leaves wayfinding
  decal).
- Schema: line style `width_m` maximum raised from 0.7 m to 1.0 m to admit the 36 in runway edge stripe.
- Taxi guidance lines (single/parallel/crossing curves) are documented as reuse of the existing
  `taxiway-centerline` line style with arbitrary point lists, not new fixed shapes.
- Runway designation numbers and runway centerline/threshold/aiming-point markings remain out of scope: AvioWeave
  Sim already draws them.

## 0.1.0 (2026-12-29)

First version (private).

- Catalog of 25 ground details and 13 line styles, drawn in code from MUTCD 2009/2023, FHWA Standard Highway Signs
  and FAA AC 150/5340-1M, AC 150/5300-13B and AC 20-35C dimensions; utility covers flagged approximate.
- three.js runtime: one BatchedMesh per material for decal instances, merged ribbons for line runs, procedural PBR
  presets (paint with wear, cast iron with tread or grate normal maps, wet look).
- Python loader, validator and shape matcher (soft IoU of detector-like renders, rotation/scale search, margin rule),
  plus descriptors and clustering for proposing new shapes.
- Demo page with day/night, wet and wear; node, Python and browser tests.
